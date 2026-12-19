/**
 * @fileoverview GrowthTrack — Smart Task & Habit Tracker (Standalone Browser Edition)
 * Runs 100% client-side using LocalStorage for persistence, mirroring every feature
 * of the Flask + SQLite edition and matching the 6-screen visual design.
 */
(function () {
  "use strict";

  const STORE_KEY = "stht_standalone_db_v1";
  const THEME_KEY = "stht_theme";
  const TEMP_SESSION_KEY = "stht_temp_session_user_id";

  /** Motivational quotes grouped by user-selected companion style */
  const COMPANION_QUOTES = {
    "Positive & Friendly": [
      "You've come this far. Keep going. One small step today is enough.",
      "Small steps today, big changes tomorrow. Celebrate every win!",
      "Consistency beats intensity. Becoming better than yesterday starts right now.",
      "Progress isn't always loud—showing up today is already a victory.",
    ],
    "Direct & Focused": [
      "Focus on the next right action. Momentum follows execution.",
      "One completed priority today outweighs ten planned intentions.",
      "Discipline is doing what needs to be done even when motivation fades.",
      "Protect your streak—complete your top habit before noon.",
    ],
    "Gentle & Mindful": [
      "Breathe in calm, act with clarity. Every steady step counts.",
      "Be kind to yourself today; gentle consistency builds lasting change.",
      "Progress is a quiet garden—water your habits one day at a time.",
      "Pause, reset, and take just one mindful step forward.",
    ],
  };

  /** Master achievement catalog matching the Flask backend engine */
  const ACHIEVEMENT_CATALOG = [
    { title: "First Step", description: "Complete your first task or habit", target: 1, type: "any", theme: "mint" },
    { title: "Week Warrior", description: "Maintain 7 day streak", target: 7, type: "streak", theme: "sky" },
    { title: "15 Day Streak", description: "Complete any habit for 15 days", target: 15, type: "streak", theme: "mint" },
    { title: "Task Master", description: "Complete 50 tasks", target: 50, type: "tasks", theme: "gold" },
    { title: "30 Day Streak", description: "Complete any habit for 30 days", target: 30, type: "streak", theme: "pink" },
  ];

  /** Avatar gradient presets selectable in Profile -> Change Photo */
  const AVATAR_GRADIENTS = [
    { id: "lavender", label: "Primary Purple", bg: "linear-gradient(135deg, #6C5CE7, #8E7CF6)" },
    { id: "mint", label: "Mint Breeze", bg: "linear-gradient(135deg, #00B894, #55EFC4)" },
    { id: "gold", label: "Warm Gold", bg: "linear-gradient(135deg, #FFB703, #FB8500)" },
    { id: "pink", label: "Soft Pink", bg: "linear-gradient(135deg, #FD79A8, #E84393)" },
    { id: "sky", label: "Sky Blue", bg: "linear-gradient(135deg, #74B9FF, #0984E3)" },
  ];

  /** Crisp Feather-style inline SVG icon library */
  const ICONS = {
    sun: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="5"></circle><line x1="12" y1="1" x2="12" y2="3"></line><line x1="12" y1="21" x2="12" y2="23"></line><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"></line><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"></line><line x1="1" y1="12" x2="3" y2="12"></line><line x1="21" y1="12" x2="23" y2="12"></line><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"></line><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"></line></svg>`,
    moon: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"></path></svg>`,
    eye: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path><circle cx="12" cy="12" r="3"></circle></svg>`,
    eyeOff: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"></path><line x1="1" y1="1" x2="23" y2="23"></line></svg>`,
    check: `<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"></polyline></svg>`,
    plus: `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="5" x2="12" y2="19"></line><line x1="5" y1="12" x2="19" y2="12"></line></svg>`,
    search: `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>`,
    moreVertical: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="1"></circle><circle cx="12" cy="5" r="1"></circle><circle cx="12" cy="19" r="1"></circle></svg>`,
    edit: `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"></path><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"></path></svg>`,
    trash: `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"></polyline><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path></svg>`,
    flame: `<svg width="17" height="17" viewBox="0 0 24 24" fill="#FFB703" stroke="#EA580C" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M8.5 14.5A2.5 2.5 0 0 0 11 12c0-1.38-.5-2-1-3-1.072-2.143-.224-4.054 2-6 .5 2.5 2 4.9 4 6.5 2 1.6 3 3.5 3 5.5a7 7 0 1 1-14 0c0-1.153.433-2.294 1-3a2.5 2.5 0 0 0 2.5 2.5z"></path></svg>`,
    star: `<svg width="20" height="20" viewBox="0 0 24 24" fill="#FFB703" stroke="#E09F00" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"></polygon></svg>`,
    starMint: `<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#00B894" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"></polygon></svg>`,
    trophy: `<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9H4.5a2.5 2.5 0 0 1 0-5H6"></path><path d="M18 9h1.5a2.5 2.5 0 0 0 0-5H18"></path><path d="M4 22h16"></path><path d="M10 14.66V17c0 .55-.47.98-.97 1.21C7.85 18.75 7 20.24 7 22"></path><path d="M14 14.66V17c0 .55.47.98.97 1.21C16.15 18.75 17 20.24 17 22"></path><path d="M18 2H6v7a6 6 0 0 0 12 0V2Z"></path></svg>`,
    heart: `<svg width="16" height="16" viewBox="0 0 24 24" fill="#6C5CE7" stroke="#6C5CE7" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"></path></svg>`,
    lock: `<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"></rect><path d="M7 11V7a5 5 0 0 1 10 0v4"></path></svg>`,
    awardSeal: `<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="8" r="6"></circle><path d="M15.477 12.89 17 22l-5-3-5 3 1.523-9.11"></path></svg>`,
    bell: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"></path><path d="M13.73 21a2 2 0 0 1-3.46 0"></path></svg>`,
    clock: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"></circle><polyline points="12 6 12 12 16 14"></polyline></svg>`,
  };

  /** Custom SVG potted plant illustration for Dashboard "Your Companion Says" card */
  const POTTED_PLANT_SVG = `
    <svg class="companion-plant" viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
      <circle cx="60" cy="56" r="44" fill="#FFFFFF" opacity="0.55"/>
      <!-- Leaves -->
      <path d="M60 72C56 50 40 38 30 34C32 48 44 62 58 72Z" fill="#00B894"/>
      <path d="M60 72C64 48 80 34 92 30C90 46 76 62 62 72Z" fill="#00D2A8"/>
      <path d="M60 72C56 44 58 24 61 14C65 26 67 46 62 72Z" fill="#00A383"/>
      <path d="M58 74C46 62 32 58 22 60C28 69 42 75 58 76Z" fill="#55EFC4"/>
      <path d="M62 74C74 62 88 58 98 60C92 69 78 75 62 76Z" fill="#00B894"/>
      <!-- Pot -->
      <path d="M40 74H80L74 104C73.5 106.5 71.3 108 68.8 108H51.2C48.7 108 46.5 106.5 46 104L40 74Z" fill="#6C5CE7"/>
      <rect x="36" y="69" width="48" height="8" rx="4" fill="#5849C8"/>
      <!-- Pot highlight -->
      <path d="M48 82L51 101" stroke="#A29BFE" stroke-width="3" stroke-linecap="round" opacity="0.7"/>
    </svg>
  `;

  // UI view state
  let activePage = "dashboard";
  let taskFilter = "All";
  let taskSearch = "";
  let habitFilter = "All";
  let habitSearch = "";
  let badgeFilter = "All";
  let notifFilter = "All";
  let openKebabId = null;

  /**
   * Returns an ISO date string (YYYY-MM-DD) offset by `offsetDays` from today.
   * @param {number} [offsetDays=0] - Number of days relative to today.
   * @returns {string} Formatted ISO date string.
   */
  function isoDate(offsetDays = 0) {
    const d = new Date();
    d.setHours(0, 0, 0, 0);
    d.setDate(d.getDate() + offsetDays);
    const y = d.getFullYear();
    const m = String(d.getMonth() + 1).padStart(2, "0");
    const day = String(d.getDate()).padStart(2, "0");
    return `${y}-${m}-${day}`;
  }

  /**
   * Returns short weekday label (e.g. "Mon") for an offset from today.
   * @param {number} offsetDays - Day offset relative to today.
   * @returns {string} Short localized weekday name.
   */
  function weekdayLabel(offsetDays) {
    const d = new Date();
    d.setDate(d.getDate() + offsetDays);
    return d.toLocaleDateString(undefined, { weekday: "short" });
  }

  /**
   * Formats a YYYY-MM-DD date string into friendly human text ("Today", "Tomorrow", or "12 Aug").
   * @param {string} dateStr - ISO date string.
   * @returns {string} Friendly date label.
   */
  function formatDueDate(dateStr) {
    if (!dateStr) return "No date";
    if (dateStr === isoDate(0)) return "Today";
    if (dateStr === isoDate(1)) return "Tomorrow";
    if (dateStr === isoDate(-1)) return "Yesterday";
    const parsed = new Date(`${dateStr}T00:00:00`);
    if (Number.isNaN(parsed.getTime())) return dateStr;
    return parsed.toLocaleDateString(undefined, { day: "numeric", month: "short" });
  }

  /**
   * Returns time-of-day greeting matching the user's local clock.
   * @returns {string} Greeting prefix ("Good Morning", "Good Afternoon", or "Good Evening").
   */
  function getTimeGreeting() {
    const hour = new Date().getHours();
    if (hour < 12) return "Good Morning";
    if (hour < 17) return "Good Afternoon";
    return "Good Evening";
  }

  /**
   * Escapes special HTML characters to prevent XSS in template literals.
   * @param {*} str - Value to escape.
   * @returns {string} Escaped string safe for HTML interpolation.
   */
  function escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  /**
   * Builds the default demo dataset (Roshini P + sample tasks, habits, achievements, notifications).
   * @returns {Object} Fresh application state object.
   */
  function createSeedState() {
    const demoUserId = 1;
    const habitDefs = [
      { id: 1, name: "Drink Water", description: "8 glasses of water daily", frequency: "Daily", streakDays: 10 },
      { id: 2, name: "Read 20 minutes", description: "Non-fiction or technical reading", frequency: "Daily", streakDays: 5 },
      { id: 3, name: "Meditation", description: "10 minutes mindful breathing", frequency: "Daily", streakDays: 3 },
      { id: 4, name: "Exercise", description: "Daily physical activity", frequency: "Daily", streakDays: 7 },
      { id: 5, name: "No Sugar", description: "Avoid refined sugar", frequency: "Daily", streakDays: 2 },
    ];

    const habits = habitDefs.map((h) => {
      const completions = [];
      for (let d = 0; d < h.streakDays; d++) {
        completions.push(isoDate(-d));
      }
      return {
        id: h.id,
        userId: demoUserId,
        name: h.name,
        description: h.description,
        frequency: h.frequency,
        completions,
      };
    });

    return {
      nextId: 100,
      sessionUserId: null,
      users: [
        {
          id: demoUserId,
          name: "Roshini P",
          email: "roshini@example.com",
          password: "password123",
          reminderTime: "08:00 AM",
          motivationType: "Positive & Friendly",
          avatarStyle: "lavender",
        },
      ],
      tasks: [
        {
          id: 1,
          userId: demoUserId,
          title: "Complete project documentation",
          description: "Finalize Week 2 architecture & implementation",
          priority: "High",
          dueDate: isoDate(0),
          status: "Pending",
        },
        {
          id: 2,
          userId: demoUserId,
          title: "Study DSA for 1 hour",
          description: "Practice trees and dynamic programming",
          priority: "Medium",
          dueDate: isoDate(0),
          status: "Pending",
        },
        {
          id: 3,
          userId: demoUserId,
          title: "Exercise",
          description: "30 minutes cardio and stretching",
          priority: "Low",
          dueDate: isoDate(1),
          status: "Pending",
        },
        {
          id: 4,
          userId: demoUserId,
          title: "Read tech article",
          description: "Flask three-tier architecture patterns",
          priority: "Low",
          dueDate: isoDate(1),
          status: "Completed",
        },
        {
          id: 5,
          userId: demoUserId,
          title: "Prepare presentation",
          description: "Slide deck for internship demo",
          priority: "Medium",
          dueDate: isoDate(4),
          status: "Completed",
        },
      ],
      habits,
      achievements: [
        {
          id: 1,
          userId: demoUserId,
          title: "Week Warrior",
          description: "Maintain 7 day streak",
          earnedDate: isoDate(-3),
        },
        {
          id: 2,
          userId: demoUserId,
          title: "First Step",
          description: "Complete your first task or habit",
          earnedDate: isoDate(-9),
        },
      ],
      notifications: [
        {
          id: 1,
          userId: demoUserId,
          message: "You've come this far. Keep going. One small step today is enough.",
          type: "Motivation",
          createdAt: isoDate(0),
          isRead: false,
        },
        {
          id: 2,
          userId: demoUserId,
          message: "Achievement Unlocked: Week Warrior! 7-day habit streak reached.",
          type: "Achievement",
          createdAt: isoDate(-1),
          isRead: false,
        },
        {
          id: 3,
          userId: demoUserId,
          message: "Reminder: Complete project documentation is due today.",
          type: "Reminder",
          createdAt: isoDate(0),
          isRead: false,
        },
      ],
    };
  }

  /**
   * Loads persisted state from LocalStorage, or seeds fresh demo data if absent/corrupted.
   * @returns {Object} Loaded database state.
   */
  function loadState() {
    try {
      const raw = localStorage.getItem(STORE_KEY);
      if (raw) {
        const parsed = JSON.parse(raw);
        if (parsed && Array.isArray(parsed.users)) return parsed;
      }
    } catch (_) {
      // Fallback to fresh demo state if LocalStorage JSON is malformed
    }
    const fresh = createSeedState();
    saveState(fresh);
    return fresh;
  }

  /**
   * Persists the entire application state to LocalStorage.
   * @param {Object} state - Current application state.
   */
  function saveState(state) {
    localStorage.setItem(STORE_KEY, JSON.stringify(state));
  }

  let db = loadState();

  /**
   * Displays a temporary toast alert in the bottom-right corner.
   * @param {string} message - Message to show.
   * @param {"info"|"success"|"error"} [category="info"] - Visual accent type.
   */
  function showToast(message, category = "info") {
    const container = document.getElementById("toastContainer");
    if (!container) return;
    const toast = document.createElement("div");
    toast.className = `toast ${category}`;
    toast.innerHTML = `<span>${escapeHtml(message)}</span><button type="button" class="toast-close" aria-label="Close">&times;</button>`;
    toast.querySelector(".toast-close").addEventListener("click", () => toast.remove());
    container.appendChild(toast);
    setTimeout(() => {
      toast.style.opacity = "0";
      toast.style.transition = "opacity 0.3s ease";
      setTimeout(() => toast.remove(), 300);
    }, 3800);
  }

  /**
   * Applies light or dark theme across document root, icons, and profile toggle switch.
   * @param {"light"|"dark"} theme - Theme name.
   */
  function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem(THEME_KEY, theme);
    document.querySelectorAll("[data-theme-icon]").forEach((el) => {
      el.innerHTML = theme === "dark" ? ICONS.sun : ICONS.moon;
    });
    const sw = document.getElementById("profileThemeToggle");
    if (sw) sw.checked = theme === "dark";
  }

  /**
   * Retrieves the currently authenticated user from sessionStorage (non-remembered)
   * or LocalStorage (`db.sessionUserId`).
   * @returns {Object|null} Active user object or null if signed out.
   */
  function getCurrentUser() {
    const tempId = sessionStorage.getItem(TEMP_SESSION_KEY);
    const activeId = tempId ? Number(tempId) : db.sessionUserId;
    return db.users.find((u) => u.id === activeId) || null;
  }

  /**
   * Returns CSS background gradient for a user's selected avatar style.
   * @param {Object} user - User record.
   * @returns {string} CSS gradient value.
   */
  function getAvatarGradient(user) {
    const found = AVATAR_GRADIENTS.find((g) => g.id === user.avatarStyle);
    return found ? found.bg : AVATAR_GRADIENTS[0].bg;
  }

  /**
   * Calculates consecutive habit check-in days ending today or yesterday.
   * @param {string[]} completions - Array of ISO date strings (YYYY-MM-DD).
   * @returns {number} Active streak length in days.
   */
  function calculateStreak(completions) {
    if (!completions || !completions.length) return 0;
    const set = new Set(completions);
    const today = isoDate(0);
    const yesterday = isoDate(-1);
    let offset = set.has(today) ? 0 : set.has(yesterday) ? -1 : null;
    if (offset === null) return 0;
    let streak = 0;
    while (set.has(isoDate(offset))) {
      streak += 1;
      offset -= 1;
    }
    return streak;
  }

  /**
   * Evaluates achievement milestones for a user and unlocks any newly satisfied badges.
   * @param {number} userId - User ID.
   * @returns {{maxStreak: number, completedTasks: number}} Summary stats.
   */
  function evaluateAchievements(userId) {
    const userTasks = db.tasks.filter((t) => t.userId === userId);
    const completedTasks = userTasks.filter((t) => t.status === "Completed").length;
    const userHabits = db.habits.filter((h) => h.userId === userId);

    let maxStreak = 0;
    let totalHabitCompletions = 0;
    userHabits.forEach((h) => {
      totalHabitCompletions += h.completions.length;
      const st = calculateStreak(h.completions);
      if (st > maxStreak) maxStreak = st;
    });

    const unlocks = [];
    if (completedTasks + totalHabitCompletions >= 1) unlocks.push(["First Step", "Complete your first task or habit"]);
    if (maxStreak >= 7) unlocks.push(["Week Warrior", "Maintain 7 day streak"]);
    if (maxStreak >= 15) unlocks.push(["15 Day Streak", "Complete any habit for 15 days"]);
    if (completedTasks >= 50) unlocks.push(["Task Master", "Complete 50 tasks"]);
    if (maxStreak >= 30) unlocks.push(["30 Day Streak", "Complete any habit for 30 days"]);

    unlocks.forEach(([title, description]) => {
      const exists = db.achievements.some((a) => a.userId === userId && a.title === title);
      if (!exists) {
        db.achievements.push({
          id: db.nextId++,
          userId,
          title,
          description,
          earnedDate: isoDate(0),
        });
        db.notifications.unshift({
          id: db.nextId++,
          userId,
          message: `Achievement Unlocked: ${title} — ${description}!`,
          type: "Achievement",
          createdAt: isoDate(0),
          isRead: false,
        });
        showToast(`Achievement Unlocked: ${title}!`, "success");
      }
    });

    saveState(db);
    return { maxStreak, completedTasks };
  }

  /**
   * Computes 7-day habit completion percentages for the weekly chart.
   * @param {number} userId - User ID.
   * @returns {Array<{label: string, date: string, count: number, total: number, pct: number}>}
   */
  function getWeeklyChartData(userId) {
    const userHabits = db.habits.filter((h) => h.userId === userId);
    const total = userHabits.length;
    const cols = [];
    for (let offset = -6; offset <= 0; offset++) {
      const dStr = isoDate(offset);
      const count = userHabits.filter((h) => h.completions.includes(dStr)).length;
      const pct = total > 0 ? Math.round((count / total) * 100) : 0;
      cols.push({ label: weekdayLabel(offset), date: dStr, count, total, pct });
    }
    return cols;
  }

  /**
   * Opens the reusable modal dialog with a title and HTML body.
   * @param {string} title - Modal heading text.
   * @param {string} bodyHtml - Inner HTML for the modal body.
   */
  function openModal(title, bodyHtml) {
    const backdrop = document.getElementById("modalBackdrop");
    document.getElementById("modalTitle").textContent = title;
    document.getElementById("modalBody").innerHTML = bodyHtml;
    backdrop.classList.remove("hidden");
    const firstInput = backdrop.querySelector("input, select, textarea");
    if (firstInput) setTimeout(() => firstInput.focus(), 30);
  }

  /** Closes the modal dialog and clears its body. */
  function closeModal() {
    const backdrop = document.getElementById("modalBackdrop");
    backdrop.classList.add("hidden");
    document.getElementById("modalBody").innerHTML = "";
  }

  /**
   * Opens the New Task or Edit Task modal dialog.
   * @param {Object|null} [task=null] - Existing task to edit, or null to create a new task.
   */
  function openTaskModal(task = null) {
    const isEdit = Boolean(task);
    openModal(
      isEdit ? "Edit Task" : "New Task",
      `
      <form id="modalTaskForm" data-edit-id="${isEdit ? task.id : ""}">
        <div class="form-group">
          <label class="form-label" for="mTaskTitle">Task Title</label>
          <input id="mTaskTitle" type="text" class="form-control" placeholder="e.g., Complete project documentation" value="${escapeHtml(task?.title || "")}" required>
        </div>
        <div class="form-group">
          <label class="form-label" for="mTaskDesc">Notes / Description</label>
          <textarea id="mTaskDesc" rows="2" class="form-control" placeholder="Optional details">${escapeHtml(task?.description || "")}</textarea>
        </div>
        <div class="form-grid" style="grid-template-columns: 1fr 1fr;">
          <div class="form-group">
            <label class="form-label" for="mTaskPriority">Priority</label>
            <select id="mTaskPriority" class="form-control">
              ${["High", "Medium", "Low"]
                .map((p) => `<option value="${p}" ${(task?.priority || "Medium") === p ? "selected" : ""}>${p}</option>`)
                .join("")}
            </select>
          </div>
          <div class="form-group">
            <label class="form-label" for="mTaskDue">Due Date</label>
            <input id="mTaskDue" type="date" class="form-control" value="${escapeHtml(task?.dueDate || isoDate(0))}">
          </div>
        </div>
        <div class="modal-actions">
          <button type="button" class="btn btn-secondary" data-close-modal>Cancel</button>
          <button type="submit" class="btn btn-primary">${isEdit ? "Save Changes" : "Create Task"}</button>
        </div>
      </form>
      `
    );
  }

  /**
   * Opens the New Habit or Edit Habit modal dialog.
   * @param {Object|null} [habit=null] - Existing habit to edit, or null to create a new habit.
   */
  function openHabitModal(habit = null) {
    const isEdit = Boolean(habit);
    openModal(
      isEdit ? "Edit Habit" : "New Habit",
      `
      <form id="modalHabitForm" data-edit-id="${isEdit ? habit.id : ""}">
        <div class="form-group">
          <label class="form-label" for="mHabitName">Habit Name</label>
          <input id="mHabitName" type="text" class="form-control" placeholder="e.g., Drink Water" value="${escapeHtml(habit?.name || "")}" required>
        </div>
        <div class="form-group">
          <label class="form-label" for="mHabitDesc">Description</label>
          <input id="mHabitDesc" type="text" class="form-control" placeholder="e.g., 8 glasses daily" value="${escapeHtml(habit?.description || "")}">
        </div>
        <div class="form-group">
          <label class="form-label" for="mHabitFreq">Frequency</label>
          <select id="mHabitFreq" class="form-control">
            ${["Daily", "Weekly"]
              .map((f) => `<option value="${f}" ${(habit?.frequency || "Daily") === f ? "selected" : ""}>${f}</option>`)
              .join("")}
          </select>
        </div>
        <div class="modal-actions">
          <button type="button" class="btn btn-secondary" data-close-modal>Cancel</button>
          <button type="submit" class="btn btn-primary">${isEdit ? "Save Changes" : "Create Habit"}</button>
        </div>
      </form>
      `
    );
  }

  /**
   * Opens an avatar color picker modal from the Profile screen.
   * @param {Object} user - Current user object.
   */
  function openAvatarModal(user) {
    const initial = escapeHtml(user.name[0].toUpperCase());
    openModal(
      "Choose Avatar Style",
      `
      <p style="font-size:0.86rem; color:var(--text-muted); margin-bottom:14px;">Select a signature gradient for your profile badge.</p>
      <div class="avatar-picker-grid">
        ${AVATAR_GRADIENTS.map(
          (g) => `
          <button type="button" class="avatar-swatch ${(user.avatarStyle || "lavender") === g.id ? "selected" : ""}"
            data-pick-avatar="${g.id}" style="background:${g.bg};" title="${g.label}">
            ${initial}
          </button>`
        ).join("")}
      </div>
      <div class="modal-actions" style="margin-top:18px;">
        <button type="button" class="btn btn-secondary" data-close-modal>Close</button>
      </div>
      `
    );
  }

  /**
   * Updates notification badges in topbar & sidebar and populates the bell dropdown.
   * @param {number} userId - Active user ID.
   */
  function renderNotificationsBadgeAndDropdown(userId) {
    const allUserNotifs = db.notifications.filter((n) => n.userId === userId);
    const unread = allUserNotifs.filter((n) => !n.isRead).length;
    const recent = allUserNotifs.slice(0, 6);

    const badge = document.getElementById("notifBadge");
    const sidebarBadge = document.getElementById("sidebarNotifBadge");
    const countPill = document.getElementById("notifTotalCount");
    const list = document.getElementById("notifList");

    if (badge) {
      badge.textContent = unread;
      badge.classList.toggle("hidden", unread === 0);
    }
    if (sidebarBadge) {
      sidebarBadge.textContent = unread;
      sidebarBadge.classList.toggle("hidden", unread === 0);
    }
    if (countPill) countPill.textContent = allUserNotifs.length;
    if (list) {
      list.innerHTML = recent.length
        ? recent
            .map(
              (n) => `
            <div class="notif-item ${n.isRead ? "" : "unread"}">
              <div class="notif-type">${escapeHtml(n.type)}</div>
              <div>${escapeHtml(n.message)}</div>
            </div>`
            )
            .join("")
        : `<div class="empty-state" style="padding:16px;">No notifications yet.</div>`;
    }
  }

  /**
   * Renders the 7-day habit consistency bar chart markup.
   * @param {Array} chartCols - Daily bar data from `getWeeklyChartData`.
   * @returns {string} HTML markup for the chart.
   */
  function renderChartBars(chartCols) {
    return `
      <div class="chart-bars">
        ${chartCols
          .map(
            (day) => `
          <div class="chart-col" title="${day.date}: ${day.count}/${day.total} (${day.pct}%)">
            <div class="chart-pct">${day.pct}%</div>
            <div class="chart-track">
              <div class="chart-fill" style="height: ${day.pct}%;"></div>
            </div>
            <div class="chart-day">${day.label}</div>
          </div>`
          )
          .join("")}
      </div>`;
  }

  /**
   * Renders Screen 2: Dashboard (Home Screen) matching the mockup layout.
   * @param {Object} user - Current user.
   */
  function renderDashboard(user) {
    const { maxStreak, completedTasks } = evaluateAchievements(user.id);
    const userTasks = db.tasks
      .filter((t) => t.userId === user.id)
      .sort((a, b) => (a.status === b.status ? a.dueDate.localeCompare(b.dueDate) : a.status === "Pending" ? -1 : 1));
    const totalTasks = userTasks.length;
    const weeklyProgress = totalTasks > 0 ? Math.round((completedTasks / totalTasks) * 100) : 0;

    const todayStr = isoDate(0);
    const userHabits = db.habits.filter((h) => h.userId === user.id);
    const earnedCount = db.achievements.filter((a) => a.userId === user.id).length;

    const quotePool = COMPANION_QUOTES[user.motivationType] || COMPANION_QUOTES["Positive & Friendly"];
    const quote = quotePool[new Date().getDate() % quotePool.length];
    const chartCols = getWeeklyChartData(user.id);

    const firstName = escapeHtml(user.name.split(" ")[0]);
    document.getElementById("pageTitle").textContent = "Home";
    document.getElementById("pageSubtitle").textContent = "Become Better Than Yesterday";

    document.getElementById("pageContent").innerHTML = `
      <section class="dash-greeting-row">
        <div>
          <h1 class="dash-greeting-title">${getTimeGreeting()}, ${firstName}!</h1>
          <p class="dash-greeting-sub">You're doing better than yesterday.</p>
        </div>
        <button type="button" class="btn btn-primary btn-sm" id="dashNewTaskBtn">
          ${ICONS.plus}
          <span>New Task</span>
        </button>
      </section>

      <!-- 3 KPI Cards -->
      <section class="stats-grid">
        <div class="card stat-card">
          <div class="stat-top-row">
            <span class="stat-label">Weekly Progress</span>
            <span class="badge badge-low">${completedTasks}/${totalTasks} tasks</span>
          </div>
          <div class="stat-value">${weeklyProgress}%</div>
          <div class="linear-progress" aria-label="Weekly progress">
            <div class="linear-progress-fill mint" style="width:${weeklyProgress}%;"></div>
          </div>
        </div>

        <div class="card stat-card">
          <div class="stat-top-row">
            <span class="stat-label">Habit Streak</span>
            <div class="stat-icon-circle flame">${ICONS.flame}</div>
          </div>
          <div class="stat-value">${maxStreak} Days</div>
          <div class="stat-sub">Keep showing up every day</div>
        </div>

        <div class="card stat-card">
          <div class="stat-top-row">
            <span class="stat-label">Achievements</span>
            <div class="stat-icon-circle star">${ICONS.star}</div>
          </div>
          <div class="stat-value">${earnedCount}</div>
          <div class="stat-sub">${earnedCount} of ${ACHIEVEMENT_CATALOG.length} milestones unlocked</div>
        </div>
      </section>

      <!-- Lavender "Your Companion Says" Banner with Potted Plant SVG -->
      <section class="companion-card">
        <div class="companion-copy">
          <div class="companion-heading">
            <span>Your Companion Says</span>
            ${ICONS.heart}
          </div>
          <p class="companion-quote">"${escapeHtml(quote)}"</p>
          <div class="companion-actions">
            <button type="button" class="btn btn-secondary btn-sm" data-nav="tasks">Plan Today</button>
            <button type="button" class="link-btn" data-nav="habits">Check in habits</button>
          </div>
        </div>
        ${POTTED_PLANT_SVG}
      </section>

      <!-- 7-Day Consistency Chart -->
      <section class="card">
        <div class="card-header">
          <div>
            <h2 class="card-title">7-Day Habit Consistency</h2>
            <div style="font-size:0.8rem; color:var(--text-muted);">Daily completion percentage across your active habits</div>
          </div>
          <button type="button" class="btn btn-secondary btn-sm" data-nav="habits">Open Habits</button>
        </div>
        ${renderChartBars(chartCols)}
      </section>

      <!-- Side-by-Side Today's Tasks & Today's Habits -->
      <section class="two-col-grid">
        <div class="card">
          <div class="card-header">
            <h2 class="card-title">Today's Tasks</h2>
            <button type="button" class="link-btn" data-nav="tasks">View all</button>
          </div>
          <div class="item-list">
            ${
              userTasks.length
                ? userTasks
                    .slice(0, 4)
                    .map(
                      (t) => `
                  <div class="item-row soft ${t.status === "Completed" ? "completed" : ""}">
                    <div class="item-main">
                      <button type="button" class="check-btn ${t.status === "Completed" ? "checked" : ""}" data-toggle-task="${t.id}" aria-label="Toggle task">
                        ${t.status === "Completed" ? ICONS.check : ""}
                      </button>
                      <div style="min-width:0;">
                        <div class="item-title">${escapeHtml(t.title)}</div>
                      </div>
                    </div>
                    <span class="badge badge-${t.priority.toLowerCase()}">${escapeHtml(t.priority)}</span>
                  </div>`
                    )
                    .join("")
                : `<div class="empty-state">No tasks yet. Add your first task!</div>`
            }
          </div>
          <div style="margin-top:12px;">
            <button type="button" class="link-btn" id="dashAddTaskInline">+ Add Task</button>
          </div>
        </div>

        <div class="card">
          <div class="card-header">
            <h2 class="card-title">Today's Habits</h2>
            <button type="button" class="link-btn" data-nav="habits">View all</button>
          </div>
          <div class="item-list">
            ${
              userHabits.length
                ? userHabits
                    .slice(0, 4)
                    .map((h) => {
                      const doneToday = h.completions.includes(todayStr);
                      const streak = calculateStreak(h.completions);
                      return `
                      <div class="item-row soft ${doneToday ? "completed" : ""}">
                        <div class="item-main">
                          <button type="button" class="check-btn ${doneToday ? "checked" : ""}" data-toggle-habit="${h.id}" aria-label="Toggle habit">
                            ${doneToday ? ICONS.check : ""}
                          </button>
                          <div style="min-width:0;">
                            <div class="item-title">${escapeHtml(h.name)}</div>
                          </div>
                        </div>
                        <span class="streak-pill">${ICONS.flame} <span>${streak} days</span></span>
                      </div>`;
                    })
                    .join("")
                : `<div class="empty-state">No habits tracked yet. Start building one today!</div>`
            }
          </div>
        </div>
      </section>
    `;
  }

  /**
   * Renders Screen 3: Tasks Screen with "+ New Task" modal, underline tabs,
   * live search, "⋮" Edit & Delete menu, and bottom completion progress bar.
   * @param {Object} user - Current user.
   */
  function renderTasks(user) {
    const allTasks = db.tasks
      .filter((t) => t.userId === user.id)
      .sort((a, b) => (a.status === b.status ? a.dueDate.localeCompare(b.dueDate) : a.status === "Pending" ? -1 : 1));
    const totalCount = allTasks.length;
    const completedCount = allTasks.filter((t) => t.status === "Completed").length;
    const progressPct = totalCount > 0 ? Math.round((completedCount / totalCount) * 100) : 0;

    const filtered = allTasks.filter((t) => {
      if (taskFilter === "Pending" && t.status !== "Pending") return false;
      if (taskFilter === "Completed" && t.status !== "Completed") return false;
      if (taskSearch) {
        const hay = `${t.title} ${t.description} ${t.priority}`.toLowerCase();
        if (!hay.includes(taskSearch.toLowerCase())) return false;
      }
      return true;
    });

    document.getElementById("pageTitle").textContent = "Tasks";
    document.getElementById("pageSubtitle").textContent = "Plan clearly, act decisively, and track every win";

    document.getElementById("pageContent").innerHTML = `
      <section class="card" style="display:flex; flex-direction:column; gap:18px;">
        <div class="section-header-row">
          <h1 class="section-title">Tasks</h1>
          <button type="button" class="btn btn-primary" id="openNewTaskModalBtn">
            ${ICONS.plus}
            <span>New Task</span>
          </button>
        </div>

        <div class="toolbar">
          <div class="underline-tabs" role="tablist">
            ${["All", "Pending", "Completed"]
              .map(
                (f) =>
                  `<button type="button" class="underline-tab ${taskFilter === f ? "active" : ""}" data-task-filter="${f}">${f}</button>`
              )
              .join("")}
          </div>
          <div class="search-box">
            <span class="search-icon">${ICONS.search}</span>
            <input id="taskSearchInput" type="search" class="form-control" placeholder="Search tasks..." value="${escapeHtml(taskSearch)}">
          </div>
        </div>

        <div class="item-list">
          ${
            filtered.length
              ? filtered
                  .map((t) => {
                    const menuId = `task-${t.id}`;
                    return `
                  <div class="item-row ${t.status === "Completed" ? "completed" : ""}">
                    <div class="item-main">
                      <button type="button" class="check-btn ${t.status === "Completed" ? "checked" : ""}" data-toggle-task="${t.id}" aria-label="Toggle task completion">
                        ${t.status === "Completed" ? ICONS.check : ""}
                      </button>
                      <div style="min-width:0;">
                        <div class="item-title">${escapeHtml(t.title)}</div>
                        ${t.description ? `<div class="item-desc">${escapeHtml(t.description)}</div>` : ""}
                      </div>
                    </div>

                    <div class="item-right-meta">
                      <span class="badge badge-${t.priority.toLowerCase()}">${escapeHtml(t.priority)}</span>
                      <span class="due-text">Due: ${escapeHtml(formatDueDate(t.dueDate))}</span>
                      <div class="kebab-wrap">
                        <button type="button" class="kebab-btn" data-kebab-toggle="${menuId}" aria-label="Task actions">
                          ${ICONS.moreVertical}
                        </button>
                        ${
                          openKebabId === menuId
                            ? `
                          <div class="kebab-menu">
                            <button type="button" class="kebab-item" data-edit-task="${t.id}">
                              ${ICONS.edit}
                              <span>Edit</span>
                            </button>
                            <button type="button" class="kebab-item danger" data-delete-task="${t.id}">
                              ${ICONS.trash}
                              <span>Delete</span>
                            </button>
                          </div>`
                            : ""
                        }
                      </div>
                    </div>
                  </div>`;
                  })
                  .join("")
              : `<div class="empty-state">No tasks match this filter or search.</div>`
          }
        </div>

        <div class="task-footer-progress">
          <div class="task-footer-meta">
            <span>${completedCount} of ${totalCount} tasks completed</span>
            <span>${progressPct}%</span>
          </div>
          <div class="linear-progress">
            <div class="linear-progress-fill" style="width:${progressPct}%;"></div>
          </div>
        </div>
      </section>
    `;
  }

  /**
   * Renders Screen 4: Habits Screen with "+ New Habit" modal, All Habits / Completed tabs,
   * live search, 7-day circular dots with legend, and Edit/Delete menu.
   * @param {Object} user - Current user.
   */
  function renderHabits(user) {
    const todayStr = isoDate(0);
    const userHabits = db.habits.filter((h) => h.userId === user.id);

    const filtered = userHabits.filter((h) => {
      const doneToday = h.completions.includes(todayStr);
      if (habitFilter === "Completed" && !doneToday) return false;
      if (habitSearch) {
        const hay = `${h.name} ${h.description} ${h.frequency}`.toLowerCase();
        if (!hay.includes(habitSearch.toLowerCase())) return false;
      }
      return true;
    });

    document.getElementById("pageTitle").textContent = "Habits";
    document.getElementById("pageSubtitle").textContent = "Small daily actions compound into extraordinary streaks";

    document.getElementById("pageContent").innerHTML = `
      <section class="card" style="display:flex; flex-direction:column; gap:18px;">
        <div class="section-header-row">
          <h1 class="section-title">Habits</h1>
          <button type="button" class="btn btn-primary" id="openNewHabitModalBtn">
            ${ICONS.plus}
            <span>New Habit</span>
          </button>
        </div>

        <div class="toolbar">
          <div class="underline-tabs" role="tablist">
            <button type="button" class="underline-tab ${habitFilter === "All" ? "active" : ""}" data-habit-filter="All">All Habits</button>
            <button type="button" class="underline-tab ${habitFilter === "Completed" ? "active" : ""}" data-habit-filter="Completed">Completed</button>
          </div>
          <div class="search-box">
            <span class="search-icon">${ICONS.search}</span>
            <input id="habitSearchInput" type="search" class="form-control" placeholder="Search habits..." value="${escapeHtml(habitSearch)}">
          </div>
        </div>

        <div class="habit-rows-list">
          ${
            filtered.length
              ? filtered
                  .map((h) => {
                    const doneToday = h.completions.includes(todayStr);
                    const streak = calculateStreak(h.completions);
                    const menuId = `habit-${h.id}`;
                    const dots = [];
                    for (let offset = -6; offset <= 0; offset++) {
                      const dStr = isoDate(offset);
                      const state = h.completions.includes(dStr) ? "completed" : dStr === todayStr ? "pending" : "missed";
                      const dotInner = state === "completed" ? ICONS.check : "";
                      const stateLabel = state === "completed" ? "Completed" : state === "pending" ? "Not Completed" : "Missed";
                      dots.push(`<span class="habit-dot ${state}" title="${dStr} — ${stateLabel}">${dotInner}</span>`);
                    }
                    return `
                    <article class="habit-row-card">
                      <div class="habit-info">
                        <button type="button" class="check-btn ${doneToday ? "checked" : ""}" data-toggle-habit="${h.id}" aria-label="Check in habit today">
                          ${doneToday ? ICONS.check : ""}
                        </button>
                        <div style="min-width:0;">
                          <div class="habit-name">${escapeHtml(h.name)}</div>
                          <div class="habit-freq">${escapeHtml(h.frequency)}${h.description ? ` · ${escapeHtml(h.description)}` : ""}</div>
                        </div>
                      </div>

                      <div class="habit-dots" aria-label="Last 7 days progress">
                        ${dots.join("")}
                      </div>

                      <div class="habit-right">
                        <span class="streak-pill">${ICONS.flame} <span>${streak} days</span></span>
                        <div class="kebab-wrap">
                          <button type="button" class="kebab-btn" data-kebab-toggle="${menuId}" aria-label="Habit actions">
                            ${ICONS.moreVertical}
                          </button>
                          ${
                            openKebabId === menuId
                              ? `
                            <div class="kebab-menu">
                              <button type="button" class="kebab-item" data-edit-habit="${h.id}">
                                ${ICONS.edit}
                                <span>Edit</span>
                              </button>
                              <button type="button" class="kebab-item danger" data-delete-habit="${h.id}">
                                ${ICONS.trash}
                                <span>Delete</span>
                              </button>
                            </div>`
                              : ""
                          }
                        </div>
                      </div>
                    </article>`;
                  })
                  .join("")
              : `<div class="empty-state">No habits match this filter or search.</div>`
          }
        </div>

        <div class="habit-legend">
          <span class="legend-item">
            <span class="legend-dot" style="background:var(--mint); color:#fff;">${ICONS.check}</span>
            <span>Completed</span>
          </span>
          <span class="legend-item">
            <span class="legend-dot" style="border:1.5px solid var(--text-subtle);"></span>
            <span>Not Completed</span>
          </span>
          <span class="legend-item">
            <span class="legend-dot" style="background:#E2E5EE;"></span>
            <span>Missed</span>
          </span>
        </div>
      </section>
    `;
  }

  /**
   * Renders Screen 5: Achievements & Overall Progress Screen.
   * @param {Object} user - Current user.
   */
  function renderAchievements(user) {
    const { maxStreak, completedTasks } = evaluateAchievements(user.id);
    const totalTasks = db.tasks.filter((t) => t.userId === user.id).length;
    const taskRate = totalTasks > 0 ? Math.round((completedTasks / totalTasks) * 100) : 0;

    const userHabits = db.habits.filter((h) => h.userId === user.id);
    const last7 = new Set();
    for (let i = 0; i < 7; i++) last7.add(isoDate(-i));
    const possible = userHabits.length * 7;
    let actual = 0;
    userHabits.forEach((h) => {
      h.completions.forEach((d) => {
        if (last7.has(d)) actual += 1;
      });
    });
    const habitConsistency = possible > 0 ? Math.round((actual / possible) * 100) : 0;

    const earnedList = db.achievements.filter((a) => a.userId === user.id);
    const earnedMap = Object.fromEntries(earnedList.map((a) => [a.title, a.earnedDate]));
    const achievementPct = Math.round((earnedList.length / ACHIEVEMENT_CATALOG.length) * 100);

    const badges = ACHIEVEMENT_CATALOG.filter((item) => {
      const earned = Boolean(earnedMap[item.title]);
      if (badgeFilter === "Earned" && !earned) return false;
      if (badgeFilter === "Locked" && earned) return false;
      return true;
    }).map((item) => {
      const earned = Boolean(earnedMap[item.title]);
      const val =
        item.type === "streak"
          ? Math.min(maxStreak, item.target)
          : item.type === "tasks"
          ? Math.min(completedTasks, item.target)
          : earned
          ? 1
          : 0;
      const pct = Math.round((val / item.target) * 100);
      return { ...item, earned, earnedDate: earnedMap[item.title], progressText: `${val} / ${item.target}`, pct };
    });

    const chartCols = getWeeklyChartData(user.id);

    document.getElementById("pageTitle").textContent = "Achievements";
    document.getElementById("pageSubtitle").textContent = "Celebrate every milestone on your growth journey";

    document.getElementById("pageContent").innerHTML = `
      <section class="card" style="display:flex; flex-direction:column; gap:20px;">
        <div class="section-header-row">
          <h1 class="section-title">Achievements</h1>
          <span class="badge badge-primary">${earnedList.length} / ${ACHIEVEMENT_CATALOG.length} Unlocked</span>
        </div>

        <div class="underline-tabs" role="tablist">
          ${["All", "Earned", "Locked"]
            .map(
              (f) =>
                `<button type="button" class="underline-tab ${badgeFilter === f ? "active" : ""}" data-badge-filter="${f}">${f}</button>`
            )
            .join("")}
        </div>

        <div class="badges-grid">
          ${
            badges.length
              ? badges
                  .map((b) => {
                    const cardTheme = b.earned ? `theme-${b.theme}` : "locked";
                    const emblemCls = b.earned ? b.theme : "locked";
                    const iconSvg = !b.earned
                      ? ICONS.lock
                      : b.theme === "gold"
                      ? ICONS.star
                      : b.theme === "mint"
                      ? ICONS.awardSeal
                      : ICONS.trophy;
                    return `
                    <article class="badge-card ${cardTheme}">
                      <div class="badge-emblem ${emblemCls}">${iconSvg}</div>
                      <div>
                        <h3 style="font-size:0.98rem; font-weight:600;">${escapeHtml(b.title)}</h3>
                        <p style="font-size:0.78rem; color:var(--text-muted); margin-top:3px;">${escapeHtml(b.description)}</p>
                      </div>
                      ${
                        b.earned
                          ? `<div class="badge-earned-date">Earned on<br><strong>${escapeHtml(formatDueDate(b.earnedDate))}</strong></div>`
                          : `<div style="width:100%; display:flex; flex-direction:column; gap:6px;">
                              <div style="font-size:0.78rem; font-weight:700; color:var(--text-main);">${b.progressText}</div>
                              <div class="linear-progress" style="height:6px;">
                                <div class="linear-progress-fill" style="width:${b.pct}%;"></div>
                              </div>
                            </div>`
                      }
                    </article>`;
                  })
                  .join("")
              : `<div class="empty-state" style="grid-column:1 / -1;">No badges match this filter.</div>`
          }
        </div>

        <div>
          <h2 class="card-title" style="margin-bottom:12px;">Overall Progress</h2>
          <div class="overall-progress-grid">
            <div class="overall-card">
              <div class="stat-label">Tasks Completed</div>
              <div class="overall-value-row">
                <div class="stat-value" style="font-size:1.35rem;">${completedTasks} <span style="font-size:0.85rem; color:var(--text-subtle); font-weight:500;">/ ${totalTasks}</span></div>
                <span style="font-size:0.82rem; font-weight:700; color:var(--primary);">${taskRate}%</span>
              </div>
              <div class="linear-progress">
                <div class="linear-progress-fill" style="width:${taskRate}%;"></div>
              </div>
            </div>

            <div class="overall-card">
              <div class="stat-label">Habits Consistency</div>
              <div class="overall-value-row">
                <div class="stat-value" style="font-size:1.35rem;">${habitConsistency}%</div>
                <span>${ICONS.starMint}</span>
              </div>
              <div class="linear-progress">
                <div class="linear-progress-fill mint" style="width:${habitConsistency}%;"></div>
              </div>
            </div>

            <div class="overall-card">
              <div class="stat-label">Total Achievements</div>
              <div class="overall-value-row">
                <div class="stat-value" style="font-size:1.35rem;">${earnedList.length}</div>
                <span style="color:var(--gold);">${ICONS.trophy}</span>
              </div>
              <div class="linear-progress">
                <div class="linear-progress-fill gold" style="width:${achievementPct}%;"></div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section class="card">
        <div class="card-header"><h2 class="card-title">Weekly Consistency Snapshot</h2></div>
        ${renderChartBars(chartCols)}
      </section>
    `;
  }

  /**
   * Renders the dedicated Notifications page matching the sidebar Notifications item.
   * @param {Object} user - Current user.
   */
  function renderNotificationsPage(user) {
    const allUserNotifs = db.notifications.filter((n) => n.userId === user.id);
    const unreadCount = allUserNotifs.filter((n) => !n.isRead).length;
    const filtered = allUserNotifs.filter((n) => (notifFilter === "Unread" ? !n.isRead : true));

    document.getElementById("pageTitle").textContent = "Notifications";
    document.getElementById("pageSubtitle").textContent = "Reminders, companion encouragement, and unlocked milestones";

    document.getElementById("pageContent").innerHTML = `
      <section class="card" style="display:flex; flex-direction:column; gap:18px;">
        <div class="section-header-row">
          <div style="display:flex; align-items:center; gap:10px;">
            <h1 class="section-title">Notifications</h1>
            <span class="badge badge-primary">${unreadCount} unread</span>
          </div>
          <button type="button" class="btn btn-secondary btn-sm" id="markAllReadPageBtn">Mark all as read</button>
        </div>

        <div class="underline-tabs" role="tablist">
          ${["All", "Unread"]
            .map(
              (f) =>
                `<button type="button" class="underline-tab ${notifFilter === f ? "active" : ""}" data-notif-filter="${f}">${f}</button>`
            )
            .join("")}
        </div>

        <div class="item-list">
          ${
            filtered.length
              ? filtered
                  .map((n) => {
                    const iconColor =
                      n.type === "Achievement"
                        ? "background:var(--gold-soft); color:var(--gold);"
                        : n.type === "Reminder"
                        ? "background:var(--sky-soft); color:#2563EB;"
                        : "background:var(--primary-soft); color:var(--primary);";
                    const iconSvg =
                      n.type === "Achievement" ? ICONS.trophy : n.type === "Reminder" ? ICONS.clock : ICONS.bell;
                    return `
                    <article class="notif-page-item ${n.isRead ? "" : "unread"}">
                      <div style="display:flex; align-items:flex-start; gap:12px; min-width:0;">
                        <div class="notif-icon-box" style="${iconColor}">${iconSvg}</div>
                        <div>
                          <div class="notif-type">${escapeHtml(n.type)}${n.createdAt ? ` · ${escapeHtml(formatDueDate(n.createdAt))}` : ""}</div>
                          <div style="font-size:0.9rem; font-weight:500;">${escapeHtml(n.message)}</div>
                        </div>
                      </div>
                      <div style="display:flex; align-items:center; gap:8px; flex-shrink:0;">
                        ${
                          !n.isRead
                            ? `<button type="button" class="btn btn-secondary btn-sm" data-mark-notif="${n.id}">Mark read</button>`
                            : ""
                        }
                        <button type="button" class="btn btn-danger-ghost btn-sm" data-delete-notif="${n.id}" title="Dismiss">
                          ${ICONS.trash}
                        </button>
                      </div>
                    </article>`;
                  })
                  .join("")
              : `<div class="empty-state">You're all caught up! No notifications in this view.</div>`
          }
        </div>
      </section>
    `;
  }

  /**
   * Renders Screen 6: Profile & Settings Screen with avatar customizer,
   * form controls, Save Changes / Cancel, Dark Mode toggle, and Reset Demo Data.
   * @param {Object} user - Current user.
   */
  function renderProfile(user) {
    const isDark = (localStorage.getItem(THEME_KEY) || "light") === "dark";
    const avatarBg = getAvatarGradient(user);

    document.getElementById("pageTitle").textContent = "Profile & Settings";
    document.getElementById("pageSubtitle").textContent = "Customize your companion experience and account preferences";

    document.getElementById("pageContent").innerHTML = `
      <section class="profile-layout">
        <div class="card">
          <div class="card-header"><h1 class="section-title" style="font-size:1.25rem;">Profile</h1></div>

          <div class="profile-main-grid">
            <div class="profile-avatar-col">
              <div class="profile-avatar-large" style="background:${avatarBg}; color:#fff;">
                ${escapeHtml(user.name[0].toUpperCase())}
              </div>
              <button type="button" class="btn btn-secondary btn-sm" id="changePhotoBtn">Change Photo</button>
            </div>

            <form id="profileForm" style="display:flex; flex-direction:column; gap:14px;">
              <div class="form-group">
                <label class="form-label" for="profName">Name</label>
                <input id="profName" type="text" class="form-control" value="${escapeHtml(user.name)}" required>
              </div>

              <div class="form-group">
                <label class="form-label" for="profEmail">Email</label>
                <input id="profEmail" type="email" class="form-control" value="${escapeHtml(user.email)}" required>
              </div>

              <div class="form-group">
                <label class="form-label" for="profReminder">Daily Reminder Time</label>
                <select id="profReminder" class="form-control">
                  ${["07:00 AM", "08:00 AM", "09:00 AM", "12:00 PM", "06:00 PM", "09:00 PM"]
                    .map((t) => `<option value="${t}" ${user.reminderTime === t ? "selected" : ""}>${t}</option>`)
                    .join("")}
                </select>
              </div>

              <div class="form-group">
                <label class="form-label" for="profMotivation">Motivation Type</label>
                <select id="profMotivation" class="form-control">
                  ${["Positive & Friendly", "Direct & Focused", "Gentle & Mindful"]
                    .map((m) => `<option value="${m}" ${user.motivationType === m ? "selected" : ""}>${m}</option>`)
                    .join("")}
                </select>
              </div>

              <div class="form-group">
                <label class="form-label" for="profPassword">Password</label>
                <div style="display:flex; align-items:center; gap:10px;">
                  <input id="profPasswordMasked" type="password" class="form-control" value="••••••••" readonly aria-label="Current password masked">
                  <button type="button" class="link-btn" id="toggleChangePwBtn" style="white-space:nowrap;">Change Password</button>
                </div>
                <input id="profPassword" type="password" class="form-control hidden" placeholder="Enter new password (leave blank to keep)" style="margin-top:6px;">
              </div>

              <div class="profile-actions-row">
                <button type="submit" class="btn btn-primary">Save Changes</button>
                <button type="button" class="btn btn-secondary" id="profileCancelBtn">Cancel</button>
              </div>
            </form>
          </div>
        </div>

        <div class="card" style="display:flex; flex-direction:column; gap:16px;">
          <div class="card-header" style="margin-bottom:0;"><h2 class="card-title">Preferences &amp; Data</h2></div>

          <div class="item-row soft">
            <div>
              <div class="item-title">Dark Mode</div>
              <div class="item-desc">Switch between Light and Dark appearance</div>
            </div>
            <label class="switch-control">
              <input id="profileThemeToggle" type="checkbox" ${isDark ? "checked" : ""}>
              <span style="font-size:0.84rem; font-weight:600;">${isDark ? "On" : "Off"}</span>
            </label>
          </div>

          <div style="padding:15px; border-radius:12px; background:var(--bg-lavender); font-size:0.86rem;">
            <strong>Companion Tip:</strong> Your tone is <em>${escapeHtml(user.motivationType)}</em> with daily reminders at <em>${escapeHtml(user.reminderTime)}</em>.
          </div>

          <button id="resetDemoBtn" type="button" class="btn btn-secondary">Reset Demo Data</button>
        </div>
      </section>
    `;
  }

  /**
   * Master render controller: toggles Auth vs App Shell, updates topbar/sidebar state,
   * and renders the currently active page view.
   */
  function renderApp() {
    const user = getCurrentUser();
    const authView = document.getElementById("authView");
    const appShell = document.getElementById("appShell");

    if (!user) {
      authView.classList.remove("hidden");
      appShell.classList.add("hidden");
      return;
    }

    authView.classList.add("hidden");
    appShell.classList.remove("hidden");

    const topAvatar = document.getElementById("topUserAvatar");
    topAvatar.textContent = user.name[0].toUpperCase();
    topAvatar.style.background = getAvatarGradient(user);
    document.getElementById("topUserName").textContent = user.name;

    document.querySelectorAll(".sidebar-nav [data-nav]").forEach((btn) => {
      btn.classList.toggle("active", btn.getAttribute("data-nav") === activePage);
    });

    renderNotificationsBadgeAndDropdown(user.id);

    if (activePage === "dashboard") renderDashboard(user);
    else if (activePage === "tasks") renderTasks(user);
    else if (activePage === "habits") renderHabits(user);
    else if (activePage === "achievements") renderAchievements(user);
    else if (activePage === "notifications") renderNotificationsPage(user);
    else if (activePage === "profile") renderProfile(user);
  }

  /**
   * Switches between Sign In and Create Account auth panels.
   * @param {"login"|"register"} target - Target auth tab name.
   */
  function switchAuthTab(target) {
    document.querySelectorAll("[data-auth-tab].auth-tab").forEach((t) => {
      t.classList.toggle("active", t.getAttribute("data-auth-tab") === target);
    });
    document.querySelectorAll("[data-auth-panel]").forEach((p) => {
      p.classList.toggle("hidden", p.getAttribute("data-auth-panel") !== target);
    });
    const switchPrompt = document.getElementById("authSwitchPrompt");
    if (switchPrompt) {
      switchPrompt.innerHTML =
        target === "login"
          ? `Don't have an account? <button type="button" class="link-btn" data-auth-tab="register">Sign up</button>`
          : `Already have an account? <button type="button" class="link-btn" data-auth-tab="login">Sign in</button>`;
    }
  }

  // =========================================================================
  // Event Delegation & Bootstrapping
  // =========================================================================
  document.addEventListener("DOMContentLoaded", () => {
    applyTheme(localStorage.getItem(THEME_KEY) || "light");

    // Theme toggles (auth page + topbar)
    document.querySelectorAll("[data-toggle-theme]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const current = document.documentElement.getAttribute("data-theme") || "light";
        applyTheme(current === "dark" ? "light" : "dark");
        if (activePage === "profile" && getCurrentUser()) renderApp();
      });
    });

    // Auth tab switching (both top segmented tabs and bottom link prompt)
    document.addEventListener("click", (e) => {
      const tabBtn = e.target.closest("[data-auth-tab]");
      if (tabBtn) {
        switchAuthTab(tabBtn.getAttribute("data-auth-tab"));
      }
    });

    // Password show/hide eye toggle
    document.addEventListener("click", (e) => {
      const eyeBtn = e.target.closest("[data-toggle-password]");
      if (!eyeBtn) return;
      const input = document.getElementById(eyeBtn.getAttribute("data-toggle-password"));
      if (!input) return;
      const reveal = input.type === "password";
      input.type = reveal ? "text" : "password";
      eyeBtn.innerHTML = reveal ? ICONS.eyeOff : ICONS.eye;
    });

    // Forgot Password helper
    document.getElementById("forgotPasswordBtn").addEventListener("click", () => {
      showToast("Demo account: roshini@example.com / password123", "info");
    });

    // Sign In submission (respects Remember Me)
    document.getElementById("loginForm").addEventListener("submit", (e) => {
      e.preventDefault();
      const email = document.getElementById("loginEmail").value.trim().toLowerCase();
      const pw = document.getElementById("loginPassword").value;
      const remember = document.getElementById("rememberMe").checked;
      const user = db.users.find((u) => u.email === email && u.password === pw);
      if (!user) {
        showToast("Invalid email or password.", "error");
        return;
      }
      if (remember) {
        sessionStorage.removeItem(TEMP_SESSION_KEY);
        db.sessionUserId = user.id;
      } else {
        db.sessionUserId = null;
        sessionStorage.setItem(TEMP_SESSION_KEY, String(user.id));
      }
      saveState(db);
      activePage = "dashboard";
      renderApp();
    });

    // Create Account submission
    document.getElementById("registerForm").addEventListener("submit", (e) => {
      e.preventDefault();
      const name = document.getElementById("regName").value.trim();
      const email = document.getElementById("regEmail").value.trim().toLowerCase();
      const password = document.getElementById("regPassword").value;
      if (!name || !email || !password) {
        showToast("Please fill in all fields.", "error");
        return;
      }
      if (db.users.some((u) => u.email === email)) {
        showToast("An account with that email already exists.", "error");
        return;
      }
      const newUser = {
        id: db.nextId++,
        name,
        email,
        password,
        reminderTime: "08:00 AM",
        motivationType: "Positive & Friendly",
        avatarStyle: "lavender",
      };
      db.users.push(newUser);
      db.notifications.unshift({
        id: db.nextId++,
        userId: newUser.id,
        message: `Welcome ${name}! Ready to become better than yesterday?`,
        type: "Motivation",
        createdAt: isoDate(0),
        isRead: false,
      });
      db.sessionUserId = newUser.id;
      saveState(db);
      activePage = "dashboard";
      renderApp();
      showToast(`Welcome ${name}!`, "success");
    });

    // One-Click Demo Login
    document.getElementById("demoLoginBtn").addEventListener("click", () => {
      const demo = db.users.find((u) => u.email === "roshini@example.com") || db.users[0];
      if (demo) {
        sessionStorage.removeItem(TEMP_SESSION_KEY);
        db.sessionUserId = demo.id;
        saveState(db);
        activePage = "dashboard";
        renderApp();
        showToast(`Signed in as ${demo.name}`, "success");
      }
    });

    // Sign Out
    document.getElementById("logoutBtn").addEventListener("click", () => {
      sessionStorage.removeItem(TEMP_SESSION_KEY);
      db.sessionUserId = null;
      saveState(db);
      renderApp();
    });

    // Mobile sidebar drawer
    const sidebar = document.getElementById("sidebar");
    const overlay = document.getElementById("sidebarOverlay");
    document.getElementById("menuToggleBtn").addEventListener("click", () => {
      sidebar.classList.toggle("open");
      overlay.classList.toggle("open");
    });
    overlay.addEventListener("click", () => {
      sidebar.classList.remove("open");
      overlay.classList.remove("open");
    });

    // Topbar notification bell dropdown
    const bellBtn = document.getElementById("notifBellBtn");
    const dropdown = document.getElementById("notifDropdown");
    bellBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      dropdown.classList.toggle("open");
    });

    document.getElementById("notifMarkAllBtn").addEventListener("click", (e) => {
      e.stopPropagation();
      const user = getCurrentUser();
      if (!user) return;
      db.notifications.forEach((n) => {
        if (n.userId === user.id) n.isRead = true;
      });
      saveState(db);
      renderApp();
    });

    // Modal close triggers (close button, backdrop click, Cancel button, Escape key)
    document.getElementById("modalCloseBtn").addEventListener("click", closeModal);
    document.getElementById("modalBackdrop").addEventListener("click", (e) => {
      if (e.target.id === "modalBackdrop") closeModal();
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        closeModal();
        if (openKebabId) {
          openKebabId = null;
          renderApp();
        }
      }
    });

    // Global click delegation for authenticated actions
    document.addEventListener("click", (e) => {
      if (!dropdown.contains(e.target) && !bellBtn.contains(e.target)) {
        dropdown.classList.remove("open");
      }

      if (e.target.closest("[data-close-modal]")) {
        closeModal();
        return;
      }

      const user = getCurrentUser();
      if (!user) return;

      // Close open kebab menu when clicking outside any kebab container
      if (openKebabId && !e.target.closest(".kebab-wrap")) {
        openKebabId = null;
        renderApp();
      }

      const kebabBtn = e.target.closest("[data-kebab-toggle]");
      if (kebabBtn) {
        const targetId = kebabBtn.getAttribute("data-kebab-toggle");
        openKebabId = openKebabId === targetId ? null : targetId;
        renderApp();
        return;
      }

      const navBtn = e.target.closest("[data-nav]");
      if (navBtn) {
        activePage = navBtn.getAttribute("data-nav");
        openKebabId = null;
        dropdown.classList.remove("open");
        sidebar.classList.remove("open");
        overlay.classList.remove("open");
        renderApp();
        return;
      }

      // Open New Task / New Habit modals
      if (
        e.target.closest("#openNewTaskModalBtn") ||
        e.target.closest("#dashNewTaskBtn") ||
        e.target.closest("#dashAddTaskInline")
      ) {
        openTaskModal(null);
        return;
      }
      if (e.target.closest("#openNewHabitModalBtn")) {
        openHabitModal(null);
        return;
      }

      // Edit Task / Edit Habit modals
      const editTaskBtn = e.target.closest("[data-edit-task]");
      if (editTaskBtn) {
        const tid = Number(editTaskBtn.getAttribute("data-edit-task"));
        const task = db.tasks.find((t) => t.id === tid && t.userId === user.id);
        openKebabId = null;
        if (task) openTaskModal(task);
        return;
      }

      const editHabitBtn = e.target.closest("[data-edit-habit]");
      if (editHabitBtn) {
        const hid = Number(editHabitBtn.getAttribute("data-edit-habit"));
        const habit = db.habits.find((h) => h.id === hid && h.userId === user.id);
        openKebabId = null;
        if (habit) openHabitModal(habit);
        return;
      }

      // Toggle Task completion
      const toggleTaskBtn = e.target.closest("[data-toggle-task]");
      if (toggleTaskBtn) {
        const tid = Number(toggleTaskBtn.getAttribute("data-toggle-task"));
        const task = db.tasks.find((t) => t.id === tid && t.userId === user.id);
        if (task) {
          task.status = task.status === "Pending" ? "Completed" : "Pending";
          if (task.status === "Completed") {
            db.notifications.unshift({
              id: db.nextId++,
              userId: user.id,
              message: `Great job completing '${task.title}'! Keep up the momentum.`,
              type: "Motivation",
              createdAt: isoDate(0),
              isRead: false,
            });
            showToast(`Completed '${task.title}'!`, "success");
          }
          evaluateAchievements(user.id);
          saveState(db);
          renderApp();
        }
        return;
      }

      // Delete Task
      const delTaskBtn = e.target.closest("[data-delete-task]");
      if (delTaskBtn) {
        const tid = Number(delTaskBtn.getAttribute("data-delete-task"));
        db.tasks = db.tasks.filter((t) => !(t.id === tid && t.userId === user.id));
        openKebabId = null;
        saveState(db);
        showToast("Task deleted.", "info");
        renderApp();
        return;
      }

      // Toggle Habit today check-in
      const toggleHabitBtn = e.target.closest("[data-toggle-habit]");
      if (toggleHabitBtn) {
        const hid = Number(toggleHabitBtn.getAttribute("data-toggle-habit"));
        const habit = db.habits.find((h) => h.id === hid && h.userId === user.id);
        if (habit) {
          const todayStr = isoDate(0);
          const idx = habit.completions.indexOf(todayStr);
          if (idx >= 0) {
            habit.completions.splice(idx, 1);
          } else {
            habit.completions.push(todayStr);
            db.notifications.unshift({
              id: db.nextId++,
              userId: user.id,
              message: `Habit logged: '${habit.name}'! You're building unstoppable consistency.`,
              type: "Motivation",
              createdAt: isoDate(0),
              isRead: false,
            });
            showToast(`Logged '${habit.name}' for today!`, "success");
          }
          evaluateAchievements(user.id);
          saveState(db);
          renderApp();
        }
        return;
      }

      // Delete Habit
      const delHabitBtn = e.target.closest("[data-delete-habit]");
      if (delHabitBtn) {
        const hid = Number(delHabitBtn.getAttribute("data-delete-habit"));
        db.habits = db.habits.filter((h) => !(h.id === hid && h.userId === user.id));
        openKebabId = null;
        saveState(db);
        showToast("Habit removed.", "info");
        renderApp();
        return;
      }

      // Filter tabs
      const tFilterBtn = e.target.closest("[data-task-filter]");
      if (tFilterBtn) {
        taskFilter = tFilterBtn.getAttribute("data-task-filter");
        renderApp();
        return;
      }
      const hFilterBtn = e.target.closest("[data-habit-filter]");
      if (hFilterBtn) {
        habitFilter = hFilterBtn.getAttribute("data-habit-filter");
        renderApp();
        return;
      }
      const bFilterBtn = e.target.closest("[data-badge-filter]");
      if (bFilterBtn) {
        badgeFilter = bFilterBtn.getAttribute("data-badge-filter");
        renderApp();
        return;
      }
      const nFilterBtn = e.target.closest("[data-notif-filter]");
      if (nFilterBtn) {
        notifFilter = nFilterBtn.getAttribute("data-notif-filter");
        renderApp();
        return;
      }

      // Notification actions
      if (e.target.closest("#markAllReadPageBtn")) {
        db.notifications.forEach((n) => {
          if (n.userId === user.id) n.isRead = true;
        });
        saveState(db);
        showToast("All notifications marked as read.", "info");
        renderApp();
        return;
      }
      const markNotifBtn = e.target.closest("[data-mark-notif]");
      if (markNotifBtn) {
        const nid = Number(markNotifBtn.getAttribute("data-mark-notif"));
        const notif = db.notifications.find((n) => n.id === nid && n.userId === user.id);
        if (notif) notif.isRead = true;
        saveState(db);
        renderApp();
        return;
      }
      const delNotifBtn = e.target.closest("[data-delete-notif]");
      if (delNotifBtn) {
        const nid = Number(delNotifBtn.getAttribute("data-delete-notif"));
        db.notifications = db.notifications.filter((n) => !(n.id === nid && n.userId === user.id));
        saveState(db);
        renderApp();
        return;
      }

      // Profile interactions
      if (e.target.closest("#changePhotoBtn")) {
        openAvatarModal(user);
        return;
      }
      const avatarSwatch = e.target.closest("[data-pick-avatar]");
      if (avatarSwatch) {
        user.avatarStyle = avatarSwatch.getAttribute("data-pick-avatar");
        saveState(db);
        closeModal();
        showToast("Avatar style updated!", "success");
        renderApp();
        return;
      }
      if (e.target.closest("#toggleChangePwBtn")) {
        const pwInput = document.getElementById("profPassword");
        if (pwInput) {
          pwInput.classList.toggle("hidden");
          if (!pwInput.classList.contains("hidden")) pwInput.focus();
        }
        return;
      }
      if (e.target.closest("#profileCancelBtn")) {
        renderApp();
        showToast("Unsaved changes discarded.", "info");
        return;
      }
      if (e.target.closest("#resetDemoBtn")) {
        db = createSeedState();
        sessionStorage.removeItem(TEMP_SESSION_KEY);
        db.sessionUserId = 1;
        saveState(db);
        activePage = "dashboard";
        renderApp();
        showToast("Demo data restored!", "info");
      }
    });

    // Dynamic form submissions (Task modal, Habit modal, Profile form)
    document.addEventListener("submit", (e) => {
      const user = getCurrentUser();
      if (!user) return;

      if (e.target.id === "modalTaskForm") {
        e.preventDefault();
        const editId = e.target.getAttribute("data-edit-id");
        const title = document.getElementById("mTaskTitle").value.trim();
        const description = document.getElementById("mTaskDesc").value.trim();
        const priority = document.getElementById("mTaskPriority").value;
        const dueDate = document.getElementById("mTaskDue").value || isoDate(0);
        if (!title) return;

        if (editId) {
          const task = db.tasks.find((t) => t.id === Number(editId) && t.userId === user.id);
          if (task) {
            task.title = title;
            task.description = description;
            task.priority = priority;
            task.dueDate = dueDate;
            showToast("Task updated!", "success");
          }
        } else {
          db.tasks.unshift({
            id: db.nextId++,
            userId: user.id,
            title,
            description,
            priority,
            dueDate,
            status: "Pending",
          });
          showToast("Task added! One step closer to your goals.", "success");
        }
        saveState(db);
        closeModal();
        renderApp();
      } else if (e.target.id === "modalHabitForm") {
        e.preventDefault();
        const editId = e.target.getAttribute("data-edit-id");
        const name = document.getElementById("mHabitName").value.trim();
        const description = document.getElementById("mHabitDesc").value.trim();
        const frequency = document.getElementById("mHabitFreq").value;
        if (!name) return;

        if (editId) {
          const habit = db.habits.find((h) => h.id === Number(editId) && h.userId === user.id);
          if (habit) {
            habit.name = name;
            habit.description = description;
            habit.frequency = frequency;
            showToast("Habit updated!", "success");
          }
        } else {
          db.habits.push({
            id: db.nextId++,
            userId: user.id,
            name,
            description,
            frequency,
            completions: [],
          });
          showToast("New habit created! Consistency leads to success.", "success");
        }
        saveState(db);
        closeModal();
        renderApp();
      } else if (e.target.id === "profileForm") {
        e.preventDefault();
        const name = document.getElementById("profName").value.trim();
        const email = document.getElementById("profEmail").value.trim().toLowerCase();
        const reminderTime = document.getElementById("profReminder").value;
        const motivationType = document.getElementById("profMotivation").value;
        const newPassword = document.getElementById("profPassword")?.value.trim() || "";

        if (!name || !email) {
          showToast("Name and email cannot be empty.", "error");
          return;
        }
        if (db.users.some((u) => u.email === email && u.id !== user.id)) {
          showToast("That email is already in use by another account.", "error");
          return;
        }
        user.name = name;
        user.email = email;
        user.reminderTime = reminderTime;
        user.motivationType = motivationType;
        if (newPassword) user.password = newPassword;
        saveState(db);
        showToast("Profile & settings saved successfully!", "success");
        renderApp();
      }
    });

    // Live search inputs (preserves cursor position across re-render)
    document.addEventListener("input", (e) => {
      if (e.target.id === "taskSearchInput") {
        taskSearch = e.target.value;
        const pos = e.target.selectionStart;
        renderApp();
        const input = document.getElementById("taskSearchInput");
        if (input) {
          input.focus();
          input.setSelectionRange(pos, pos);
        }
      } else if (e.target.id === "habitSearchInput") {
        habitSearch = e.target.value;
        const pos = e.target.selectionStart;
        renderApp();
        const input = document.getElementById("habitSearchInput");
        if (input) {
          input.focus();
          input.setSelectionRange(pos, pos);
        }
      }
    });

    // Profile Dark Mode toggle switch
    document.addEventListener("change", (e) => {
      if (e.target.id === "profileThemeToggle") {
        applyTheme(e.target.checked ? "dark" : "light");
        if (activePage === "profile") renderApp();
      }
    });

    renderApp();
  });
})();
