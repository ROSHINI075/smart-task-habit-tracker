# Smart Task & Habit Tracker
**Your Companion for Consistent Growth** — *"Become Better Than Yesterday"*

A full-stack web application built with **Python (Flask)**, **SQLite**, **HTML5**, **CSS3**, **JavaScript**, and **Jinja2**, alongside a **standalone browser-runnable HTML/CSS/JS edition** (`standalone/index.html`) backed by `localStorage` so it runs anywhere with zero setup.

## Visual & UX Highlights
- **Mockup-Aligned Design System:** Primary Purple (`#6C5CE7`), Mint Green (`#00B894`), Warm Gold (`#FFB703`), Soft Pink (`#FD79A8`), Sky Blue (`#74B9FF`), Light Neutral (`#F1F2F6`), plus full Light & Dark mode support (`[data-theme="dark"]`).
- **Typography & Iconography:** `Poppins` SemiBold headings, `Inter` UI/body text, crisp Feather-style inline SVG icons, and custom SVG illustrations (Auth desk-person scene + Mark Twain quote; Dashboard *"Your Companion Says"* potted plant).

## Features
- **Authentication & User Management:** Split-panel Sign In / Create Account tabs, password show/hide eye toggle, *"Remember me"* persistent sessions, password hashing, and One-Click Demo Login (`roshini@example.com` / `password123`).
- **Dashboard (`Celebrate -> Encourage -> Plan -> Act -> Achieve`):** Personalized greeting, 3 KPI cards (Weekly Progress, Habit Streak, Achievements), companion quote card, 7-day consistency bar chart, and side-by-side Today's Tasks & Today's Habits.
- **Task Management:** `"+ New Task"` modal form, `All` / `Pending` / `Completed` tabs, live search, `"⋮"` action menu with Edit modal & Delete, priority pills, due dates, and a bottom completion progress bar.
- **Habit Tracking:** `"+ New Habit"` modal, `All Habits` / `Completed` tabs, live search, 7-day circular status dots with `Completed` / `Not Completed` / `Missed` legend, streak counter, check-in button, and Edit/Delete menu.
- **Achievements & Progress:** `All` / `Earned` / `Locked` filter tabs, color-coded badge cards (`First Step`, `Week Warrior`, `15 Day Streak`, `Task Master`, `30 Day Streak`), and an Overall Progress summary card.
- **Notifications & Profile Settings:** Dedicated `/notifications` center plus topbar bell dropdown (`POST /notifications/read`), and Profile & Settings (`/profile` & `/settings`) for updating name, email, daily reminder time, motivation tone, password, and Dark Mode.

## Project Structure
```text
smart_task_habit_tracker/
├── app.py                     # Flask routes, business logic & achievement engine
├── database.py                # SQLite schema initialization, data access & demo seeding
├── requirements.txt           # Python dependencies
├── .gitignore                 # Git ignore rules
├── README.md                  # Setup, features, docs & test guide
├── docs/
│   └── PROJECT_GUIDE.md       # Complete 6-phase engineering & architecture specification
├── static/
│   ├── css/style.css          # Design tokens, Light/Dark themes & responsive styles
│   └── js/main.js             # Theme toggle, modals, menus, live search, toasts & notifs
├── templates/
│   ├── base.html              # Shared sidebar, topbar & toast layout
│   ├── auth.html              # Split-screen Login / Register / Demo screen
│   ├── dashboard.html         # Home dashboard screen
│   ├── tasks.html             # Task management screen & Add/Edit modals
│   ├── habits.html            # Habit tracker & 7-day dots screen
│   ├── achievements.html      # Milestones & overall progress screen
│   ├── notifications.html     # Dedicated notifications feed
│   └── profile.html           # Profile & settings screen
├── standalone/
│   ├── index.html             # Zero-backend browser edition (LocalStorage)
│   ├── style.css              # Design-token parity stylesheet
│   └── app.js                 # Client-side auth, tasks, habits, streaks & achievements
└── tests/
    ├── test_app.py            # Python unittest suite using a temporary SQLite DB
    └── run_checks.ps1         # PowerShell static QA & integrity verification script
```

## Documentation
See [docs/PROJECT_GUIDE.md](docs/PROJECT_GUIDE.md) for the complete 6-phase engineering specification covering Requirements Analysis, 3-Tier Architecture & ER Schema, Implementation Roadmap, Coding Style Guidelines, Testing Strategy, and Code Review Checklist.

## How to Run

### Option 1: Standalone Browser Edition (No Python Required)
Open `standalone/index.html` directly in your browser (or serve the `standalone/` folder with any static server). It includes the full UI, pre-seeded demo account (`roshini@example.com` / `password123`), persistent `localStorage` state, and a Reset Demo Data option.

### Option 2: Flask + SQLite Full-Stack Edition
1. **Create a virtual environment & install dependencies:**
   ```bash
   python -m venv venv
   venv\Scripts\activate  # On macOS/Linux: source venv/bin/activate
   pip install -r requirements.txt
   ```
2. **Run the Flask server:**
   ```bash
   python app.py
   ```
3. **Open in your browser:**
   Visit `http://127.0.0.1:5000`.

## Running Tests & Quality Checks
Run the automated test suite (isolated on a temporary SQLite database) and static QA checks from the project root:
```powershell
# Python unit & integration tests
python -m unittest discover -s tests -p "test_*.py" -v

# PowerShell static structure, reference & delimiter QA checks
powershell -ExecutionPolicy Bypass -File tests/run_checks.ps1
```
