# Smart Task & Habit Tracker (GrowthTrack)
**Your Companion for Consistent Growth** — *"Become Better Than Yesterday"*

A complete full-stack web application built with **Python (Flask)**, **SQLite**, **HTML5**, **CSS3**, and **JavaScript**, paired with a **zero-backend standalone browser edition** (`standalone/index.html`) powered by `localStorage` and Web Crypto **AES-GCM**.

## Key Features
- **Public Home Page & Authentication:** Welcoming landing page (`/`), secure registration/login (`/auth`), PBKDF2 password hashing, `Remember me` sessions, CSRF protection, and One-Click Demo Login (`roshini@example.com` / `password123`).
- **Dashboard (`Celebrate → Encourage → Plan → Act → Achieve`):** Weekly progress ring, habit streak KPI, unlocked achievements, companion quotes, 7-day consistency bar chart, and quick task/habit toggles.
- **Task & Habit Management:** Modals to create/edit tasks and habits, `⋮` action menus, live search, status filters, 7-day habit consistency dots (`Completed`, `Not Completed`, `Missed`), and streak calculation.
- **Hybrid Voice & Text AI Assistant:** Dedicated AI Studio (`/ai`) plus a floating AI Companion drawer on every page. Supports text queries, brainstorming ideas, **Web Speech API** microphone input & spoken voice replies, one-click **"+ Add as Task / Habit"**, and optional Gemini/OpenAI API key integration.
- **Pop-up & Scheduled Reminder Notifications:** Custom timed reminders, live in-app reminder pop-ups (**Snooze 15m**, **Mark Done**, **Dismiss**), optional browser desktop notifications, and a full Notifications center (`/notifications`).
- **4-Tab Settings, Encryption & Backups:** Tabbed settings for Profile, Reminders & Alerts, AI & Voice, and Security & Backup (encrypted API keys & AI chat history at rest, security activity log, and one-click JSON record export).

## Project Structure
```text
smart_task_habit_tracker/
├── app.py                   # Flask routes, Hybrid AI engine, reminders & CSRF controls
├── database.py              # SQLite schema, migrations, and demo seeding
├── security.py              # CSRF tokens, password strength & authenticated encryption
├── requirements.txt         # Python dependencies
├── README.md                # Setup and overview
├── docs/
│   ├── APPLICATION_OUTLINE.md
│   └── PROJECT_GUIDE.md
├── static/
│   ├── css/style.css
│   └── js/main.js
├── templates/
│   ├── home.html            # Public welcome home page
│   ├── base.html            # App shell + floating AI Voice drawer + reminder popups
│   ├── auth.html            # Login & registration
│   ├── dashboard.html       # Main dashboard
│   ├── tasks.html           # Task management
│   ├── habits.html          # Habit tracker
│   ├── achievements.html    # Milestones & analytics
│   ├── ai.html              # AI & Voice Studio
│   ├── notifications.html   # Notifications & scheduled reminders
│   └── profile.html         # 4-tab Settings & Security
├── standalone/
│   ├── index.html           # Zero-backend browser edition
│   ├── style.css
│   └── app.js               # LocalStorage + Web Crypto AES-GCM + Web Speech voice
└── tests/
    ├── test_app.py          # Unit & integration tests
    └── run_checks.ps1       # Automated static QA suite
```

## How to Run
1. **Standalone Browser Edition (Zero Setup):** Open `standalone/index.html` via a local HTTP server (or visit `http://127.0.0.1:8095/` if already running).
2. **Flask + SQLite Full-Stack Edition:**
   ```bash
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   python app.py
   ```
   Visit `http://127.0.0.1:5000`.
3. **Run Quality Checks:**
   ```powershell
   powershell -ExecutionPolicy Bypass -File tests\run_checks.ps1
   ```
