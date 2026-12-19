"""Flask application routes, business logic, and achievement engine.

This module implements the Presentation and Application layers of the
Smart Task & Habit Tracker following a clean three-tier architecture:
- Routes handle HTTP requests, session authentication, and input validation.
- Helper functions compute habit streaks, weekly consistency metrics, and
  achievement progress from SQLite via ``database.py``.
"""

import os
from datetime import date, timedelta
from functools import wraps
from typing import Any, Dict, List, Optional, Tuple

from flask import (
    Flask,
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

app = Flask(__name__)
app.secret_key = os.environ.get(
    "SECRET_KEY",
    "smart-task-habit-tracker-secret-2026",
)
# Persist "Remember me" sessions for 30 days while keeping cookies HttpOnly.
app.permanent_session_lifetime = timedelta(days=30)
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

# Ensure the SQLite schema and default demo user exist on startup.
init_db()

VALID_PRIORITIES = ("High", "Medium", "Low")
VALID_FREQUENCIES = ("Daily", "Weekly")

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


def _normalize_choice(value: str, allowed: Tuple[str, ...], default: str) -> str:
    """Return a validated option from ``allowed`` or fall back to ``default``.

    Args:
        value: Raw string supplied by form input.
        allowed: Permitted canonical option values.
        default: Fallback value when ``value`` is empty or unrecognized.

    Returns:
        A valid canonical option string.
    """
    cleaned = (value or "").strip()
    return cleaned if cleaned in allowed else default


def _add_notification(
    conn: Any,
    user_id: int,
    message: str,
    notif_type: str = "Motivation",
) -> None:
    """Insert a notification record for the given user.

    Args:
        conn: Open SQLite connection.
        user_id: Target user's primary key.
        message: Notification message body.
        notif_type: Category label (e.g., ``Motivation``, ``Achievement``).
    """
    conn.execute(
        "INSERT INTO notifications (user_id, message, type) VALUES (?, ?, ?)",
        (user_id, message, notif_type),
    )


def _metric_value_for_badge(
    badge_type: str,
    max_streak: int,
    completed_tasks: int,
    total_habit_completions: int,
) -> int:
    """Map an achievement category to its current user progress value.

    Args:
        badge_type: Catalog type (``streak``, ``tasks``, or ``any``).
        max_streak: Longest active habit streak in days.
        completed_tasks: Total tasks with ``Completed`` status.
        total_habit_completions: Cumulative habit check-in count.

    Returns:
        Integer progress metric used to evaluate or display the badge.
    """
    if badge_type == "streak":
        return max_streak
    if badge_type == "tasks":
        return completed_tasks
    return completed_tasks + total_habit_completions


def _wants_json_response() -> bool:
    """Determine whether the current request expects a JSON payload.

    Returns:
        True for ``fetch``/API/test-client calls that do not ask for HTML.
    """
    accept_header = request.headers.get("Accept", "")
    if request.is_json or request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return True
    # Browsers submitting standard <form> tags include text/html in Accept.
    return "text/html" not in accept_header


def login_required(view_func):
    """Protect routes so only authenticated users with valid accounts enter.

    Args:
        view_func: Flask view callable to wrap.

    Returns:
        Wrapped view function that redirects unauthenticated sessions to ``/auth``.
    """
    @wraps(view_func)
    def decorated_function(*args, **kwargs):
        user_id = session.get("user_id")
        if not user_id:
            return redirect(url_for("auth"))

        # Guard against stale session cookies if the database was recreated.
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
    """Compute the current consecutive-day streak from ISO completion dates.

    A streak remains active if the user logged today OR yesterday (giving the
    user until the end of today to keep yesterday's streak alive).

    Args:
        completion_dates: List of ``YYYY-MM-DD`` date strings.

    Returns:
        Consecutive streak length in days.
    """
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
    """Calculate the user's longest habit streak and total habit check-ins.

    Args:
        conn: Open SQLite connection.
        user_id: Authenticated user's primary key.

    Returns:
        Tuple of ``(max_streak, total_habit_completions)``.
    """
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
    """Check milestone thresholds and award newly unlocked achievements.

    Args:
        conn: Open SQLite connection.
        user_id: Authenticated user's primary key.

    Returns:
        Tuple of ``(max_streak, completed_tasks)`` for downstream views.
    """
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
    """Fetch shared user profile, recent notifications, and unread badge count.

    Args:
        conn: Open SQLite connection.
        user_id: Authenticated user's primary key.

    Returns:
        Tuple of ``(user_row, recent_notifications, total_unread_count)``.
    """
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
    """Aggregate 7-day habit completion percentages for dashboard charts.

    Args:
        conn: Open SQLite connection.
        user_id: Authenticated user's primary key.

    Returns:
        List of seven dictionaries ordered oldest-to-newest with ``label``,
        ``date``, ``count``, ``total``, and ``pct`` keys.
    """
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


@app.route("/")
def index():
    """Redirect authenticated users to the dashboard or guests to sign in."""
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("auth"))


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
                # Re-seed demo data automatically if the demo record is missing.
                if not user:
                    seed_demo_user(conn)
                    cur.execute(
                        "SELECT id FROM users WHERE email = ?",
                        ("roshini@example.com",),
                    )
                    user = cur.fetchone()
                if user:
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

        # Order Pending tasks before Completed tasks ('Pending' > 'Completed').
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
        weekly_chart=weekly_chart,
        today_str=date.today().isoformat(),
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
                flash("Task added! One step closer to your goals.", "success")
            else:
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
                flash(f"Completed '{task['title']}'!", "success")
            conn.commit()
            evaluate_achievements(conn, user_id)
    finally:
        conn.close()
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
                flash("New habit created! Consistency leads to success.", "success")
            else:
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
            # Keep earned badges at 100% even if a streak resets later.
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
    """Render the dedicated Notifications page listing all user alerts."""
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


def _render_profile_view(active_page: str = "profile"):
    """Load context and render the shared Profile & Settings template."""
    conn = get_db_connection()
    try:
        user, notifications, unread_count = get_common_context(
            conn,
            session["user_id"],
        )
    finally:
        conn.close()

    return render_template(
        "profile.html",
        active_page=active_page,
        user=user,
        notifications=notifications,
        unread_count=unread_count,
    )


@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    """Display and update account profile, companion preferences, and password."""
    if request.method == "POST":
        conn = get_db_connection()
        try:
            user_id = session["user_id"]
            cur = conn.cursor()
            name = request.form.get("name", "").strip()
            email = request.form.get("email", "").strip().lower()
            reminder_time = (
                request.form.get("reminder_time", "08:00 AM").strip()
                or "08:00 AM"
            )
            motivation_type = (
                request.form.get(
                    "motivation_type",
                    "Positive & Friendly",
                ).strip()
                or "Positive & Friendly"
            )
            new_password = request.form.get("new_password", "").strip()

            if name and email:
                cur.execute(
                    "SELECT id FROM users WHERE email = ? AND id != ?",
                    (email, user_id),
                )
                if cur.fetchone():
                    flash(
                        "That email is already in use by another account.",
                        "error",
                    )
                else:
                    cur.execute(
                        """
                        UPDATE users
                        SET name = ?, email = ?, reminder_time = ?,
                            motivation_type = ?
                        WHERE id = ?
                        """,
                        (name, email, reminder_time, motivation_type, user_id),
                    )
                    if new_password:
                        cur.execute(
                            "UPDATE users SET password_hash = ? WHERE id = ?",
                            (generate_password_hash(new_password), user_id),
                        )
                    conn.commit()
                    flash("Profile & settings saved successfully!", "success")
            else:
                flash("Name and email cannot be empty.", "error")
        finally:
            conn.close()
        return redirect(url_for("profile"))

    return _render_profile_view(active_page="profile")


@app.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    """Serve the settings route cleanly using the Profile & Settings view."""
    if request.method == "POST":
        return profile()
    return _render_profile_view(active_page="profile")


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
