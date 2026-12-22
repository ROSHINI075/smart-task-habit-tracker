"""Database initialization, schema migrations, connection helpers, and demo seeding.

This module implements the Data Access Layer for the Smart Task & Habit
Tracker using Python's built-in ``sqlite3`` engine. Foreign-key enforcement
is enabled on every connection so cascading deletes stay consistent across
users, tasks, habits, completions, achievements, notifications, AI messages,
reminders, and security audit logs.
"""

import os
import sqlite3
from datetime import date, timedelta
from typing import Optional

from werkzeug.security import generate_password_hash

from security import encrypt_text

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_NAME = os.path.join(BASE_DIR, "tracker.db")


def get_db_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Open a SQLite connection configured with row mapping and foreign keys.

    Args:
        db_path: Optional filesystem path to the SQLite database file.
            Defaults to the module-level ``DB_NAME`` so tests can override it.

    Returns:
        An active ``sqlite3.Connection`` using ``sqlite3.Row`` rows.
    """
    target_path = db_path or DB_NAME
    conn = sqlite3.connect(target_path)
    conn.row_factory = sqlite3.Row
    # SQLite disables foreign key constraints per connection by default.
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _ensure_column(
    cur: sqlite3.Cursor,
    table_name: str,
    column_name: str,
    column_ddl: str,
) -> None:
    """Add a column to an existing table if it is not yet present."""
    existing = {
        row["name"]
        for row in cur.execute(f"PRAGMA table_info({table_name})").fetchall()
    }
    if column_name not in existing:
        cur.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_ddl}")


def init_db(db_path: Optional[str] = None) -> None:
    """Create all required tables, run safe migrations, and seed demo data.

    Args:
        db_path: Optional filesystem path to the SQLite database file.
    """
    conn = get_db_connection(db_path)
    try:
        cur = conn.cursor()

        # Users table stores credentials, companion settings, and encrypted AI keys.
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                reminder_time TEXT DEFAULT '08:00 AM',
                motivation_type TEXT DEFAULT 'Positive & Friendly',
                ai_provider TEXT DEFAULT 'hybrid',
                ai_api_key_enc TEXT DEFAULT '',
                voice_enabled INTEGER DEFAULT 1,
                desktop_notif_enabled INTEGER DEFAULT 0,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        _ensure_column(cur, "users", "ai_provider", "ai_provider TEXT DEFAULT 'hybrid'")
        _ensure_column(cur, "users", "ai_api_key_enc", "ai_api_key_enc TEXT DEFAULT ''")
        _ensure_column(cur, "users", "voice_enabled", "voice_enabled INTEGER DEFAULT 1")
        _ensure_column(
            cur,
            "users",
            "desktop_notif_enabled",
            "desktop_notif_enabled INTEGER DEFAULT 0",
        )

        # Tasks table tracks prioritized daily and upcoming action items.
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                description TEXT DEFAULT '',
                priority TEXT DEFAULT 'Medium',
                due_date DATE,
                status TEXT DEFAULT 'Pending',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
            )
            """
        )

        # Habits table stores recurring daily or weekly routines.
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS habits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                description TEXT DEFAULT '',
                frequency TEXT DEFAULT 'Daily',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
            )
            """
        )

        # Habit completions record one unique check-in per habit per day.
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS habit_completions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                habit_id INTEGER NOT NULL,
                completed_date DATE NOT NULL,
                UNIQUE(habit_id, completed_date),
                FOREIGN KEY (habit_id) REFERENCES habits (id) ON DELETE CASCADE
            )
            """
        )

        # Achievements persist unlocked badges without duplicate awards.
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS achievements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                earned_date DATE NOT NULL,
                UNIQUE(user_id, title),
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
            )
            """
        )

        # Notifications store motivational feedback and milestone alerts.
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                message TEXT NOT NULL,
                type TEXT DEFAULT 'Motivation',
                is_read INTEGER DEFAULT 0,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
            )
            """
        )

        # Encrypted AI conversation history and actionable task/habit suggestions.
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS ai_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                role TEXT NOT NULL,
                content_enc TEXT NOT NULL,
                suggested_type TEXT DEFAULT 'none',
                suggested_payload TEXT DEFAULT '',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
            )
            """
        )

        # Scheduled custom reminders supporting timed pop-ups and snoozing.
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS reminders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                task_id INTEGER,
                title TEXT NOT NULL,
                remind_at TEXT NOT NULL,
                snoozed_until TEXT DEFAULT '',
                is_active INTEGER DEFAULT 1,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
                FOREIGN KEY (task_id) REFERENCES tasks (id) ON DELETE CASCADE
            )
            """
        )

        # Security audit log records authentication, encryption, and export events.
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS security_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                event_type TEXT NOT NULL,
                details TEXT DEFAULT '',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
            )
            """
        )

        conn.commit()
        seed_demo_user(conn)
    finally:
        conn.close()


def seed_demo_user(conn: sqlite3.Connection) -> None:
    """Populate a pre-seeded demo account with sample tasks, habits, and logs.

    Skips seeding if ``roshini@example.com`` already exists.
    """
    cur = conn.cursor()
    cur.execute("SELECT id FROM users WHERE email = ?", ("roshini@example.com",))
    if cur.fetchone():
        return

    today = date.today()
    cur.execute(
        """
        INSERT INTO users (
            name, email, password_hash, reminder_time, motivation_type,
            ai_provider, ai_api_key_enc, voice_enabled, desktop_notif_enabled
        )
        VALUES (?, ?, ?, ?, ?, 'hybrid', '', 1, 0)
        """,
        (
            "Roshini P",
            "roshini@example.com",
            generate_password_hash("password123"),
            "08:00 AM",
            "Positive & Friendly",
        ),
    )
    user_id = cur.lastrowid

    # Sample Tasks matching UI mockup
    tasks = [
        (
            "Complete project documentation",
            "Finalize Week 2 architecture & implementation",
            "High",
            today.isoformat(),
            "Pending",
        ),
        (
            "Study DSA for 1 hour",
            "Practice trees and dynamic programming",
            "Medium",
            today.isoformat(),
            "Pending",
        ),
        (
            "Exercise",
            "30 minutes cardio and stretching",
            "Low",
            (today + timedelta(days=1)).isoformat(),
            "Pending",
        ),
        (
            "Read tech article",
            "Flask three-tier architecture patterns",
            "Low",
            (today + timedelta(days=1)).isoformat(),
            "Completed",
        ),
        (
            "Prepare presentation",
            "Slide deck for internship demo",
            "Medium",
            (today + timedelta(days=4)).isoformat(),
            "Completed",
        ),
    ]
    cur.executemany(
        """
        INSERT INTO tasks (user_id, title, description, priority, due_date, status)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        [(user_id, *t) for t in tasks],
    )

    # Sample Habits matching UI mockup
    habits = [
        ("Drink Water", "8 glasses of water daily", "Daily", 10),
        ("Read 20 minutes", "Non-fiction or technical reading", "Daily", 5),
        ("Meditation", "10 minutes mindful breathing", "Daily", 3),
        ("Exercise", "Daily physical activity", "Daily", 7),
        ("No Sugar", "Avoid refined sugar", "Daily", 2),
    ]
    for name, desc, freq, streak_days in habits:
        cur.execute(
            "INSERT INTO habits (user_id, name, description, frequency) VALUES (?, ?, ?, ?)",
            (user_id, name, desc, freq),
        )
        habit_id = cur.lastrowid
        for d in range(streak_days):
            comp_date = (today - timedelta(days=d)).isoformat()
            cur.execute(
                "INSERT OR IGNORE INTO habit_completions (habit_id, completed_date) VALUES (?, ?)",
                (habit_id, comp_date),
            )

    # Sample Achievements
    achievements = [
        ("Week Warrior", "Maintain 7 day streak", (today - timedelta(days=3)).isoformat()),
        ("First Step", "Complete your first task or habit", (today - timedelta(days=9)).isoformat()),
    ]
    cur.executemany(
        """
        INSERT OR IGNORE INTO achievements (user_id, title, description, earned_date)
        VALUES (?, ?, ?, ?)
        """,
        [(user_id, *a) for a in achievements],
    )

    # Sample Notifications
    notifications = [
        ("You've come this far. Keep going. One small step today is enough.", "Motivation"),
        ("Achievement Unlocked: Week Warrior! 7-day habit streak reached.", "Achievement"),
        ("Reminder: Complete project documentation is due today.", "Reminder"),
    ]
    cur.executemany(
        "INSERT INTO notifications (user_id, message, type) VALUES (?, ?, ?)",
        [(user_id, *n) for n in notifications],
    )

    # Sample Custom Reminder & Encrypted AI Greeting
    cur.execute(
        """
        INSERT INTO reminders (user_id, task_id, title, remind_at, is_active)
        VALUES (?, NULL, ?, '08:00 AM', 1)
        """,
        (user_id, "Morning habit & top priority review"),
    )
    welcome_ai = (
        "Hi Roshini! Ask me for study ideas, task prioritization, or tap the mic "
        "to talk through your plan for today."
    )
    cur.execute(
        """
        INSERT INTO ai_messages (user_id, role, content_enc, suggested_type, suggested_payload)
        VALUES (?, 'assistant', ?, 'none', '')
        """,
        (user_id, encrypt_text(welcome_ai)),
    )
    cur.execute(
        """
        INSERT INTO security_logs (user_id, event_type, details)
        VALUES (?, 'register', 'Demo workspace initialized with encrypted AI store')
        """,
        (user_id,),
    )
    conn.commit()
