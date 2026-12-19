# Smart Task & Habit Tracker — Engineering & Project Guide

**Tagline:** *Your Companion for Consistent Growth*  
**Core Philosophy:** *"Become Better Than Yesterday"*  
**Editions:** Full-Stack Python/Flask + SQLite Web App & Zero-Backend Standalone Browser App (`localStorage`)

---

## Table of Contents
1. [Project Planning & Requirements Analysis](#1-project-planning--requirements-analysis)
2. [System Architecture Design & UI/UX Mockups](#2-system-architecture-design--uiux-mockups)
3. [Implementation Roadmap & Code Structure](#3-implementation-roadmap--code-structure)
4. [Coding Style Guidelines & Inline Documentation](#4-coding-style-guidelines--inline-documentation)
5. [Testing Strategy & Quality Assurance](#5-testing-strategy--quality-assurance)
6. [Final Integration & Code Review Strategy](#6-final-integration--code-review-strategy)

---

## 1. Project Planning & Requirements Analysis

### 1.1 Product Vision & Philosophy
Smart Task & Habit Tracker (**GrowthTrack**) is designed around the behavioral loop **Celebrate → Encourage → Plan → Act → Achieve**. Rather than overwhelming users with rigid, sterile checklists, the application pairs practical daily task execution with habit-streak psychology and gentle companion encouragement so every small step compounds into lasting momentum.

### 1.2 Functional Requirements

| ID | Module | Requirement Description |
| :--- | :--- | :--- |
| **FR-01** | Authentication | Users can register with name, email, and password, sign in with credentials, toggle "Remember me" persistent sessions, sign out, or launch a one-click Demo Login (`roshini@example.com` / `password123`). |
| **FR-02** | Dashboard | Authenticated users see a personalized greeting, 3 KPI cards (Weekly Progress, Habit Streak, Achievements), a "Your Companion Says" motivational quote card, a 7-day habit consistency bar chart, and side-by-side Today's Tasks and Today's Habits quick-toggle widgets. |
| **FR-03** | Task Management | Users can create tasks (title, description, priority `Low`/`Medium`/`High`, due date), edit existing tasks via modal, toggle status (`Pending` ↔ `Completed`), delete tasks, live-search by text, filter by `All` / `Pending` / `Completed`, and track completion via a bottom progress bar. |
| **FR-04** | Habit Tracking | Users can create habits (name, description, frequency `Daily`/`Weekly`), edit/delete habits, toggle today's check-in, inspect 7-day completion dots (`Completed`, `Not Completed`, `Missed`), filter by `All Habits` / `Completed`, live-search, and view live consecutive-day streaks. |
| **FR-05** | Achievements Engine | The system automatically evaluates user milestones (`First Step`, `Week Warrior`, `15 Day Streak`, `Task Master`, `30 Day Streak`), records unlock dates idempotently, computes progress percentages, and filters badges by `All` / `Earned` / `Locked` alongside an Overall Progress summary card. |
| **FR-06** | Notifications | Positive feedback, reminder, and badge-unlock alerts are stored per user, displayed in a topbar dropdown bell and a dedicated `/notifications` page, and can be marked as read via `POST /notifications/read`. |
| **FR-07** | Profile & Settings | Users can update their name, email (with duplicate-email validation), daily reminder time, motivation tone (`Positive & Friendly`, `Direct & Focused`, `Gentle & Mindful`), optional password, and Light/Dark theme preference. |
| **FR-08** | Dual-Edition Parity | Both the Flask + SQLite full-stack edition and the zero-setup `standalone/` browser edition (`localStorage`) implement identical workflows, visual polish, and demo data seeding. |

### 1.3 Non-Functional Requirements

| Category | Target & Specification |
| :--- | :--- |
| **Performance** | Page responses under 150 ms locally for standard SQLite queries; instant client-side search/filter without full-page reloads where possible. |
| **Security** | Passwords hashed using Werkzeug PBKDF2 (`generate_password_hash` / `check_password_hash`); parameterized SQL queries throughout to prevent SQL injection; strict `user_id` ownership checks on every CRUD mutation; `PRAGMA foreign_keys = ON` enforced per connection. |
| **Usability & Accessibility** | Semantic HTML5 landmarks, keyboard-accessible modals and dropdowns, clear contrast ratios in both Light and Dark themes, and responsive drawer navigation below tablet breakpoints. |
| **Maintainability** | Modular separation across routing/business logic (`app.py`), persistence (`database.py`), templates (`templates/`), styling (`static/css/`), client behavior (`static/js/`), and automated verification (`tests/`). |
| **Portability** | Runs on Windows, macOS, and Linux with Python 3.10+ and Flask 3.0.3, or offline directly from `standalone/index.html` in any modern browser. |

### 1.4 User Stories
- **As a new user**, I want a one-click demo login so I can explore populated tasks, streaks, and badges before creating my own account.
- **As a daily planner**, I want to filter tasks by status, search in real time, and edit priorities or due dates without losing context.
- **As a habit builder**, I want visual 7-day dots distinguishing today's pending habit from missed days so I know what still needs attention today.
- **As a returning learner**, I want unlocked achievement badges and supportive notifications so consistency feels rewarding.

---

## 2. System Architecture Design & UI/UX Mockups

### 2.1 Three-Tier Architecture
The Flask edition follows a classic three-tier web architecture, while the Standalone edition mirrors the same state transitions inside the browser using `localStorage`.

```mermaid
flowchart LR
    U["Browser Client (HTML5, CSS3, ES6+ JS)"] -->|"HTTP / Form & Fetch Requests"| C["Application Tier (Flask app.py + Jinja2)"]
    C -->|"Parameterized SQL (sqlite3)"| D["Data Tier (SQLite tracker.db)"]
    C -->|"Server-Rendered HTML / JSON"| U
    S["Standalone Browser Client (standalone/index.html)"] -->|"State Engine (standalone/app.js)"| L["Browser Storage (localStorage)"]
```

### 2.2 Entity-Relationship (ER) Schema
All relational tables enforce `FOREIGN KEY ... ON DELETE CASCADE` from `users` downward, with uniqueness constraints preventing duplicate habit check-ins on the same date or duplicate badge unlocks per user.

```mermaid
erDiagram
    users ||--o{ tasks : owns
    users ||--o{ habits : tracks
    users ||--o{ achievements : earns
    users ||--o{ notifications : receives
    habits ||--o{ habit_completions : logs

    users {
        INTEGER id PK
        TEXT name
        TEXT email UK
        TEXT password_hash
        TEXT reminder_time
        TEXT motivation_type
        DATETIME created_at
    }
    tasks {
        INTEGER id PK
        INTEGER user_id FK
        TEXT title
        TEXT description
        TEXT priority
        DATE due_date
        TEXT status
        DATETIME created_at
    }
    habits {
        INTEGER id PK
        INTEGER user_id FK
        TEXT name
        TEXT description
        TEXT frequency
        DATETIME created_at
    }
    habit_completions {
        INTEGER id PK
        INTEGER habit_id FK
        DATE completed_date
    }
    achievements {
        INTEGER id PK
        INTEGER user_id FK
        TEXT title
        TEXT description
        DATE earned_date
    }
    notifications {
        INTEGER id PK
        INTEGER user_id FK
        TEXT message
        TEXT type
        INTEGER is_read
        DATETIME created_at
    }
```

### 2.3 Design System: Color Palette & Typography

| Token Role | Hex / Font | Usage |
| :--- | :--- | :--- |
| **Primary Purple** | `#6C5CE7` | Primary CTAs, active sidebar states, focus rings, brand accents |
| **Mint Green** | `#00B894` | Completed states, positive progress, earned badges |
| **Warm Gold** | `#FFB703` | Streaks, medium priority accents, trophy highlights |
| **Soft Pink** | `#FD79A8` | High-priority badges, companion highlights, alert accents |
| **Sky Blue** | `#74B9FF` | Informational accents, chart gradients, milestone cards |
| **Light Neutral** | `#F1F2F6` | Neutral surfaces, muted backgrounds, subtle dividers |
| **Dark Surface** | `[data-theme="dark"]` | Deep slate surfaces (`#0F111A` / `#181B29`) with high-contrast text |
| **Headings** | `Poppins` (SemiBold / Bold) | Page headings, KPI values, brand wordmark, modal headers |
| **Body & UI** | `Inter` (400 / 500 / 600) | Forms, task rows, habit descriptions, navigation, tooltips |
| **Iconography** | Feather-style inline SVGs | Crisp 2px-stroke vector icons across sidebar, topbar, and cards |

### 2.4 Six-Screen User Flow
1. **Authentication (`/auth`)**: Split-panel screen with a soft lavender left hero ("Welcome Back! Good to see you again.", desk-person SVG illustration, and Mark Twain quote) and a right card featuring Sign In / Create Account tabs, password show/hide eye toggle, Remember me checkbox, and One-Click Demo Login.
2. **Home Dashboard (`/dashboard`)**: Personalized greeting (`"Good Morning, <Name>!"` + `"You're doing better than yesterday."`), 3 KPI summary cards (Weekly Progress, Habit Streak, Achievements), lavender `"Your Companion Says"` card with potted-plant SVG illustration, 7-day consistency bar chart, and side-by-side Today's Tasks & Today's Habits checklists.
3. **Tasks (`/tasks`)**: `"+ New Task"` modal trigger, `All` / `Pending` / `Completed` filter tabs, live client-side search, priority pills, due dates, `"⋮"` action menu for Edit modal (`POST /tasks/<id>/edit`) and Delete (`POST /tasks/<id>/delete`), and a bottom completion progress bar.
4. **Habits (`/habits`)**: `"+ New Habit"` modal trigger, `All Habits` / `Completed` tabs, live search, 7-day circular status dots with explicit legend (`Completed`, `Not Completed`, `Missed`), streak counter, daily check-in button, and Edit/Delete menu.
5. **Achievements (`/achievements`)**: `All` / `Earned` / `Locked` filter tabs, color-coded badge cards (mint, gold, sky-blue, locked grey) with progress bars, and an Overall Progress card summarizing Tasks Completed, Habits Consistency, and Total Achievements.
6. **Notifications & Profile (`/notifications`, `/profile`, `/settings`)**: Full notification feed with mark-all-read support, plus a Profile & Settings card with user avatar, Name, Email, Daily Reminder Time, Motivation Type, optional password update, Save/Cancel controls, and Dark Mode toggle.

---

## 3. Implementation Roadmap & Code Structure

### 3.1 Delivery Milestones

| Milestone | Scope | Key Deliverables |
| :--- | :--- | :--- |
| **M1: Foundation** | Schema & Auth | SQLite DDL (`database.py`), demo seeding, PBKDF2 auth, session handling |
| **M2: Core Productivity** | Tasks & Habits | Full CRUD (`add`, `edit`, `toggle`, `delete`), streak algorithm, 7-day window |
| **M3: Engagement Engine** | Dashboard & Badges | KPI aggregation, weekly chart calculation, `evaluate_achievements()`, notifications |
| **M4: Visual Refresh** | Mockup Alignment | Feather SVG icons, custom auth/companion SVGs, modals, `"⋮"` menus, Light/Dark CSS |
| **M5: Standalone Parity** | Browser Edition | Zero-backend `standalone/` SPA mirroring all Flask features via `localStorage` |
| **M6: QA & Docs** | Verification & Guide | `tests/test_app.py`, `tests/run_checks.ps1`, `docs/PROJECT_GUIDE.md`, `README.md` |

### 3.2 Repository Module Breakdown

```text
smart_task_habit_tracker/
├── app.py                     # Flask app factory/routes, streak & achievement engine
├── database.py                # SQLite connection helper, DDL schema, demo seed
├── requirements.txt           # Pinned Python dependencies (Flask, Werkzeug)
├── README.md                  # Quickstart, features, docs & test pointers
├── docs/
│   └── PROJECT_GUIDE.md       # 6-phase engineering specification (this document)
├── static/
│   ├── css/style.css          # Design tokens, Light/Dark themes, responsive layout
│   └── js/main.js             # Theme toggle, modals, menus, live search, toasts, notifs
├── templates/
│   ├── base.html              # App shell: sidebar nav, topbar, notification bell, toasts
│   ├── auth.html              # Split-screen Sign In / Register / Demo auth view
│   ├── dashboard.html         # KPIs, companion card, weekly chart, today's lists
│   ├── tasks.html             # Task list, filters, search, add/edit modals, progress bar
│   ├── habits.html            # Habit cards, 7-day dots, legend, add/edit modals
│   ├── achievements.html      # Badge grid + overall progress metrics
│   ├── notifications.html     # Dedicated notifications center
│   └── profile.html           # Profile, reminder settings, password & dark mode
├── standalone/
│   ├── index.html             # Single-page shell for offline/browser execution
│   ├── style.css              # Design-token parity stylesheet
│   └── app.js                 # LocalStorage data layer, router & UI renderer
└── tests/
    ├── test_app.py            # Automated Python unittest suite (temp SQLite DB)
    └── run_checks.ps1         # PowerShell static QA & structure verification script
```

### 3.3 Flask + Standalone Parity Contract
Every core feature in the Flask edition maps directly to a counterpart in `standalone/app.js`:
- **Auth & Demo Seeding**: `seed_demo_user()` in `database.py` ↔ default seed initializer in `standalone/app.js` using `roshini@example.com` / `password123`.
- **Streak Calculation**: `calculate_streak()` in `app.py` checks consecutive dates ending today or yesterday; `standalone/app.js` applies the identical consecutive-day rule.
- **Badge Catalog**: Both editions evaluate the same 5 badges (`First Step`, `Week Warrior`, `15 Day Streak`, `Task Master`, `30 Day Streak`).
- **UI Components**: Both use identical CSS custom properties, modal flows, 7-day dot states (`completed`, `pending`, `missed`), and Light/Dark theme persistence (`stht_theme`).

---

## 4. Coding Style Guidelines & Inline Documentation

### 4.1 Python (PEP 8 & Docstrings)
- Follow **PEP 8**: 4-space indentation, `snake_case` for functions/variables, `UPPER_SNAKE_CASE` for module constants (`COMPANION_QUOTES`, `ACHIEVEMENT_CATALOG`).
- Provide concise module/function docstrings explaining purpose, arguments, and return values (e.g., `calculate_streak`, `evaluate_achievements`, `get_db_connection`).
- Use inline comments to explain non-obvious invariants (e.g., why streak calculation accepts either `today` or `yesterday` as the anchor date so an unlogged-today streak is not prematurely zeroed).
- Always close database connections before returning or redirecting, and bind every query parameter using `?` placeholders.

### 4.2 Jinja2 Templates
- Keep business calculations in Python routes (`app.py`), not inside Jinja2 expressions.
- Inherit from `templates/base.html` for authenticated views and set `{% block title %}`, `{% block page_title %}`, and `{% block page_subtitle %}`.
- Escape user-supplied values via standard `{{ ... }}` auto-escaping; avoid `|safe` on untrusted strings.

### 4.3 CSS3 Custom Properties
- Define all colors, radii, shadows, and layout dimensions as `:root` custom properties and override theme tokens cleanly under `[data-theme="dark"]`.
- Group rules into clearly commented sections (Tokens, App Shell, Cards & KPIs, Forms & Modals, Tasks/Habits, Achievements, Responsive Breakpoints).
- Prefer flexbox and CSS grid over fixed pixel positioning to support desktop, tablet, and mobile viewports cleanly.

### 4.4 ES6+ JavaScript & JSDoc
- Wrap Flask DOM behaviors in an `IIFE` or `DOMContentLoaded` listener without polluting the global namespace.
- Document helper functions in `static/js/main.js` and `standalone/app.js` with **JSDoc** blocks (`@param`, `@returns`, `@description`).
- Use `const` / `let`, `dataset` attributes (`data-*`), and null-safe guards before attaching event listeners so shared scripts never throw on pages where an optional element is absent.

---

## 5. Testing Strategy & Quality Assurance

### 5.1 Testing Pyramid
1. **Unit & Route Integration Tests (`tests/test_app.py`)**:
   - Uses Python's built-in `unittest` module (compatible with both `python -m unittest` and `pytest`) and Flask's `app.test_client()`.
   - Isolates every test run against a temporary SQLite database file (`tempfile.TemporaryDirectory`) by patching `database.DB_NAME` and re-running `database.init_db()`, ensuring `tracker.db` in the workspace is never mutated.
   - Covers:
     - Authentication: redirect when unauthenticated, register, duplicate-email guard, login, remember-me permanent session, one-click demo login, logout.
     - Tasks: create, filter (`All`/`Pending`/`Completed`), edit (`POST /tasks/<id>/edit`), toggle completion + motivational notification creation, delete, and cross-user isolation.
     - Habits: create, edit (`POST /habits/<id>/edit`), daily toggle check-in/undo, `calculate_streak()` edge cases (empty, today, yesterday grace, broken streak), and delete.
     - Achievements & Dashboard: automatic unlocking of `First Step`, `Week Warrior`, `15 Day Streak`, `Task Master`, `30 Day Streak`, idempotency (no duplicate rows), and KPI context rendering.
     - Notifications & Profile: `/notifications` view, `POST /notifications/read` JSON response and `is_read` DB update, `/profile` updates, duplicate email rejection, password change verification, and `/settings` routing.
2. **Static Quality & Integrity Checks (`tests/run_checks.ps1`)**:
   - Verifies presence of all required backend, template, static, standalone, docs, and test files.
   - Audits Jinja2 template links (`url_for(...)`), static asset references (`static/css/style.css`, `static/js/main.js`), and standalone references (`style.css`, `app.js`).
   - Validates Python syntax (`py_compile`), balanced braces/parentheses in CSS and JS files, and balanced HTML/Jinja block tags (`{% block ... %}` / `{% endblock %}`).
3. **Manual UI & Accessibility Checks**:
   - Verify Light and Dark modes across all 6 screens.
   - Test responsive sidebar drawer at `< 960px` width and keyboard Escape closing for modals and dropdowns.
   - Verify `standalone/index.html` offline in a browser, including Reset Demo Data.

### 5.2 Running the QA Suite
```powershell
# Run Python unit & integration tests
python -m unittest discover -s tests -p "test_*.py" -v

# Run PowerShell static QA checks
powershell -ExecutionPolicy Bypass -File tests/run_checks.ps1
```

---

## 6. Final Integration & Code Review Strategy

### 6.1 Branching & Integration Workflow
- Organize changes cleanly by layer: backend persistence/routes, UI templates/styles, standalone parity, and QA/documentation.
- Ensure route signatures and template context keys stay synchronized across `app.py` and `templates/*.html`.
- Keep `standalone/` synchronized whenever new fields, filters, or badges are introduced in the Flask app.

### 6.2 Pre-Merge Code Review Checklist
- [ ] All routes enforcing authentication use `@login_required` and filter SQL queries by `session["user_id"]`.
- [ ] No raw string interpolation in SQL queries; all inputs use `?` parameter binding.
- [ ] No hardcoded secrets in production deployments (`SECRET_KEY` read from environment with safe dev fallback).
- [ ] Every modal, dropdown, and form submission degrades gracefully with clear validation feedback.
- [ ] Light and Dark themes preserve readable contrast and consistent `#6C5CE7` accent hierarchy.
- [ ] `tests/test_app.py` and `tests/run_checks.ps1` pass with zero failures after the final edit.

### 6.3 Security, SQLite Constraints & Deployment Notes
- **SQLite Concurrency & Integrity**: `PRAGMA foreign_keys = ON` is executed on every connection so cascading deletes clean up child `tasks`, `habits`, `habit_completions`, `achievements`, and `notifications`. Unique constraints on `(habit_id, completed_date)` and `(user_id, title)` prevent duplicate check-ins and badges at the database level.
- **Deployment**: For local development, run `python app.py` (`127.0.0.1:5000`). For production hosting, set `SECRET_KEY` via environment variables, disable `debug=True`, and serve the WSGI app behind Gunicorn or Waitress with regular backups of `tracker.db`.
