"""Flask application routes, business logic, Hybrid AI, and security controls.

This module implements the Presentation and Application layers of the
Smart Task & Habit Tracker following a three-tier layered architecture:
- Routes handle HTTP requests, CSRF checks, session auth, and validation.
- Helper functions compute habit streaks, weekly consistency metrics,
  achievement unlocks, encrypted AI conversation records, and reminders.
"""

import json
import os
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta
from functools import wraps
from typing import Any, Dict, List, Optional, Tuple

from flask import (
    Flask,
    Response,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from database import get_db_connection, init_db, seed_demo_user
from security import (
    decrypt_text,
    encrypt_text,
    evaluate_password_strength,
    generate_csrf_token,
    mask_api_key,
    validate_csrf_token,
)

app = Flask(__name__)
app.secret_key = os.environ.get(
    "SECRET_KEY",
    "smart-task-habit-tracker-secret-2026",
)
app.permanent_session_lifetime = timedelta(days=30)
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

# Ensure the SQLite schema, migrations, and demo user exist on startup.
init_db()

VALID_PRIORITIES = ("High", "Medium", "Low")
VALID_FREQUENCIES = ("Daily", "Weekly")
VALID_AI_PROVIDERS = ("hybrid", "gemini", "openai")

COMPANION_QUOTES = [
    "You've come this far. Keep going. One small step today is enough.",
    "Small steps today, big changes tomorrow. Celebrate every win!",
    "Consistency beats intensity. Becoming better than yesterday starts right now.",
    "Progress isn't always loud—showing up today is already a victory.",
]

ACHIEVEMENT_CATALOG = [
    {
        "title": "First Step",
        "description": "Complete your first task or habit",
        "target": 1,
        "type": "any",
    },
    {
        "title": "Week Warrior",
        "description": "Maintain 7 day streak",
        "target": 7,
        "type": "streak",
    },
    {
        "title": "15 Day Streak",
        "description": "Complete any habit for 15 days",
        "target": 15,
        "type": "streak",
    },
    {
        "title": "Task Master",
        "description": "Complete 50 tasks",
        "target": 50,
        "type": "tasks",
    },
    {
        "title": "30 Day Streak",
        "description": "Complete any habit for 30 days",
        "target": 30,
        "type": "streak",
    },
]


@app.context_processor
def inject_security_context() -> Dict[str, Any]:
    """Expose a per-session CSRF token to all Jinja2 templates."""
    return {"csrf_token": generate_csrf_token(session)}


@app.before_request
def enforce_csrf_protection() -> None:
    """Validate CSRF tokens on state-changing requests in browser sessions."""
    if request.method not in ("POST", "PUT", "PATCH", "DELETE"):
        return
    if app.config.get("TESTING") and not app.config.get("ENFORCE_CSRF_IN_TESTS"):
        return

    submitted = (
        request.form.get("csrf_token")
        or request.headers.get("X-CSRF-Token")
        or ""
    )
    if not validate_csrf_token(session, submitted):
        if _wants_json_response():
            abort(403, description="Invalid or missing CSRF token.")
        flash("Your session expired or the security token was invalid. Please retry.", "error")
        abort(403)


@app.after_request
def apply_security_headers(response: Response) -> Response:
    """Attach defensive HTTP security headers on every response."""
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    return response


def _normalize_choice(value: str, allowed: Tuple[str, ...], default: str) -> str:
    """Return a validated option from ``allowed`` or fall back to ``default``."""
    cleaned = (value or "").strip()
    return cleaned if cleaned in allowed else default


def _add_notification(
    conn: Any,
    user_id: int,
    message: str,
    notif_type: str = "Motivation",
) -> None:
    """Insert a notification record for the given user."""
    conn.execute(
        "INSERT INTO notifications (user_id, message, type) VALUES (?, ?, ?)",
        (user_id, message, notif_type),
    )


def _log_security_event(
    conn: Any,
    user_id: int,
    event_type: str,
    details: str = "",
) -> None:
    """Record an auditable security event for the user's activity log."""
    conn.execute(
        "INSERT INTO security_logs (user_id, event_type, details) VALUES (?, ?, ?)",
        (user_id, event_type, details),
    )


def _metric_value_for_badge(
    badge_type: str,
    max_streak: int,
    completed_tasks: int,
    total_habit_completions: int,
) -> int:
    """Map an achievement category to its current user progress value."""
    if badge_type == "streak":
        return max_streak
    if badge_type == "tasks":
        return completed_tasks
    return completed_tasks + total_habit_completions


def _wants_json_response() -> bool:
    """Determine whether the current request expects a JSON payload."""
    accept_header = request.headers.get("Accept", "")
    if request.is_json or request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return True
    return "text/html" not in accept_header


def login_required(view_func):
    """Protect routes so only authenticated users with valid accounts enter."""

    @wraps(view_func)
    def decorated_function(*args, **kwargs):
        user_id = session.get("user_id")
        if not user_id:
            return redirect(url_for("auth"))

        conn = get_db_connection()
        try:
            user = conn.execute(
                "SELECT id FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
        finally:
            conn.close()

        if not user:
            session.clear()
            return redirect(url_for("auth"))
        return view_func(*args, **kwargs)

    return decorated_function


def calculate_streak(completion_dates: List[str]) -> int:
    """Compute the current consecutive-day streak from ISO completion dates."""
    if not completion_dates:
        return 0

    date_set = set()
    for raw_date in completion_dates:
        if not raw_date:
            continue
        try:
            date_set.add(date.fromisoformat(str(raw_date)))
        except ValueError:
            continue

    today = date.today()
    current = today if today in date_set else today - timedelta(days=1)
    if current not in date_set:
        return 0

    streak = 0
    while current in date_set:
        streak += 1
        current -= timedelta(days=1)
    return streak


def _get_habit_progress_summary(
    conn: Any,
    user_id: int,
) -> Tuple[int, int]:
    """Calculate the user's longest habit streak and total habit check-ins."""
    cur = conn.cursor()
    cur.execute("SELECT id FROM habits WHERE user_id = ?", (user_id,))
    habit_ids = [row["id"] for row in cur.fetchall()]

    max_streak = 0
    total_habit_completions = 0
    for habit_id in habit_ids:
        cur.execute(
            "SELECT completed_date FROM habit_completions WHERE habit_id = ?",
            (habit_id,),
        )
        dates = [row["completed_date"] for row in cur.fetchall()]
        total_habit_completions += len(dates)
        max_streak = max(max_streak, calculate_streak(dates))
    return max_streak, total_habit_completions


def evaluate_achievements(conn: Any, user_id: int) -> Tuple[int, int]:
    """Check milestone thresholds and award newly unlocked achievements."""
    cur = conn.cursor()
    today_str = date.today().isoformat()

    cur.execute(
        "SELECT COUNT(*) FROM tasks WHERE user_id = ? AND status = 'Completed'",
        (user_id,),
    )
    completed_tasks = cur.fetchone()[0]
    max_streak, total_habit_completions = _get_habit_progress_summary(conn, user_id)

    for item in ACHIEVEMENT_CATALOG:
        metric = _metric_value_for_badge(
            item["type"],
            max_streak,
            completed_tasks,
            total_habit_completions,
        )
        if metric < item["target"]:
            continue

        cur.execute(
            "SELECT id FROM achievements WHERE user_id = ? AND title = ?",
            (user_id, item["title"]),
        )
        if not cur.fetchone():
            cur.execute(
                """
                INSERT INTO achievements (user_id, title, description, earned_date)
                VALUES (?, ?, ?, ?)
                """,
                (user_id, item["title"], item["description"], today_str),
            )
            _add_notification(
                conn,
                user_id,
                f"Achievement Unlocked: {item['title']} — {item['description']}!",
                "Achievement",
            )

    conn.commit()
    return max_streak, completed_tasks


def get_common_context(conn: Any, user_id: int) -> Tuple[Any, List[Any], int]:
    """Fetch shared user profile, recent notifications, and unread badge count."""
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    user = cur.fetchone()
    cur.execute(
        """
        SELECT * FROM notifications
        WHERE user_id = ?
        ORDER BY created_at DESC, id DESC
        LIMIT 8
        """,
        (user_id,),
    )
    notifications = cur.fetchall()
    cur.execute(
        "SELECT COUNT(*) FROM notifications WHERE user_id = ? AND is_read = 0",
        (user_id,),
    )
    unread_count = cur.fetchone()[0]
    return user, notifications, unread_count


def get_weekly_chart_data(conn: Any, user_id: int) -> List[Dict[str, Any]]:
    """Aggregate 7-day habit completion percentages for dashboard charts."""
    cur = conn.cursor()
    cur.execute("SELECT id FROM habits WHERE user_id = ?", (user_id,))
    habit_ids = [row["id"] for row in cur.fetchall()]
    total_habits = len(habit_ids)
    today = date.today()

    all_dates: List[str] = []
    for habit_id in habit_ids:
        cur.execute(
            "SELECT completed_date FROM habit_completions WHERE habit_id = ?",
            (habit_id,),
        )
        all_dates.extend(row["completed_date"] for row in cur.fetchall())

    chart_data: List[Dict[str, Any]] = []
    for offset in range(6, -1, -1):
        day = today - timedelta(days=offset)
        day_str = day.isoformat()
        count = sum(1 for completed_date in all_dates if completed_date == day_str)
        pct = int((count / total_habits) * 100) if total_habits > 0 else 0
        chart_data.append(
            {
                "label": day.strftime("%a"),
                "date": day_str,
                "count": count,
                "total": total_habits,
                "pct": pct,
            }
        )
    return chart_data


def _parse_time_to_minutes(time_str: str) -> Optional[int]:
    """Parse ``08:00 AM`` or ``14:30`` into minutes since midnight."""
    cleaned = (time_str or "").strip().upper()
    if not cleaned:
        return None
    for fmt in ("%I:%M %p", "%H:%M"):
        try:
            parsed = datetime.strptime(cleaned, fmt)
            return parsed.hour * 60 + parsed.minute
        except ValueError:
            continue
    return None


def _build_user_ai_snapshot(conn: Any, user_id: int) -> Dict[str, Any]:
    """Collect real user tasks, habits, and streak stats for the AI companion."""
    today_str = date.today().isoformat()
    user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    pending_tasks = conn.execute(
        """
        SELECT title, priority, due_date FROM tasks
        WHERE user_id = ? AND status = 'Pending'
        ORDER BY CASE priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END,
                 due_date ASC
        """,
        (user_id,),
    ).fetchall()
    habits = conn.execute(
        "SELECT id, name, frequency FROM habits WHERE user_id = ?",
        (user_id,),
    ).fetchall()

    unchecked_habits = []
    best_streak = 0
    for habit in habits:
        dates = [
            row["completed_date"]
            for row in conn.execute(
                "SELECT completed_date FROM habit_completions WHERE habit_id = ?",
                (habit["id"],),
            ).fetchall()
        ]
        best_streak = max(best_streak, calculate_streak(dates))
        if today_str not in dates:
            unchecked_habits.append(habit["name"])

    return {
        "name": user["name"] if user else "Friend",
        "tone": user["motivation_type"] if user else "Positive & Friendly",
        "pending_tasks": [dict(t) for t in pending_tasks],
        "unchecked_habits": unchecked_habits,
        "best_streak": best_streak,
    }


def _call_external_llm(
    provider: str,
    api_key: str,
    prompt: str,
    snapshot: Dict[str, Any],
) -> Optional[str]:
    """Call optional Gemini or OpenAI endpoint with stdlib urllib; return None on error."""
    if not api_key or provider not in ("gemini", "openai"):
        return None

    system_context = (
        f"You are GrowthTrack AI, a supportive task & habit companion for {snapshot['name']}. "
        f"Tone: {snapshot['tone']}. Best habit streak: {snapshot['best_streak']} days. "
        f"Pending tasks: {len(snapshot['pending_tasks'])}. "
        f"Unchecked habits today: {', '.join(snapshot['unchecked_habits']) or 'None'}. "
        "Keep answers concise, practical, and encouraging."
    )

    try:
        if provider == "gemini":
            url = (
                "https://generativelanguage.googleapis.com/v1beta/models/"
                f"gemini-2.0-flash:generateContent?key={api_key}"
            )
            body = json.dumps(
                {
                    "contents": [
                        {"parts": [{"text": f"{system_context}\n\nUser: {prompt}"}]}
                    ]
                }
            ).encode("utf-8")
            req = urllib.request.Request(
                url,
                data=body,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            return (
                data.get("candidates", [{}])[0]
                .get("content", {})
                .get("parts", [{}])[0]
                .get("text", "")
                .strip()
                or None
            )

        if provider == "openai":
            req = urllib.request.Request(
                "https://api.openai.com/v1/chat/completions",
                data=json.dumps(
                    {
                        "model": "gpt-4o-mini",
                        "messages": [
                            {"role": "system", "content": system_context},
                            {"role": "user", "content": prompt},
                        ],
                        "max_tokens": 220,
                    }
                ).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {api_key}",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            return (
                data.get("choices", [{}])[0]
                .get("message", {})
                .get("content", "")
                .strip()
                or None
            )
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError):
        return None
    return None


def _generate_hybrid_ai_reply(
    conn: Any,
    user: Any,
    prompt: str,
) -> Dict[str, Any]:
    """Generate a context-aware response plus optional Task/Habit action payload."""
    snapshot = _build_user_ai_snapshot(conn, user["id"])
    lower = prompt.lower()
    today_str = date.today().isoformat()

    suggested_type = "none"
    suggested_payload: Dict[str, Any] = {}

    if lower.startswith("add task ") or "create task" in lower:
        clean_title = (
            prompt.split("task", 1)[-1].strip(" :.-")
            or "Focused 25-minute priority sprint"
        )
        suggested_type = "task"
        suggested_payload = {
            "title": clean_title[:90],
            "description": "Suggested via GrowthTrack AI Assistant",
            "priority": "High" if "urgent" in lower or "high" in lower else "Medium",
            "due_date": today_str,
        }
    elif lower.startswith("add habit ") or "create habit" in lower:
        clean_name = (
            prompt.split("habit", 1)[-1].strip(" :.-")
            or "15-minute daily focus"
        )
        suggested_type = "habit"
        suggested_payload = {
            "name": clean_name[:60],
            "description": "Suggested via GrowthTrack AI Assistant",
            "frequency": "Daily",
        }
    elif any(k in lower for k in ("idea", "brainstorm", "suggest", "project", "study")):
        suggested_type = "task"
        suggested_payload = {
            "title": "25-min Deep Work Outline",
            "description": "Break goal into 3 tiny steps and finish step 1 today",
            "priority": "Medium",
            "due_date": today_str,
        }
    elif any(k in lower for k in ("habit", "routine", "morning", "evening")):
        suggested_type = "habit"
        suggested_payload = {
            "name": "5-min Evening Reflection",
            "description": "Write 1 win and tomorrow's top priority",
            "frequency": "Daily",
        }

    provider = user["ai_provider"] or "hybrid"
    api_key = decrypt_text(user["ai_api_key_enc"] or "")
    external_reply = _call_external_llm(provider, api_key, prompt, snapshot)
    if external_reply:
        return {
            "reply": external_reply,
            "suggested_type": suggested_type,
            "suggested_payload": suggested_payload,
            "provider_used": provider,
        }

    # Built-in context-aware offline engine (zero API key required).
    pending = snapshot["pending_tasks"]
    unchecked = snapshot["unchecked_habits"]
    first_name = snapshot["name"].split()[0]

    if any(k in lower for k in ("plan", "today", "priority", "focus", "what should i do")):
        top_task = pending[0]["title"] if pending else "Add one key task for today"
        habit_hint = unchecked[0] if unchecked else "all habits already checked in"
        reply = (
            f"Here is your focus plan, {first_name}: start with '{top_task}' "
            f"for 25 uninterrupted minutes, then check in '{habit_hint}'. "
            f"You currently have {len(pending)} pending task(s) and a {snapshot['best_streak']}-day best streak!"
        )
    elif any(k in lower for k in ("idea", "brainstorm", "suggest", "study")):
        reply = (
            f"3 quick growth ideas for you, {first_name}: "
            "(1) Run a 25-minute Pomodoro sprint on your highest-priority task; "
            "(2) Pair a new 5-minute habit right after your morning drink of water; "
            "(3) End today by reviewing 1 win to keep your streak momentum alive."
        )
    elif any(k in lower for k in ("tired", "stuck", "motivate", "stress", "overwhelm")):
        reply = (
            f"Take a breath, {first_name}. Progress doesn't require perfection—only one small step. "
            f"You've already built a {snapshot['best_streak']}-day streak! Pick just one 5-minute action right now."
        )
    elif suggested_type == "task":
        reply = (
            f"Ready to add task '{suggested_payload['title']}' "
            f"({suggested_payload['priority']} priority). Click '+ Add as Task' below to save it!"
        )
    elif suggested_type == "habit":
        reply = (
            f"Great routine choice! Click '+ Add as Habit' below to start tracking '{suggested_payload['name']}'."
        )
    else:
        top_task = pending[0]["title"] if pending else "create your next goal"
        reply = (
            f"Hi {first_name}! Right now you have {len(pending)} pending task(s), "
            f"{len(unchecked)} habit(s) left for today, and a {snapshot['best_streak']}-day best streak. "
            f"Ask me to plan today, brainstorm ideas, or say 'Add task ...' — next up is '{top_task}'."
        )

    return {
        "reply": reply,
        "suggested_type": suggested_type,
        "suggested_payload": suggested_payload,
        "provider_used": "hybrid-local",
    }


@app.route("/")
def index():
    """Render the public Home Page for guests or route signed-in users to Dashboard."""
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return render_template("home.html")


@app.route("/home")
def home():
    """Allow viewing the public Welcome Home overview explicitly."""
    return render_template("home.html", is_authenticated=("user_id" in session))


@app.route("/auth", methods=["GET", "POST"])
def auth():
    """Render and process login, registration, and one-click demo access."""
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    active_tab = "login"
    if request.method == "POST":
        action = request.form.get("action", "login")
        remember_me = bool(request.form.get("remember_me"))
        conn = get_db_connection()
        try:
            cur = conn.cursor()

            if action == "register":
                active_tab = "register"
                name = request.form.get("name", "").strip()
                email = request.form.get("email", "").strip().lower()
                password = request.form.get("password", "")

                if not name or not email or not password:
                    flash("Please fill in all fields.", "error")
                elif len(password) < 6:
                    flash("Password must be at least 6 characters long.", "error")
                else:
                    cur.execute("SELECT id FROM users WHERE email = ?", (email,))
                    if cur.fetchone():
                        flash("An account with that email already exists.", "error")
                    else:
                        cur.execute(
                            """
                            INSERT INTO users (name, email, password_hash)
                            VALUES (?, ?, ?)
                            """,
                            (name, email, generate_password_hash(password)),
                        )
                        user_id = cur.lastrowid
                        _add_notification(
                            conn,
                            user_id,
                            f"Welcome {name}! Ready to become better than yesterday?",
                            "Motivation",
                        )
                        _log_security_event(
                            conn,
                            user_id,
                            "register",
                            "Account created with PBKDF2 password hash",
                        )
                        conn.commit()
                        session["user_id"] = user_id
                        session.permanent = remember_me
                        return redirect(url_for("dashboard"))

            elif action == "login":
                email = request.form.get("email", "").strip().lower()
                password = request.form.get("password", "")
                cur.execute("SELECT * FROM users WHERE email = ?", (email,))
                user = cur.fetchone()
                if user and check_password_hash(user["password_hash"], password):
                    _log_security_event(
                        conn,
                        user["id"],
                        "login",
                        "Signed in via email/password",
                    )
                    conn.commit()
                    session["user_id"] = user["id"]
                    session.permanent = remember_me
                    return redirect(url_for("dashboard"))
                flash("Invalid email or password.", "error")

            elif action == "demo":
                cur.execute(
                    "SELECT id FROM users WHERE email = ?",
                    ("roshini@example.com",),
                )
                user = cur.fetchone()
                if not user:
                    seed_demo_user(conn)
                    cur.execute(
                        "SELECT id FROM users WHERE email = ?",
                        ("roshini@example.com",),
                    )
                    user = cur.fetchone()
                if user:
                    _log_security_event(
                        conn,
                        user["id"],
                        "login",
                        "Signed in via One-Click Demo Login",
                    )
                    conn.commit()
                    session["user_id"] = user["id"]
                    session.permanent = remember_me
                    return redirect(url_for("dashboard"))
                flash("Demo account is unavailable right now.", "error")
        finally:
            conn.close()

    return render_template("auth.html", active_tab=active_tab)


@app.route("/logout")
def logout():
    """Clear the active user session and return to the authentication screen."""
    session.clear()
    return redirect(url_for("auth"))


@app.route("/dashboard")
@login_required
def dashboard():
    """Render the home dashboard with KPI cards, companion quote, and summaries."""
    conn = get_db_connection()
    try:
        user_id = session["user_id"]
        max_streak, _ = evaluate_achievements(conn, user_id)
        user, notifications, unread_count = get_common_context(conn, user_id)
        cur = conn.cursor()

        cur.execute(
            """
            SELECT * FROM tasks
            WHERE user_id = ?
            ORDER BY status DESC, due_date ASC, id DESC
            """,
            (user_id,),
        )
        all_tasks = cur.fetchall()
        total_tasks = len(all_tasks)
        completed_tasks = sum(
            1 for task in all_tasks if task["status"] == "Completed"
        )
        weekly_progress = (
            int((completed_tasks / total_tasks) * 100) if total_tasks > 0 else 0
        )

        today_str = date.today().isoformat()
        due_today_count = sum(
            1
            for task in all_tasks
            if task["status"] == "Pending" and task["due_date"] and task["due_date"] <= today_str
        )
        cur.execute(
            "SELECT * FROM habits WHERE user_id = ? ORDER BY id ASC",
            (user_id,),
        )
        raw_habits = cur.fetchall()
        habits_today = []
        for habit in raw_habits:
            cur.execute(
                "SELECT completed_date FROM habit_completions WHERE habit_id = ?",
                (habit["id"],),
            )
            dates = [row["completed_date"] for row in cur.fetchall()]
            habits_today.append(
                {
                    "id": habit["id"],
                    "name": habit["name"],
                    "frequency": habit["frequency"],
                    "completed_today": today_str in dates,
                    "streak": calculate_streak(dates),
                }
            )

        cur.execute(
            "SELECT COUNT(*) FROM achievements WHERE user_id = ?",
            (user_id,),
        )
        achievements_count = cur.fetchone()[0]
        weekly_chart = get_weekly_chart_data(conn, user_id)
    finally:
        conn.close()

    quote = COMPANION_QUOTES[date.today().toordinal() % len(COMPANION_QUOTES)]
    return render_template(
        "dashboard.html",
        active_page="dashboard",
        user=user,
        notifications=notifications,
        unread_count=unread_count,
        weekly_progress=weekly_progress,
        habit_streak=max_streak,
        achievements_count=achievements_count,
        quote=quote,
        tasks=all_tasks[:4],
        habits=habits_today[:4],
        completed_tasks=completed_tasks,
        total_tasks=total_tasks,
        due_today_count=due_today_count,
        weekly_chart=weekly_chart,
        today_str=today_str,
    )


@app.route("/tasks", methods=["GET", "POST"])
@login_required
def tasks():
    """List, filter, and create user tasks."""
    conn = get_db_connection()
    try:
        user_id = session["user_id"]
        cur = conn.cursor()

        if request.method == "POST":
            title = request.form.get("title", "").strip()
            description = request.form.get("description", "").strip()
            priority = _normalize_choice(
                request.form.get("priority", "Medium"),
                VALID_PRIORITIES,
                "Medium",
            )
            due_date = (
                request.form.get("due_date", "").strip()
                or date.today().isoformat()
            )
            if title:
                cur.execute(
                    """
                    INSERT INTO tasks (
                        user_id, title, description, priority, due_date, status
                    )
                    VALUES (?, ?, ?, ?, ?, 'Pending')
                    """,
                    (user_id, title, description, priority, due_date),
                )
                conn.commit()
                if _wants_json_response():
                    return jsonify({"status": "ok", "id": cur.lastrowid})
                flash("Task added! One step closer to your goals.", "success")
            else:
                if _wants_json_response():
                    return jsonify({"status": "error", "message": "Task title is required."}), 400
                flash("Task title is required.", "error")
            return redirect(url_for("tasks"))

        status_filter = request.args.get("filter", "All")
        cur.execute(
            """
            SELECT * FROM tasks
            WHERE user_id = ?
            ORDER BY status DESC, due_date ASC, id DESC
            """,
            (user_id,),
        )
        all_tasks = cur.fetchall()

        if status_filter in ("Pending", "Completed"):
            filtered_tasks = [
                task for task in all_tasks if task["status"] == status_filter
            ]
        else:
            status_filter = "All"
            filtered_tasks = all_tasks

        total_count = len(all_tasks)
        completed_count = sum(
            1 for task in all_tasks if task["status"] == "Completed"
        )
        progress_pct = (
            int((completed_count / total_count) * 100) if total_count > 0 else 0
        )

        user, notifications, unread_count = get_common_context(conn, user_id)
    finally:
        conn.close()

    return render_template(
        "tasks.html",
        active_page="tasks",
        user=user,
        notifications=notifications,
        unread_count=unread_count,
        tasks=filtered_tasks,
        status_filter=status_filter,
        total_count=total_count,
        completed_count=completed_count,
        progress_pct=progress_pct,
        today_str=date.today().isoformat(),
    )


@app.route("/tasks/<int:task_id>/edit", methods=["POST"])
@login_required
def edit_task(task_id: int):
    """Update title, description, priority, and due date for an owned task."""
    conn = get_db_connection()
    try:
        user_id = session["user_id"]
        cur = conn.cursor()
        cur.execute(
            "SELECT * FROM tasks WHERE id = ? AND user_id = ?",
            (task_id, user_id),
        )
        task = cur.fetchone()
        if not task:
            flash("Task not found.", "error")
            return redirect(request.referrer or url_for("tasks"))

        title = request.form.get("title", "").strip()
        if not title:
            flash("Task title cannot be empty.", "error")
            return redirect(request.referrer or url_for("tasks"))

        description = request.form.get("description", "").strip()
        priority = _normalize_choice(
            request.form.get("priority", task["priority"]),
            VALID_PRIORITIES,
            task["priority"],
        )
        due_date = request.form.get("due_date", "").strip() or task["due_date"]

        cur.execute(
            """
            UPDATE tasks
            SET title = ?, description = ?, priority = ?, due_date = ?
            WHERE id = ? AND user_id = ?
            """,
            (title, description, priority, due_date, task_id, user_id),
        )
        conn.commit()
        flash("Task updated!", "success")
    finally:
        conn.close()
    return redirect(request.referrer or url_for("tasks"))


@app.route("/tasks/<int:task_id>/toggle", methods=["POST"])
@login_required
def toggle_task(task_id: int):
    """Toggle a task between Pending and Completed and re-evaluate badges."""
    conn = get_db_connection()
    try:
        user_id = session["user_id"]
        cur = conn.cursor()
        cur.execute(
            "SELECT * FROM tasks WHERE id = ? AND user_id = ?",
            (task_id, user_id),
        )
        task = cur.fetchone()
        if task:
            new_status = "Completed" if task["status"] == "Pending" else "Pending"
            cur.execute(
                "UPDATE tasks SET status = ? WHERE id = ? AND user_id = ?",
                (new_status, task_id, user_id),
            )
            if new_status == "Completed":
                _add_notification(
                    conn,
                    user_id,
                    f"Great job completing '{task['title']}'! Keep up the momentum.",
                    "Motivation",
                )
                if not _wants_json_response():
                    flash(f"Completed '{task['title']}'!", "success")
            conn.commit()
            evaluate_achievements(conn, user_id)
    finally:
        conn.close()
    if _wants_json_response():
        return jsonify({"status": "ok"})
    return redirect(request.referrer or url_for("tasks"))


@app.route("/tasks/<int:task_id>/delete", methods=["POST"])
@login_required
def delete_task(task_id: int):
    """Delete an owned task and redirect back to the originating view."""
    conn = get_db_connection()
    try:
        user_id = session["user_id"]
        conn.execute(
            "DELETE FROM tasks WHERE id = ? AND user_id = ?",
            (task_id, user_id),
        )
        conn.commit()
        flash("Task deleted.", "info")
    finally:
        conn.close()
    return redirect(request.referrer or url_for("tasks"))


@app.route("/habits", methods=["GET", "POST"])
@login_required
def habits():
    """List, filter, and create user habits with 7-day completion dots."""
    conn = get_db_connection()
    try:
        user_id = session["user_id"]
        cur = conn.cursor()

        if request.method == "POST":
            name = request.form.get("name", "").strip()
            description = request.form.get("description", "").strip()
            frequency = _normalize_choice(
                request.form.get("frequency", "Daily"),
                VALID_FREQUENCIES,
                "Daily",
            )
            if name:
                cur.execute(
                    """
                    INSERT INTO habits (user_id, name, description, frequency)
                    VALUES (?, ?, ?, ?)
                    """,
                    (user_id, name, description, frequency),
                )
                conn.commit()
                if _wants_json_response():
                    return jsonify({"status": "ok", "id": cur.lastrowid})
                flash("New habit created! Consistency leads to success.", "success")
            else:
                if _wants_json_response():
                    return jsonify({"status": "error", "message": "Habit name is required."}), 400
                flash("Habit name is required.", "error")
            return redirect(url_for("habits"))

        habit_filter = request.args.get("filter", "All")
        if habit_filter not in ("All", "Completed"):
            habit_filter = "All"

        today = date.today()
        today_str = today.isoformat()
        last_7_days = [
            (today - timedelta(days=offset)).isoformat()
            for offset in range(6, -1, -1)
        ]

        cur.execute(
            "SELECT * FROM habits WHERE user_id = ? ORDER BY id ASC",
            (user_id,),
        )
        raw_habits = cur.fetchall()
        habit_list = []

        for habit in raw_habits:
            cur.execute(
                "SELECT completed_date FROM habit_completions WHERE habit_id = ?",
                (habit["id"],),
            )
            dates = [row["completed_date"] for row in cur.fetchall()]
            date_set = set(dates)
            completed_today = today_str in date_set
            if habit_filter == "Completed" and not completed_today:
                continue

            week_dots = []
            for day_str in last_7_days:
                if day_str in date_set:
                    state = "completed"
                elif day_str == today_str:
                    state = "pending"
                else:
                    state = "missed"
                week_dots.append({"date": day_str, "state": state})

            habit_list.append(
                {
                    "id": habit["id"],
                    "name": habit["name"],
                    "description": habit["description"],
                    "frequency": habit["frequency"],
                    "streak": calculate_streak(dates),
                    "completed_today": completed_today,
                    "week_dots": week_dots,
                }
            )

        user, notifications, unread_count = get_common_context(conn, user_id)
    finally:
        conn.close()

    return render_template(
        "habits.html",
        active_page="habits",
        user=user,
        notifications=notifications,
        unread_count=unread_count,
        habits=habit_list,
        habit_filter=habit_filter,
    )


@app.route("/habits/<int:habit_id>/edit", methods=["POST"])
@login_required
def edit_habit(habit_id: int):
    """Update name, description, and frequency for an owned habit."""
    conn = get_db_connection()
    try:
        user_id = session["user_id"]
        cur = conn.cursor()
        cur.execute(
            "SELECT * FROM habits WHERE id = ? AND user_id = ?",
            (habit_id, user_id),
        )
        habit = cur.fetchone()
        if not habit:
            flash("Habit not found.", "error")
            return redirect(request.referrer or url_for("habits"))

        name = request.form.get("name", "").strip()
        if not name:
            flash("Habit name cannot be empty.", "error")
            return redirect(request.referrer or url_for("habits"))

        description = request.form.get("description", "").strip()
        frequency = _normalize_choice(
            request.form.get("frequency", habit["frequency"]),
            VALID_FREQUENCIES,
            habit["frequency"],
        )

        cur.execute(
            """
            UPDATE habits
            SET name = ?, description = ?, frequency = ?
            WHERE id = ? AND user_id = ?
            """,
            (name, description, frequency, habit_id, user_id),
        )
        conn.commit()
        flash("Habit updated!", "success")
    finally:
        conn.close()
    return redirect(request.referrer or url_for("habits"))


@app.route("/habits/<int:habit_id>/toggle", methods=["POST"])
@login_required
def toggle_habit(habit_id: int):
    """Toggle today's check-in for a habit and re-evaluate milestones."""
    conn = get_db_connection()
    try:
        user_id = session["user_id"]
        cur = conn.cursor()
        cur.execute(
            "SELECT * FROM habits WHERE id = ? AND user_id = ?",
            (habit_id, user_id),
        )
        habit = cur.fetchone()
        if habit:
            today_str = date.today().isoformat()
            cur.execute(
                """
                SELECT id FROM habit_completions
                WHERE habit_id = ? AND completed_date = ?
                """,
                (habit_id, today_str),
            )
            existing = cur.fetchone()
            if existing:
                cur.execute(
                    "DELETE FROM habit_completions WHERE id = ?",
                    (existing["id"],),
                )
            else:
                cur.execute(
                    """
                    INSERT INTO habit_completions (habit_id, completed_date)
                    VALUES (?, ?)
                    """,
                    (habit_id, today_str),
                )
                _add_notification(
                    conn,
                    user_id,
                    (
                        f"Habit logged: '{habit['name']}'! "
                        "You're building unstoppable consistency."
                    ),
                    "Motivation",
                )
                flash(f"Logged '{habit['name']}' for today!", "success")
            conn.commit()
            evaluate_achievements(conn, user_id)
    finally:
        conn.close()
    return redirect(request.referrer or url_for("habits"))


@app.route("/habits/<int:habit_id>/delete", methods=["POST"])
@login_required
def delete_habit(habit_id: int):
    """Delete an owned habit and cascade-remove its completion history."""
    conn = get_db_connection()
    try:
        user_id = session["user_id"]
        conn.execute(
            "DELETE FROM habits WHERE id = ? AND user_id = ?",
            (habit_id, user_id),
        )
        conn.commit()
        flash("Habit removed.", "info")
    finally:
        conn.close()
    return redirect(request.referrer or url_for("habits"))


@app.route("/achievements")
@login_required
def achievements():
    """Render achievement badges, progress bars, and overall analytics."""
    conn = get_db_connection()
    try:
        user_id = session["user_id"]
        max_streak, completed_tasks = evaluate_achievements(conn, user_id)
        _, total_habit_completions = _get_habit_progress_summary(conn, user_id)
        user, notifications, unread_count = get_common_context(conn, user_id)
        cur = conn.cursor()

        cur.execute(
            "SELECT * FROM achievements WHERE user_id = ?",
            (user_id,),
        )
        earned_map = {
            row["title"]: row["earned_date"] for row in cur.fetchall()
        }

        badge_filter = request.args.get("filter", "All")
        if badge_filter not in ("All", "Earned", "Locked"):
            badge_filter = "All"

        badges = []
        for item in ACHIEVEMENT_CATALOG:
            is_earned = item["title"] in earned_map
            if badge_filter == "Earned" and not is_earned:
                continue
            if badge_filter == "Locked" and is_earned:
                continue

            raw_metric = _metric_value_for_badge(
                item["type"],
                max_streak,
                completed_tasks,
                total_habit_completions,
            )
            current_val = (
                item["target"] if is_earned else min(raw_metric, item["target"])
            )
            pct = (
                int((current_val / item["target"]) * 100)
                if item["target"] > 0
                else 0
            )
            badges.append(
                {
                    "title": item["title"],
                    "description": item["description"],
                    "earned": is_earned,
                    "earned_date": earned_map.get(item["title"]),
                    "progress_text": f"{current_val} / {item['target']}",
                    "progress_pct": pct,
                }
            )

        cur.execute("SELECT COUNT(*) FROM tasks WHERE user_id = ?", (user_id,))
        total_tasks = cur.fetchone()[0]
        task_rate = (
            int((completed_tasks / total_tasks) * 100) if total_tasks > 0 else 0
        )

        cur.execute("SELECT id FROM habits WHERE user_id = ?", (user_id,))
        habit_ids = [row["id"] for row in cur.fetchall()]
        today = date.today()
        last_7 = {(today - timedelta(days=offset)).isoformat() for offset in range(7)}
        possible_checks = len(habit_ids) * 7
        actual_checks = 0
        for habit_id in habit_ids:
            cur.execute(
                "SELECT completed_date FROM habit_completions WHERE habit_id = ?",
                (habit_id,),
            )
            actual_checks += sum(
                1 for row in cur.fetchall() if row["completed_date"] in last_7
            )
        habit_consistency = (
            int((actual_checks / possible_checks) * 100)
            if possible_checks > 0
            else 0
        )

        weekly_chart = get_weekly_chart_data(conn, user_id)
    finally:
        conn.close()

    return render_template(
        "achievements.html",
        active_page="achievements",
        user=user,
        notifications=notifications,
        unread_count=unread_count,
        badges=badges,
        badge_filter=badge_filter,
        completed_tasks=completed_tasks,
        total_tasks=total_tasks,
        task_rate=task_rate,
        habit_consistency=habit_consistency,
        earned_count=len(earned_map),
        total_badges=len(ACHIEVEMENT_CATALOG),
        max_streak=max_streak,
        weekly_chart=weekly_chart,
    )


@app.route("/notifications")
@login_required
def notifications():
    """Render the dedicated Notifications page listing alerts & reminders."""
    notif_filter = request.args.get("filter", "All")
    if notif_filter not in ("All", "Unread"):
        notif_filter = "All"

    conn = get_db_connection()
    try:
        user_id = session["user_id"]
        user, _, unread_count = get_common_context(conn, user_id)
        all_notifications = conn.execute(
            """
            SELECT * FROM notifications
            WHERE user_id = ?
            ORDER BY created_at DESC, id DESC
            """,
            (user_id,),
        ).fetchall()
        reminders = conn.execute(
            """
            SELECT * FROM reminders
            WHERE user_id = ? AND is_active = 1
            ORDER BY remind_at ASC, id DESC
            """,
            (user_id,),
        ).fetchall()
        if notif_filter == "Unread":
            filtered_notifications = [
                n for n in all_notifications if n["is_read"] == 0
            ]
        else:
            filtered_notifications = all_notifications
    finally:
        conn.close()

    return render_template(
        "notifications.html",
        active_page="notifications",
        user=user,
        notifications=filtered_notifications,
        all_notifications=filtered_notifications,
        reminders=reminders,
        total_notifications=len(all_notifications),
        notif_filter=notif_filter,
        unread_count=unread_count,
    )


@app.route("/notifications/read", methods=["POST"])
@login_required
def mark_notifications_read():
    """Mark all notifications as read for the active user."""
    conn = get_db_connection()
    try:
        conn.execute(
            "UPDATE notifications SET is_read = 1 WHERE user_id = ?",
            (session["user_id"],),
        )
        conn.commit()
    finally:
        conn.close()

    if _wants_json_response():
        return jsonify({"status": "ok"})
    flash("All notifications marked as read.", "info")
    return redirect(request.referrer or url_for("notifications"))


@app.route("/notifications/<int:notif_id>/read", methods=["POST"])
@login_required
def mark_single_notification_read(notif_id: int):
    """Mark one owned notification as read."""
    conn = get_db_connection()
    try:
        conn.execute(
            "UPDATE notifications SET is_read = 1 WHERE id = ? AND user_id = ?",
            (notif_id, session["user_id"]),
        )
        conn.commit()
    finally:
        conn.close()
    return redirect(request.referrer or url_for("notifications"))


@app.route("/notifications/<int:notif_id>/delete", methods=["POST"])
@login_required
def delete_notification(notif_id: int):
    """Dismiss an owned notification from the user's feed."""
    conn = get_db_connection()
    try:
        conn.execute(
            "DELETE FROM notifications WHERE id = ? AND user_id = ?",
            (notif_id, session["user_id"]),
        )
        conn.commit()
        flash("Notification dismissed.", "info")
    finally:
        conn.close()
    return redirect(request.referrer or url_for("notifications"))


@app.route("/reminders", methods=["POST"])
@login_required
def create_reminder():
    """Create a custom scheduled reminder for timed pop-up notifications."""
    title = request.form.get("title", "").strip()
    remind_at = request.form.get("remind_at", "").strip() or "08:00 AM"
    if not title:
        flash("Reminder title is required.", "error")
        return redirect(request.referrer or url_for("notifications"))

    conn = get_db_connection()
    try:
        conn.execute(
            """
            INSERT INTO reminders (user_id, task_id, title, remind_at, is_active)
            VALUES (?, NULL, ?, ?, 1)
            """,
            (session["user_id"], title, remind_at),
        )
        conn.commit()
        flash("Custom reminder scheduled!", "success")
    finally:
        conn.close()
    return redirect(request.referrer or url_for("notifications"))


@app.route("/api/reminders/due")
@login_required
def api_due_reminders():
    """Return active due reminders and due-today tasks for live pop-up checks."""
    now = datetime.now()
    now_minutes = now.hour * 60 + now.minute
    today_str = date.today().isoformat()

    conn = get_db_connection()
    try:
        user_id = session["user_id"]
        user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        reminders = conn.execute(
            "SELECT * FROM reminders WHERE user_id = ? AND is_active = 1",
            (user_id,),
        ).fetchall()

        due_items: List[Dict[str, Any]] = []
        for rem in reminders:
            snoozed_until = rem["snoozed_until"] or ""
            if snoozed_until:
                try:
                    if datetime.fromisoformat(snoozed_until) > now:
                        continue
                except ValueError:
                    pass
            rem_minutes = _parse_time_to_minutes(rem["remind_at"])
            if rem_minutes is not None and rem_minutes <= now_minutes:
                due_items.append(
                    {
                        "kind": "reminder",
                        "id": rem["id"],
                        "title": rem["title"],
                        "time": rem["remind_at"],
                    }
                )

        # Also surface pending tasks due today or overdue if daily reminder time has passed.
        daily_min = _parse_time_to_minutes(user["reminder_time"] if user else "08:00 AM")
        if daily_min is None or now_minutes >= daily_min:
            due_tasks = conn.execute(
                """
                SELECT id, title, priority, due_date FROM tasks
                WHERE user_id = ? AND status = 'Pending' AND due_date <= ?
                ORDER BY due_date ASC LIMIT 3
                """,
                (user_id, today_str),
            ).fetchall()
            for task in due_tasks:
                due_items.append(
                    {
                        "kind": "task",
                        "id": task["id"],
                        "title": task["title"],
                        "priority": task["priority"],
                        "due_date": task["due_date"],
                    }
                )
    finally:
        conn.close()

    return jsonify(
        {
            "due": due_items,
            "desktop_notif_enabled": bool(user["desktop_notif_enabled"]) if user else False,
            "reminder_time": user["reminder_time"] if user else "08:00 AM",
        }
    )


@app.route("/api/reminders/<int:reminder_id>/snooze", methods=["POST"])
@login_required
def api_snooze_reminder(reminder_id: int):
    """Snooze an active reminder for 15 minutes."""
    snooze_target = (datetime.now() + timedelta(minutes=15)).isoformat(timespec="seconds")
    conn = get_db_connection()
    try:
        conn.execute(
            "UPDATE reminders SET snoozed_until = ? WHERE id = ? AND user_id = ?",
            (snooze_target, reminder_id, session["user_id"]),
        )
        conn.commit()
    finally:
        conn.close()
    return jsonify({"status": "ok", "snoozed_until": snooze_target})


@app.route("/api/reminders/<int:reminder_id>/dismiss", methods=["POST"])
@login_required
def api_dismiss_reminder(reminder_id: int):
    """Deactivate an active reminder."""
    conn = get_db_connection()
    try:
        conn.execute(
            "UPDATE reminders SET is_active = 0 WHERE id = ? AND user_id = ?",
            (reminder_id, session["user_id"]),
        )
        conn.commit()
    finally:
        conn.close()
    if _wants_json_response():
        return jsonify({"status": "ok"})
    return redirect(request.referrer or url_for("notifications"))


@app.route("/ai")
@login_required
def ai_assistant():
    """Render the dedicated Hybrid AI & Voice Assistant studio page."""
    conn = get_db_connection()
    try:
        user_id = session["user_id"]
        user, notifications, unread_count = get_common_context(conn, user_id)
        raw_msgs = conn.execute(
            """
            SELECT id, role, content_enc, suggested_type, suggested_payload, created_at
            FROM ai_messages
            WHERE user_id = ?
            ORDER BY id ASC
            """,
            (user_id,),
        ).fetchall()
        messages = []
        for msg in raw_msgs:
            payload = {}
            if msg["suggested_payload"]:
                try:
                    payload = json.loads(msg["suggested_payload"])
                except ValueError:
                    payload = {}
            messages.append(
                {
                    "id": msg["id"],
                    "role": msg["role"],
                    "content": decrypt_text(msg["content_enc"]),
                    "suggested_type": msg["suggested_type"],
                    "suggested_payload": payload,
                    "created_at": msg["created_at"],
                }
            )
    finally:
        conn.close()

    return render_template(
        "ai.html",
        active_page="ai",
        user=user,
        notifications=notifications,
        unread_count=unread_count,
        ai_messages=messages,
    )


@app.route("/api/ai/chat", methods=["POST"])
@login_required
def api_ai_chat():
    """Process an AI query/idea request, encrypt history, and return reply JSON."""
    data = request.get_json(silent=True) or {}
    prompt = (data.get("message") or request.form.get("message") or "").strip()
    if not prompt:
        return jsonify({"error": "Please enter or speak a query first."}), 400

    conn = get_db_connection()
    try:
        user_id = session["user_id"]
        user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        conn.execute(
            """
            INSERT INTO ai_messages (user_id, role, content_enc, suggested_type, suggested_payload)
            VALUES (?, 'user', ?, 'none', '')
            """,
            (user_id, encrypt_text(prompt)),
        )

        result = _generate_hybrid_ai_reply(conn, user, prompt)
        conn.execute(
            """
            INSERT INTO ai_messages (user_id, role, content_enc, suggested_type, suggested_payload)
            VALUES (?, 'assistant', ?, ?, ?)
            """,
            (
                user_id,
                encrypt_text(result["reply"]),
                result["suggested_type"],
                json.dumps(result["suggested_payload"]) if result["suggested_payload"] else "",
            ),
        )
        conn.commit()
    finally:
        conn.close()

    return jsonify(result)


@app.route("/api/ai/clear", methods=["POST"])
@login_required
def api_ai_clear():
    """Clear encrypted AI conversation history for the authenticated user."""
    conn = get_db_connection()
    try:
        conn.execute("DELETE FROM ai_messages WHERE user_id = ?", (session["user_id"],))
        conn.commit()
    finally:
        conn.close()
    if _wants_json_response():
        return jsonify({"status": "ok"})
    flash("AI conversation cleared.", "info")
    return redirect(url_for("ai_assistant"))


@app.route("/api/export")
@login_required
def api_export_records():
    """Export all owned user records (excluding secrets) as downloadable JSON."""
    conn = get_db_connection()
    try:
        user_id = session["user_id"]
        user = conn.execute(
            """
            SELECT id, name, email, reminder_time, motivation_type,
                   ai_provider, voice_enabled, desktop_notif_enabled, created_at
            FROM users WHERE id = ?
            """,
            (user_id,),
        ).fetchone()
        tasks_rows = conn.execute("SELECT * FROM tasks WHERE user_id = ?", (user_id,)).fetchall()
        habits_rows = conn.execute("SELECT * FROM habits WHERE user_id = ?", (user_id,)).fetchall()
        achievements_rows = conn.execute(
            "SELECT * FROM achievements WHERE user_id = ?", (user_id,)
        ).fetchall()
        reminders_rows = conn.execute(
            "SELECT * FROM reminders WHERE user_id = ?", (user_id,)
        ).fetchall()
        ai_rows = conn.execute(
            "SELECT id, role, content_enc, suggested_type, created_at FROM ai_messages WHERE user_id = ?",
            (user_id,),
        ).fetchall()

        _log_security_event(
            conn,
            user_id,
            "export_data",
            "Exported decrypted user records backup (JSON)",
        )
        conn.commit()

        payload = {
            "exported_at": datetime.now().isoformat(timespec="seconds"),
            "user": dict(user) if user else {},
            "tasks": [dict(r) for r in tasks_rows],
            "habits": [dict(r) for r in habits_rows],
            "achievements": [dict(r) for r in achievements_rows],
            "reminders": [dict(r) for r in reminders_rows],
            "ai_messages": [
                {
                    "id": r["id"],
                    "role": r["role"],
                    "content": decrypt_text(r["content_enc"]),
                    "suggested_type": r["suggested_type"],
                    "created_at": r["created_at"],
                }
                for r in ai_rows
            ],
        }
    finally:
        conn.close()

    return Response(
        json.dumps(payload, indent=2),
        mimetype="application/json",
        headers={
            "Content-Disposition": "attachment; filename=growthtrack_backup.json"
        },
    )


def _render_profile_view(active_page: str = "profile", active_tab: str = "profile"):
    """Load context, security logs, and masked API key for Settings."""
    conn = get_db_connection()
    try:
        user_id = session["user_id"]
        user, notifications, unread_count = get_common_context(conn, user_id)
        reminders = conn.execute(
            "SELECT * FROM reminders WHERE user_id = ? AND is_active = 1 ORDER BY remind_at ASC",
            (user_id,),
        ).fetchall()
        security_logs = conn.execute(
            """
            SELECT event_type, details, created_at
            FROM security_logs
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT 10
            """,
            (user_id,),
        ).fetchall()
    finally:
        conn.close()

    masked_key = mask_api_key(decrypt_text(user["ai_api_key_enc"] or "")) if user else ""
    return render_template(
        "profile.html",
        active_page=active_page,
        active_settings_tab=active_tab,
        user=user,
        notifications=notifications,
        unread_count=unread_count,
        reminders=reminders,
        security_logs=security_logs,
        masked_api_key=masked_key,
    )


@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    """Display and update account profile, reminders, AI/voice, and security settings."""
    if request.method == "POST":
        settings_tab = request.form.get("settings_tab", "profile")
        conn = get_db_connection()
        try:
            user_id = session["user_id"]
            cur = conn.cursor()
            existing_user = cur.execute(
                "SELECT * FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()

            name = request.form.get("name", existing_user["name"]).strip()
            email = request.form.get("email", existing_user["email"]).strip().lower()
            reminder_time = (
                request.form.get("reminder_time", existing_user["reminder_time"]).strip()
                or "08:00 AM"
            )
            motivation_type = (
                request.form.get("motivation_type", existing_user["motivation_type"]).strip()
                or "Positive & Friendly"
            )
            ai_provider = _normalize_choice(
                request.form.get("ai_provider", existing_user["ai_provider"] or "hybrid"),
                VALID_AI_PROVIDERS,
                "hybrid",
            )
            voice_enabled = (
                1 if request.form.get("voice_enabled") else 0
            ) if "voice_present" in request.form else existing_user["voice_enabled"]
            desktop_notif_enabled = (
                1 if request.form.get("desktop_notif_enabled") else 0
            ) if "notif_present" in request.form else existing_user["desktop_notif_enabled"]
            raw_api_key = request.form.get("ai_api_key", "").strip()
            clear_api_key = bool(request.form.get("clear_api_key"))
            new_password = request.form.get("new_password", "").strip()

            if not name or not email:
                flash("Name and email cannot be empty.", "error")
            else:
                cur.execute(
                    "SELECT id FROM users WHERE email = ? AND id != ?",
                    (email, user_id),
                )
                if cur.fetchone():
                    flash("That email is already in use by another account.", "error")
                else:
                    api_key_enc = existing_user["ai_api_key_enc"]
                    if clear_api_key:
                        api_key_enc = ""
                        _log_security_event(conn, user_id, "api_key_cleared", "Cleared encrypted API key")
                    elif raw_api_key:
                        api_key_enc = encrypt_text(raw_api_key)
                        _log_security_event(
                            conn,
                            user_id,
                            "api_key_saved",
                            f"Encrypted {ai_provider} API key stored at rest",
                        )

                    cur.execute(
                        """
                        UPDATE users
                        SET name = ?, email = ?, reminder_time = ?,
                            motivation_type = ?, ai_provider = ?,
                            ai_api_key_enc = ?, voice_enabled = ?,
                            desktop_notif_enabled = ?
                        WHERE id = ?
                        """,
                        (
                            name,
                            email,
                            reminder_time,
                            motivation_type,
                            ai_provider,
                            api_key_enc,
                            voice_enabled,
                            desktop_notif_enabled,
                            user_id,
                        ),
                    )
                    if new_password:
                        strength, _, guidance = evaluate_password_strength(new_password)
                        if len(new_password) < 6:
                            flash("Password must be at least 6 characters.", "error")
                            conn.commit()
                            return redirect(url_for("profile", tab=settings_tab))
                        cur.execute(
                            "UPDATE users SET password_hash = ? WHERE id = ?",
                            (generate_password_hash(new_password), user_id),
                        )
                        _log_security_event(
                            conn,
                            user_id,
                            "password_change",
                            f"Password updated (strength: {strength}; {guidance})",
                        )
                    conn.commit()
                    flash("Profile & settings saved successfully!", "success")
        finally:
            conn.close()
        return redirect(url_for("profile", tab=settings_tab))

    tab = request.args.get("tab", "profile")
    if tab not in ("profile", "reminders", "ai", "security"):
        tab = "profile"
    return _render_profile_view(active_page="profile", active_tab=tab)


@app.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    """Serve the settings route cleanly using the Profile & Settings view."""
    if request.method == "POST":
        return profile()
    tab = request.args.get("tab", "profile")
    return _render_profile_view(active_page="profile", active_tab=tab)


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
