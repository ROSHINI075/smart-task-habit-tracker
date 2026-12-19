# Smart Task & Habit Tracker — Application Outline

**Tagline:** *Your Companion for Consistent Growth*  
**Philosophy:** *"Become Better Than Yesterday"*  
**Behavioral Loop:** `Celebrate → Encourage → Plan → Act → Achieve`

---

## 1. Architecture Overview (Three-Tier Layered Design)

1. **Presentation Layer**
   - **Flask Jinja2 Edition:** [templates/base.html](file:///d:/My%20files/smart_task_habit_tracker/templates/base.html) + 7 screen templates, [static/css/style.css](file:///d:/My%20files/smart_task_habit_tracker/static/css/style.css), [static/js/main.js](file:///d:/My%20files/smart_task_habit_tracker/static/js/main.js)
   - **Standalone Browser Edition:** [standalone/index.html](file:///d:/My%20files/smart_task_habit_tracker/standalone/index.html), [standalone/style.css](file:///d:/My%20files/smart_task_habit_tracker/standalone/style.css), [standalone/app.js](file:///d:/My%20files/smart_task_habit_tracker/standalone/app.js) (`localStorage`)
2. **Application Layer** ([app.py](file:///d:/My%20files/smart_task_habit_tracker/app.py))
   - Session authentication (`login_required`, `remember_me` 30-day permanent sessions)
   - Task & habit CRUD, completion toggling, live streak engine (`calculate_streak`)
   - Milestone evaluation (`evaluate_achievements`), notification triggers, and weekly consistency analytics
3. **Data Layer** ([database.py](file:///d:/My%20files/smart_task_habit_tracker/database.py))
   - SQLite relational schema (`users`, `tasks`, `habits`, `habit_completions`, `achievements`, `notifications`) with `PRAGMA foreign_keys = ON` and automatic demo user seeding (`roshini@example.com` / `password123`).

---

## 2. Page-by-Page Functional Outline

| # | Screen / Page | Flask Route(s) & Template | Core Functions Verified |
| :-: | :--- | :--- | :--- |
| **1** | **Login / Register** | `GET/POST /auth` (`auth.html`) | Sign In, Create Account (with duplicate-email check & tab persistence), Password show/hide toggle, `Remember me`, inline Forgot Password helper, One-Click Demo Login |
| **2** | **Dashboard (Home)** | `GET /dashboard` (`dashboard.html`) | Greeting banner, 3 KPI cards (Weekly Progress ring, Habit Streak, Achievements), lavender "Your Companion Says" quote card, 7-day consistency chart, Today's Tasks & Today's Habits quick-toggles |
| **3** | **Tasks** | `GET/POST /tasks`, `/tasks/<id>/edit`, `/toggle`, `/delete` (`tasks.html`) | `+ New Task` modal, `All`/`Pending`/`Completed` filter tabs, live search, priority badges (`High`/`Medium`/`Low`), `⋮` Edit/Delete menu, bottom completion progress bar |
| **4** | **Habits** | `GET/POST /habits`, `/habits/<id>/edit`, `/toggle`, `/delete` (`habits.html`) | `+ New Habit` modal, `All Habits`/`Completed` filter tabs, live search, 7-day circular dots + legend (`Completed`, `Not Completed`, `Missed`), streak counter, check-in toggle, `⋮` Edit/Delete menu |
| **5** | **Achievements & Progress** | `GET /achievements` (`achievements.html`) | `All`/`Earned`/`Locked` filter tabs, 5 dynamic badges (`First Step`, `Week Warrior`, `15 Day Streak`, `Task Master`, `30 Day Streak`), Overall Progress bars (`Tasks Completed`, `Habits Consistency`, `Total Achievements`), weekly chart |
| **6** | **Notifications** | `GET /notifications`, `POST /notifications/read`, `/<id>/read`, `/<id>/delete` (`notifications.html`) | Topbar bell dropdown + dedicated page, `All`/`Unread` tabs, live search, `Mark All Read`, per-item `Mark read` and `Dismiss` |
| **7** | **Profile & Settings** | `GET/POST /profile`, `GET/POST /settings` (`profile.html`) | Update Name, Email (duplicate check), Daily Reminder Time, Motivation Type, Change Password reveal + eye toggle, Dark Mode switch, Companion Schedule summary, Demo Data reset (standalone) |

---

## 3. Design System Tokens

- **Color Palette:** `#6C5CE7` (Primary Purple), `#00B894` (Mint Green), `#FFB703` (Warm Gold), `#FD79A8` (Soft Pink), `#74B9FF` (Sky Blue), `#F1F2F6` (Light Neutral), plus `[data-theme="dark"]`.
- **Typography:** `Poppins` (headings/metrics) & `Inter` (body/UI controls).
- **Icons & Illustrations:** Feather-style inline SVGs + custom SVG illustrations (Auth desk-person & Dashboard potted plant).
