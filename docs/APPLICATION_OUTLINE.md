# Smart Task & Habit Tracker — Application Outline

**Tagline:** *Your Companion for Consistent Growth*  
**Philosophy:** *"Become Better Than Yesterday"*  
**Behavioral Loop:** `Celebrate → Encourage → Plan → Act → Achieve`

---

## 1. Architecture Overview (Three-Tier Layered Design)

1. **Presentation Layer**
   - **Flask Jinja2 Edition:** [home.html](file:///d:/My%20files/smart_task_habit_tracker/templates/home.html), [base.html](file:///d:/My%20files/smart_task_habit_tracker/templates/base.html) + 8 templates, [static/css/style.css](file:///d:/My%20files/smart_task_habit_tracker/static/css/style.css), [static/js/main.js](file:///d:/My%20files/smart_task_habit_tracker/static/js/main.js)
   - **Standalone Browser Edition:** [standalone/index.html](file:///d:/My%20files/smart_task_habit_tracker/standalone/index.html), [standalone/style.css](file:///d:/My%20files/smart_task_habit_tracker/standalone/style.css), [standalone/app.js](file:///d:/My%20files/smart_task_habit_tracker/standalone/app.js) (`localStorage` + Web Crypto AES-GCM)
2. **Application & Security Layer** ([app.py](file:///d:/My%20files/smart_task_habit_tracker/app.py), [security.py](file:///d:/My%20files/smart_task_habit_tracker/security.py))
   - Session authentication (`login_required`, `remember_me` 30-day permanent sessions), per-session CSRF token validation, HTTP security headers
   - Encrypt-then-MAC symmetric encryption (`enc:v1:...`) for stored API keys and AI conversation records
   - Hybrid AI Assistant (offline context-aware engine + optional Gemini/OpenAI API + Web Speech voice I/O)
   - Timed reminder pop-up scheduler (`api_due_reminders`, snooze, dismiss) and achievement engine
3. **Data Layer** ([database.py](file:///d:/My%20files/smart_task_habit_tracker/database.py))
   - SQLite relational schema (`users`, `tasks`, `habits`, `habit_completions`, `achievements`, `notifications`, `ai_messages`, `reminders`, `security_logs`) with `PRAGMA foreign_keys = ON` and demo user seeding (`roshini@example.com` / `password123`).

---

## 2. Page-by-Page Functional Outline

| # | Screen / Page | Flask Route(s) & Template | Core Functions |
| :-: | :--- | :--- | :--- |
| **1** | **Public Home Page** | `GET /`, `GET /home` (`home.html`) | Product overview, 5-step philosophy loop, Voice AI & encryption highlights, Get Started / Sign In / One-Click Demo CTAs |
| **2** | **Login / Register** | `GET/POST /auth` (`auth.html`) | Sign In, Create Account (password strength meter & duplicate check), eye toggle, `Remember me`, inline Forgot Password helper, One-Click Demo Login |
| **3** | **Dashboard (Home)** | `GET /dashboard` (`dashboard.html`) | Greeting banner, due-today indicator, 3 KPI cards, Companion card + quick AI actions, 7-day consistency chart, Today's Tasks & Habits |
| **4** | **Tasks & Habits** | `/tasks`, `/habits` (`tasks.html`, `habits.html`) | `+ New Task` / `+ New Habit` modals, filters, live search, `⋮` Edit/Delete menus, 7-day circular dots & legend, completion progress bar |
| **5** | **AI Assistant (Text + Voice)** | `GET /ai`, `POST /api/ai/chat`, Floating Drawer (`ai.html`) | Hybrid query/idea engine, Web Speech mic input & auto-speak output, quick prompt chips, one-click `+ Add as Task` / `+ Add as Habit`, encrypted history |
| **6** | **Pop-up & Reminder Notifications** | `/notifications`, `/reminders`, `/api/reminders/*` (`notifications.html`) | Custom reminder scheduler, live in-app Reminder Pop-ups (Snooze 15m / Mark Done / Dismiss), optional browser Desktop Alerts, `All`/`Unread` tabs |
| **7** | **Achievements & Progress** | `GET /achievements` (`achievements.html`) | `All`/`Earned`/`Locked` tabs, 5 milestone badges, Overall Progress bars, weekly consistency snapshot |
| **8** | **Settings (4-Tab)** | `GET/POST /profile`, `/settings` (`profile.html`) | **Profile** (name/email/tone/theme), **Reminders & Alerts**, **AI & Voice** (provider & encrypted API key), **Security & Backup** (password change, security logs, JSON export) |

---

## 3. Design System Tokens

- **Color Palette:** `#6C5CE7` (Primary Purple), `#00B894` (Mint Green), `#FFB703` (Warm Gold), `#FD79A8` (Soft Pink), `#74B9FF` (Sky Blue), `#F1F2F6` (Light Neutral), plus `[data-theme="dark"]`.
- **Typography:** `Poppins` (headings/metrics) & `Inter` (body/UI controls).
- **Icons & Illustrations:** Feather-style inline SVGs + custom SVG illustrations.
