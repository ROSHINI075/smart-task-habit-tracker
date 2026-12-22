"""Automated unit and integration test suite for Smart Task & Habit Tracker.

Tests authentication, tasks CRUD/toggle/edit, habits CRUD/streaks,
achievement unlocking engine, notifications, and profile/settings updates
against an isolated temporary SQLite database.
"""

import atexit
import gc
import os
import sys
import tempfile
import unittest
from datetime import date, timedelta

# Ensure project root is importable regardless of test runner working directory.
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# Redirect database.DB_NAME to a temporary path BEFORE importing app so that
# app.py's module-level init_db() never touches the workspace tracker.db.
_IMPORT_TMPDIR = tempfile.TemporaryDirectory(prefix="stht_import_")
atexit.register(_IMPORT_TMPDIR.cleanup)

import database  # noqa: E402

database.DB_NAME = os.path.join(_IMPORT_TMPDIR.name, "import_tracker.db")

import app as tracker_app  # noqa: E402


class SmartTrackerTestCase(unittest.TestCase):
    """Integration and unit tests backed by a fresh temporary SQLite DB."""

    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory(prefix="stht_test_")
        database.DB_NAME = os.path.join(self.tmpdir.name, "test_tracker.db")
        database.init_db()

        tracker_app.app.config["TESTING"] = True
        tracker_app.app.config["SECRET_KEY"] = "test-secret-key"
        self.client = tracker_app.app.test_client()

    def tearDown(self):
        gc.collect()
        try:
            self.tmpdir.cleanup()
        except OSError:
            pass

    def _register_user(self, name="Alex Rivera", email="alex@example.com", password="secret123"):
        """Helper to register and log in a fresh user via POST /auth."""
        return self.client.post(
            "/auth",
            data={
                "action": "register",
                "name": name,
                "email": email,
                "password": password,
            },
            follow_redirects=False,
        )

    def _get_user_id(self, email):
        conn = database.get_db_connection()
        row = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        conn.close()
        return row["id"] if row else None

    # ------------------------------------------------------------------
    # Authentication & Session Tests
    # ------------------------------------------------------------------

    def test_unauthenticated_redirects_and_public_home(self):
        # Root '/' renders the public landing Home Page for guests
        home_resp = self.client.get("/", follow_redirects=False)
        self.assertEqual(home_resp.status_code, 200)
        self.assertIn(b"Become Better Than Yesterday", home_resp.data)

        for route in ["/dashboard", "/tasks", "/habits", "/achievements", "/ai", "/notifications", "/profile"]:
            resp = self.client.get(route, follow_redirects=False)
            self.assertEqual(resp.status_code, 302, f"Expected redirect for {route}")
            self.assertIn("/auth", resp.location)

    def test_register_duplicate_login_remember_and_logout(self):
        # Register new user
        resp = self._register_user()
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/dashboard", resp.location)

        # Verify welcome notification was created
        user_id = self._get_user_id("alex@example.com")
        self.assertIsNotNone(user_id)
        conn = database.get_db_connection()
        notifs = conn.execute("SELECT * FROM notifications WHERE user_id = ?", (user_id,)).fetchall()
        conn.close()
        self.assertGreaterEqual(len(notifs), 1)

        # Logout clears session
        resp = self.client.get("/logout", follow_redirects=False)
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/auth", resp.location)

        # Duplicate registration is blocked
        dup = self._register_user(name="Alex Clone", email="alex@example.com", password="other")
        self.assertEqual(dup.status_code, 200)
        self.assertIn(b"already exists", dup.data)

        # Invalid password fails
        bad = self.client.post(
            "/auth",
            data={"action": "login", "email": "alex@example.com", "password": "wrong"},
            follow_redirects=False,
        )
        self.assertEqual(bad.status_code, 200)
        self.assertIn(b"Invalid email or password", bad.data)

        # Valid login with remember_me sets permanent session
        with self.client as c:
            ok = c.post(
                "/auth",
                data={
                    "action": "login",
                    "email": "alex@example.com",
                    "password": "secret123",
                    "remember_me": "on",
                },
                follow_redirects=False,
            )
            self.assertEqual(ok.status_code, 302)
            self.assertIn("/dashboard", ok.location)
            with c.session_transaction() as sess:
                self.assertEqual(sess["user_id"], user_id)
                self.assertTrue(sess.permanent)

    def test_demo_login_and_dashboard(self):
        resp = self.client.post("/auth", data={"action": "demo"}, follow_redirects=True)
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Roshini", resp.data)
        self.assertIn(b"Weekly Progress", resp.data)

    # ------------------------------------------------------------------
    # Tasks CRUD & Toggle Tests
    # ------------------------------------------------------------------

    def test_tasks_crud_edit_toggle_delete_and_ownership(self):
        self._register_user()
        user_id = self._get_user_id("alex@example.com")
        due = (date.today() + timedelta(days=2)).isoformat()

        # Create task
        resp = self.client.post(
            "/tasks",
            data={
                "title": "Write unit tests",
                "description": "Cover all routes",
                "priority": "High",
                "due_date": due,
            },
            follow_redirects=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Write unit tests", resp.data)

        conn = database.get_db_connection()
        task = conn.execute("SELECT * FROM tasks WHERE user_id = ?", (user_id,)).fetchone()
        conn.close()
        self.assertIsNotNone(task)
        self.assertEqual(task["status"], "Pending")
        self.assertEqual(task["priority"], "High")

        # Edit task
        edit_resp = self.client.post(
            f"/tasks/{task['id']}/edit",
            data={
                "title": "Write full unit tests",
                "description": "Updated description",
                "priority": "Low",
                "due_date": due,
            },
            follow_redirects=True,
        )
        self.assertEqual(edit_resp.status_code, 200)
        self.assertIn(b"Write full unit tests", edit_resp.data)

        # Toggle task Pending -> Completed
        self.client.post(f"/tasks/{task['id']}/toggle", follow_redirects=True)
        conn = database.get_db_connection()
        updated = conn.execute("SELECT status FROM tasks WHERE id = ?", (task["id"],)).fetchone()
        conn.close()
        self.assertEqual(updated["status"], "Completed")

        # Filter views
        completed_view = self.client.get("/tasks?filter=Completed")
        self.assertIn(b"Write full unit tests", completed_view.data)
        pending_view = self.client.get("/tasks?filter=Pending")
        self.assertNotIn(b"Write full unit tests", pending_view.data)

        # Toggle back Completed -> Pending
        self.client.post(f"/tasks/{task['id']}/toggle", follow_redirects=True)
        conn = database.get_db_connection()
        reverted = conn.execute("SELECT status FROM tasks WHERE id = ?", (task["id"],)).fetchone()
        conn.close()
        self.assertEqual(reverted["status"], "Pending")

        # Ownership protection: second user cannot delete first user's task
        self.client.get("/logout")
        self._register_user(name="Second User", email="second@example.com", password="pw2")
        self.client.post(f"/tasks/{task['id']}/delete", follow_redirects=True)
        conn = database.get_db_connection()
        still_exists = conn.execute("SELECT id FROM tasks WHERE id = ?", (task["id"],)).fetchone()
        conn.close()
        self.assertIsNotNone(still_exists)

        # Owner deletes task
        self.client.get("/logout")
        self.client.post(
            "/auth",
            data={"action": "login", "email": "alex@example.com", "password": "secret123"},
        )
        self.client.post(f"/tasks/{task['id']}/delete", follow_redirects=True)
        conn = database.get_db_connection()
        deleted = conn.execute("SELECT id FROM tasks WHERE id = ?", (task["id"],)).fetchone()
        conn.close()
        self.assertIsNone(deleted)

    # ------------------------------------------------------------------
    # Habits CRUD & Streak Tests
    # ------------------------------------------------------------------

    def test_calculate_streak_unit_cases(self):
        today = date.today()
        self.assertEqual(tracker_app.calculate_streak([]), 0)
        self.assertEqual(tracker_app.calculate_streak([today.isoformat()]), 1)

        three_days_today = [(today - timedelta(days=i)).isoformat() for i in range(3)]
        self.assertEqual(tracker_app.calculate_streak(three_days_today), 3)

        # Yesterday grace window: streak stays alive before today's check-in
        two_days_yesterday = [(today - timedelta(days=i)).isoformat() for i in range(1, 3)]
        self.assertEqual(tracker_app.calculate_streak(two_days_yesterday), 2)

        # Gap of 2+ days breaks streak
        old_dates = [(today - timedelta(days=4)).isoformat(), (today - timedelta(days=5)).isoformat()]
        self.assertEqual(tracker_app.calculate_streak(old_dates), 0)

    def test_habits_crud_edit_toggle_and_delete(self):
        self._register_user()
        user_id = self._get_user_id("alex@example.com")

        # Create habit
        resp = self.client.post(
            "/habits",
            data={
                "name": "Evening Walk",
                "description": "20 minutes outdoors",
                "frequency": "Daily",
            },
            follow_redirects=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Evening Walk", resp.data)

        conn = database.get_db_connection()
        habit = conn.execute("SELECT * FROM habits WHERE user_id = ?", (user_id,)).fetchone()
        conn.close()
        self.assertIsNotNone(habit)

        # Edit habit
        edit_resp = self.client.post(
            f"/habits/{habit['id']}/edit",
            data={
                "name": "Morning Walk",
                "description": "30 minutes brisk walk",
                "frequency": "Weekly",
            },
            follow_redirects=True,
        )
        self.assertEqual(edit_resp.status_code, 200)
        self.assertIn(b"Morning Walk", edit_resp.data)

        # Toggle habit check-in for today
        self.client.post(f"/habits/{habit['id']}/toggle", follow_redirects=True)
        conn = database.get_db_connection()
        comp = conn.execute(
            "SELECT * FROM habit_completions WHERE habit_id = ? AND completed_date = ?",
            (habit["id"], date.today().isoformat()),
        ).fetchone()
        conn.close()
        self.assertIsNotNone(comp)

        # Filter Completed
        completed_habits = self.client.get("/habits?filter=Completed")
        self.assertIn(b"Morning Walk", completed_habits.data)

        # Toggle again removes today's check-in
        self.client.post(f"/habits/{habit['id']}/toggle", follow_redirects=True)
        conn = database.get_db_connection()
        comp_after = conn.execute(
            "SELECT * FROM habit_completions WHERE habit_id = ? AND completed_date = ?",
            (habit["id"], date.today().isoformat()),
        ).fetchone()
        conn.close()
        self.assertIsNone(comp_after)

        # Delete habit
        self.client.post(f"/habits/{habit['id']}/delete", follow_redirects=True)
        conn = database.get_db_connection()
        deleted = conn.execute("SELECT id FROM habits WHERE id = ?", (habit["id"],)).fetchone()
        conn.close()
        self.assertIsNone(deleted)

    # ------------------------------------------------------------------
    # Achievements Engine Tests
    # ------------------------------------------------------------------

    def test_achievements_engine_thresholds_and_idempotency(self):
        self._register_user()
        user_id = self._get_user_id("alex@example.com")

        conn = database.get_db_connection()
        cur = conn.cursor()

        # Insert 50 completed tasks and a habit with a 30-day streak
        today = date.today()
        for i in range(50):
            cur.execute(
                "INSERT INTO tasks (user_id, title, status) VALUES (?, ?, 'Completed')",
                (user_id, f"Task {i + 1}"),
            )

        cur.execute(
            "INSERT INTO habits (user_id, name, frequency) VALUES (?, 'Deep Work', 'Daily')",
            (user_id,),
        )
        habit_id = cur.lastrowid
        for d in range(30):
            cur.execute(
                "INSERT INTO habit_completions (habit_id, completed_date) VALUES (?, ?)",
                (habit_id, (today - timedelta(days=d)).isoformat()),
            )
        conn.commit()

        max_streak, completed_tasks = tracker_app.evaluate_achievements(conn, user_id)
        self.assertEqual(max_streak, 30)
        self.assertEqual(completed_tasks, 50)

        earned = cur.execute(
            "SELECT title FROM achievements WHERE user_id = ?", (user_id,)
        ).fetchall()
        earned_titles = {row["title"] for row in earned}
        expected_titles = {
            "First Step",
            "Week Warrior",
            "15 Day Streak",
            "Task Master",
            "30 Day Streak",
        }
        self.assertEqual(earned_titles, expected_titles)

        # Re-evaluating should not duplicate achievement rows
        tracker_app.evaluate_achievements(conn, user_id)
        count_after = cur.execute(
            "SELECT COUNT(*) FROM achievements WHERE user_id = ?", (user_id,)
        ).fetchone()[0]
        conn.close()
        self.assertEqual(count_after, 5)

        # Verify achievements view and filter tabs
        resp_all = self.client.get("/achievements")
        self.assertEqual(resp_all.status_code, 200)
        self.assertIn(b"Task Master", resp_all.data)

        resp_locked = self.client.get("/achievements?filter=Locked")
        self.assertEqual(resp_locked.status_code, 200)
        self.assertNotIn(b"Task Master", resp_locked.data)

    # ------------------------------------------------------------------
    # Notifications & Profile / Settings Tests
    # ------------------------------------------------------------------

    def test_notifications_page_and_mark_read(self):
        self._register_user()
        user_id = self._get_user_id("alex@example.com")

        page = self.client.get("/notifications")
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"Welcome Alex Rivera", page.data)

        unread_page = self.client.get("/notifications?filter=Unread")
        self.assertEqual(unread_page.status_code, 200)
        self.assertIn(b"Welcome Alex Rivera", unread_page.data)

        conn = database.get_db_connection()
        notif_id = conn.execute(
            "SELECT id FROM notifications WHERE user_id = ? LIMIT 1",
            (user_id,),
        ).fetchone()["id"]
        conn.close()

        single_resp = self.client.post(f"/notifications/{notif_id}/read", follow_redirects=False)
        self.assertEqual(single_resp.status_code, 302)

        mark_resp = self.client.post("/notifications/read")
        self.assertEqual(mark_resp.status_code, 200)
        self.assertEqual(mark_resp.get_json(), {"status": "ok"})

        conn = database.get_db_connection()
        unread = conn.execute(
            "SELECT COUNT(*) FROM notifications WHERE user_id = ? AND is_read = 0",
            (user_id,),
        ).fetchone()[0]
        conn.close()
        self.assertEqual(unread, 0)

        del_resp = self.client.post(f"/notifications/{notif_id}/delete", follow_redirects=False)
        self.assertEqual(del_resp.status_code, 302)
        conn = database.get_db_connection()
        remaining = conn.execute(
            "SELECT COUNT(*) FROM notifications WHERE id = ?",
            (notif_id,),
        ).fetchone()[0]
        conn.close()
        self.assertEqual(remaining, 0)

    def test_profile_settings_and_password_update(self):
        self._register_user()
        user_id = self._get_user_id("alex@example.com")

        # /settings should render or redirect cleanly to profile
        settings_resp = self.client.get("/settings", follow_redirects=True)
        self.assertEqual(settings_resp.status_code, 200)
        self.assertIn(b"alex@example.com", settings_resp.data)

        # Reject duplicate email belonging to demo user
        dup_resp = self.client.post(
            "/profile",
            data={
                "name": "Alex Updated",
                "email": "roshini@example.com",
                "reminder_time": "07:30 AM",
                "motivation_type": "Direct & Focused",
            },
            follow_redirects=True,
        )
        self.assertEqual(dup_resp.status_code, 200)
        self.assertIn(b"already in use", dup_resp.data)

        # Update profile and password
        ok_resp = self.client.post(
            "/profile",
            data={
                "name": "Alex Updated",
                "email": "alex.updated@example.com",
                "reminder_time": "07:30 AM",
                "motivation_type": "Direct & Focused",
                "new_password": "newpassword456",
            },
            follow_redirects=True,
        )
        self.assertEqual(ok_resp.status_code, 200)
        self.assertIn(b"Alex Updated", ok_resp.data)

        conn = database.get_db_connection()
        user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        conn.close()
        self.assertEqual(user["email"], "alex.updated@example.com")
        self.assertEqual(user["reminder_time"], "07:30 AM")
        self.assertEqual(user["motivation_type"], "Direct & Focused")

        # Verify login works with updated password
        self.client.get("/logout")
        relogin = self.client.post(
            "/auth",
            data={
                "action": "login",
                "email": "alex.updated@example.com",
                "password": "newpassword456",
            },
            follow_redirects=False,
        )
        self.assertEqual(relogin.status_code, 302)
        self.assertIn("/dashboard", relogin.location)

    # ------------------------------------------------------------------
    # Security, Hybrid AI, Reminders & Export Tests
    # ------------------------------------------------------------------

    def test_security_encryption_and_csrf(self):
        import security

        secret = "sk-test-1234567890abcdef"
        enc = security.encrypt_text(secret)
        self.assertTrue(enc.startswith("enc:v1:"))
        self.assertNotIn(secret, enc)
        self.assertEqual(security.decrypt_text(enc), secret)

        # Tampered ciphertext fails MAC verification cleanly
        tampered = enc[:-4] + ("AAAA" if not enc.endswith("AAAA") else "BBBB")
        self.assertEqual(security.decrypt_text(tampered), "")
        self.assertEqual(security.mask_api_key(secret), "sk-t••••••cdef")

        # CSRF enforcement rejects missing token when enabled
        tracker_app.app.config["ENFORCE_CSRF_IN_TESTS"] = True
        try:
            resp = self.client.post("/auth", data={"action": "demo"})
            self.assertEqual(resp.status_code, 403)
        finally:
            tracker_app.app.config["ENFORCE_CSRF_IN_TESTS"] = False

    def test_ai_chat_reminders_and_export(self):
        self._register_user()
        user_id = self._get_user_id("alex@example.com")

        # Hybrid AI chat stores encrypted history and returns task suggestion
        ai_resp = self.client.post(
            "/api/ai/chat",
            json={"message": "Give me study ideas"},
        )
        self.assertEqual(ai_resp.status_code, 200)
        payload = ai_resp.get_json()
        self.assertIn("reply", payload)
        self.assertEqual(payload["suggested_type"], "task")

        conn = database.get_db_connection()
        row = conn.execute(
            "SELECT content_enc FROM ai_messages WHERE user_id = ? ORDER BY id DESC LIMIT 1",
            (user_id,),
        ).fetchone()
        conn.close()
        self.assertTrue(row["content_enc"].startswith("enc:v1:"))

        # Custom reminder create, due check, snooze, and dismiss
        self.client.post(
            "/reminders",
            data={"title": "Test due reminder", "remind_at": "00:00"},
            follow_redirects=False,
        )
        due_resp = self.client.get("/api/reminders/due")
        self.assertEqual(due_resp.status_code, 200)
        due_items = [d for d in due_resp.get_json()["due"] if d["kind"] == "reminder"]
        self.assertGreaterEqual(len(due_items), 1)
        rid = due_items[0]["id"]

        snooze_resp = self.client.post(f"/api/reminders/{rid}/snooze")
        self.assertEqual(snooze_resp.status_code, 200)
        dismiss_resp = self.client.post(f"/api/reminders/{rid}/dismiss", headers={"Accept": "application/json"})
        self.assertEqual(dismiss_resp.status_code, 200)

        # Export JSON excludes password hash & logs audit event
        export_resp = self.client.get("/api/export")
        self.assertEqual(export_resp.status_code, 200)
        export_data = export_resp.get_json()
        self.assertNotIn("password_hash", export_data["user"])
        self.assertGreaterEqual(len(export_data["ai_messages"]), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
