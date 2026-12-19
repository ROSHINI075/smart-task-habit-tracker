/**
 * Smart Task & Habit Tracker - Frontend UI Interactions
 * Handles Light/Dark theme persistence, sidebar drawer, notifications,
 * modal forms (Add/Edit Task & Habit), "⋮" action menus, password toggles,
 * live search filtering, and SVG progress ring animations.
 */
(function () {
  const THEME_KEY = "stht_theme";

  /* Feather-style SVG markup for Moon & Sun theme icons */
  const ICON_MOON =
    '<svg class="feather-icon" viewBox="0 0 24 24"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"></path></svg>';
  const ICON_SUN =
    '<svg class="feather-icon" viewBox="0 0 24 24"><circle cx="12" cy="12" r="5"></circle><line x1="12" y1="1" x2="12" y2="3"></line><line x1="12" y1="21" x2="12" y2="23"></line><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"></line><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"></line><line x1="1" y1="12" x2="3" y2="12"></line><line x1="21" y1="12" x2="23" y2="12"></line><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"></line><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"></line></svg>';

  /**
   * Apply light or dark theme to <html>, persist in localStorage,
   * and sync topbar icons + profile switch.
   */
  function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem(THEME_KEY, theme);

    document.querySelectorAll("[data-theme-icon]").forEach((el) => {
      el.innerHTML = theme === "dark" ? ICON_SUN : ICON_MOON;
    });

    const themeSwitch = document.getElementById("profileThemeToggle");
    if (themeSwitch) {
      themeSwitch.checked = theme === "dark";
    }
  }

  /** Initialize Light/Dark mode buttons and profile toggle switch. */
  function initTheme() {
    const saved = localStorage.getItem(THEME_KEY) || "light";
    applyTheme(saved);

    document.querySelectorAll("[data-toggle-theme]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const current = document.documentElement.getAttribute("data-theme") || "light";
        applyTheme(current === "dark" ? "light" : "dark");
      });
    });

    const themeSwitch = document.getElementById("profileThemeToggle");
    if (themeSwitch) {
      themeSwitch.addEventListener("change", (e) => {
        applyTheme(e.target.checked ? "dark" : "light");
      });
    }
  }

  /** Initialize responsive mobile sidebar drawer. */
  function initSidebarDrawer() {
    const sidebar = document.getElementById("sidebar");
    const overlay = document.getElementById("sidebarOverlay");
    const openBtn = document.getElementById("menuToggleBtn");
    if (!sidebar || !overlay || !openBtn) return;

    const closeDrawer = () => {
      sidebar.classList.remove("open");
      overlay.classList.remove("open");
    };

    openBtn.addEventListener("click", () => {
      sidebar.classList.toggle("open");
      overlay.classList.toggle("open");
    });

    overlay.addEventListener("click", closeDrawer);
  }

  /** Initialize topbar notification bell dropdown and mark-as-read API call. */
  function initNotifications() {
    const bellBtn = document.getElementById("notifBellBtn");
    const dropdown = document.getElementById("notifDropdown");
    const badge = document.getElementById("notifBadge");
    if (!bellBtn || !dropdown) return;

    bellBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      const willOpen = !dropdown.classList.contains("open");
      dropdown.classList.toggle("open");

      if (willOpen && badge) {
        fetch("/notifications/read", { method: "POST" })
          .then((res) => {
            if (res.ok) {
              badge.remove();
              dropdown.querySelectorAll(".notif-item.unread").forEach((item) => {
                item.classList.remove("unread");
              });
            }
          })
          .catch(() => {});
      }
    });

    document.addEventListener("click", (e) => {
      if (!dropdown.contains(e.target) && !bellBtn.contains(e.target)) {
        dropdown.classList.remove("open");
      }
    });

    /* Dedicated Notifications page "Mark All Read" button */
    const markAllBtn = document.getElementById("markAllReadBtn");
    if (markAllBtn) {
      markAllBtn.addEventListener("click", () => {
        fetch("/notifications/read", { method: "POST" })
          .then((res) => {
            if (res.ok) {
              window.location.reload();
            }
          })
          .catch(() => {});
      });
    }
  }

  /** Initialize live client-side search filtering on Tasks, Habits, and Notifications. */
  function initLiveSearch() {
    document.querySelectorAll("[data-search-target]").forEach((input) => {
      const containerSelector = input.getAttribute("data-search-target");
      const container = document.querySelector(containerSelector);
      if (!container) return;

      input.addEventListener("input", () => {
        const q = input.value.trim().toLowerCase();
        const items = container.querySelectorAll("[data-search-text]");
        let visibleCount = 0;

        items.forEach((item) => {
          const haystack = (item.getAttribute("data-search-text") || "").toLowerCase();
          const match = !q || haystack.includes(q);
          item.classList.toggle("hidden", !match);
          if (match) visibleCount += 1;
        });

        const emptyEl = container.querySelector(".search-empty-state");
        if (emptyEl) {
          emptyEl.classList.toggle("hidden", visibleCount > 0 || items.length === 0);
        }
      });
    });
  }

  /** Animate circular SVG progress rings based on data-pct attribute. */
  function initProgressRings() {
    document.querySelectorAll(".progress-ring[data-pct]").forEach((ring) => {
      const pct = Math.max(0, Math.min(100, Number(ring.getAttribute("data-pct")) || 0));
      const circle = ring.querySelector(".progress-ring-fill");
      if (!circle) return;
      const radius = Number(circle.getAttribute("r")) || 27;
      const circumference = 2 * Math.PI * radius;
      circle.style.strokeDasharray = `${circumference}`;
      circle.style.strokeDashoffset = `${circumference * (1 - pct / 100)}`;
    });
  }

  /** Auto-dismiss Flask flash toast notifications. */
  function initToasts() {
    document.querySelectorAll(".toast").forEach((toast) => {
      const closeBtn = toast.querySelector(".toast-close");
      if (closeBtn) {
        closeBtn.addEventListener("click", () => toast.remove());
      }
      setTimeout(() => {
        toast.style.opacity = "0";
        toast.style.transition = "opacity 0.3s ease";
        setTimeout(() => toast.remove(), 300);
      }, 4200);
    });
  }

  /** Handle Login / Create Account tab switching and footer link switching on Auth screen. */
  function initAuthTabs() {
    const tabs = document.querySelectorAll("[data-auth-tab]");
    if (!tabs.length) return;

    const switchAuthMode = (target) => {
      tabs.forEach((t) => t.classList.toggle("active", t.getAttribute("data-auth-tab") === target));
      document.querySelectorAll("[data-auth-panel]").forEach((panel) => {
        panel.classList.toggle("hidden", panel.getAttribute("data-auth-panel") !== target);
      });
    };

    tabs.forEach((tab) => {
      tab.addEventListener("click", () => switchAuthMode(tab.getAttribute("data-auth-tab")));
    });

    document.querySelectorAll("[data-switch-auth]").forEach((btn) => {
      btn.addEventListener("click", () => switchAuthMode(btn.getAttribute("data-switch-auth")));
    });
  }

  /** Toggle password visibility with eye / eye-off Feather icons. */
  function initPasswordToggles() {
    document.querySelectorAll("[data-toggle-password]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const inputId = btn.getAttribute("data-toggle-password");
        const input = document.getElementById(inputId);
        if (!input) return;

        const isHidden = input.type === "password";
        input.type = isHidden ? "text" : "password";
        btn.setAttribute("aria-label", isHidden ? "Hide password" : "Show password");

        const eyeOn = btn.querySelector(".icon-eye-on");
        const eyeOff = btn.querySelector(".icon-eye-off");
        if (eyeOn && eyeOff) {
          eyeOn.classList.toggle("hidden", isHidden);
          eyeOff.classList.toggle("hidden", !isHidden);
        }
      });
    });
  }

  /**
   * Initialize generic modal dialogs ([data-open-modal], [data-close-modal])
   * and "⋮" three-dot row action menus + pre-filled Edit modals for Tasks & Habits.
   */
  function initModalsAndMenus() {
    const closeAllModals = () => {
      document.querySelectorAll(".modal-backdrop.open").forEach((m) => m.classList.remove("open"));
    };

    document.querySelectorAll("[data-open-modal]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const modal = document.getElementById(btn.getAttribute("data-open-modal"));
        if (modal) modal.classList.add("open");
      });
    });

    document.querySelectorAll("[data-close-modal]").forEach((btn) => {
      btn.addEventListener("click", closeAllModals);
    });

    document.querySelectorAll(".modal-backdrop").forEach((backdrop) => {
      backdrop.addEventListener("click", (e) => {
        if (e.target === backdrop) closeAllModals();
      });
    });

    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        closeAllModals();
        document.querySelectorAll(".action-menu-dropdown.open").forEach((d) => d.classList.remove("open"));
      }
    });

    /* Row "⋮" action menu toggles */
    document.querySelectorAll("[data-menu-toggle]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        const menu = btn.nextElementSibling;
        const wasOpen = menu && menu.classList.contains("open");
        document.querySelectorAll(".action-menu-dropdown.open").forEach((d) => d.classList.remove("open"));
        if (menu && !wasOpen) {
          menu.classList.add("open");
        }
      });
    });

    document.addEventListener("click", () => {
      document.querySelectorAll(".action-menu-dropdown.open").forEach((d) => d.classList.remove("open"));
    });

    /* Pre-fill and open Edit Task modal */
    const editTaskModal = document.getElementById("editTaskModal");
    const editTaskForm = document.getElementById("editTaskForm");
    if (editTaskModal && editTaskForm) {
      document.querySelectorAll("[data-edit-task]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const id = btn.getAttribute("data-task-id");
          editTaskForm.action = `/tasks/${id}/edit`;
          document.getElementById("editTaskTitle").value = btn.getAttribute("data-task-title") || "";
          document.getElementById("editTaskDesc").value = btn.getAttribute("data-task-desc") || "";
          document.getElementById("editTaskPriority").value = btn.getAttribute("data-task-priority") || "Medium";
          document.getElementById("editTaskDueDate").value = btn.getAttribute("data-task-due") || "";
          editTaskModal.classList.add("open");
        });
      });
    }

    /* Pre-fill and open Edit Habit modal */
    const editHabitModal = document.getElementById("editHabitModal");
    const editHabitForm = document.getElementById("editHabitForm");
    if (editHabitModal && editHabitForm) {
      document.querySelectorAll("[data-edit-habit]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const id = btn.getAttribute("data-habit-id");
          editHabitForm.action = `/habits/${id}/edit`;
          document.getElementById("editHabitName").value = btn.getAttribute("data-habit-name") || "";
          document.getElementById("editHabitDesc").value = btn.getAttribute("data-habit-desc") || "";
          document.getElementById("editHabitFreq").value = btn.getAttribute("data-habit-freq") || "Daily";
          editHabitModal.classList.add("open");
        });
      });
    }

    /* Profile "Change Password" reveal button */
    const revealPwdBtn = document.getElementById("revealPasswordBtn");
    const pwdFieldWrap = document.getElementById("passwordChangeWrap");
    const pwdMaskHint = document.getElementById("passwordMaskHint");
    if (revealPwdBtn && pwdFieldWrap) {
      revealPwdBtn.addEventListener("click", () => {
        pwdFieldWrap.classList.toggle("hidden");
        const isShowing = !pwdFieldWrap.classList.contains("hidden");
        if (pwdMaskHint) {
          pwdMaskHint.classList.toggle("hidden", isShowing);
        }
        const input = document.getElementById("profPassword");
        if (isShowing && input) {
          input.focus();
        }
      });
    }

    /* Inline "Forgot Password?" helper on Auth screen */
    const forgotPwdBtn = document.getElementById("forgotPasswordBtn");
    const forgotPwdHint = document.getElementById("forgotPasswordHint");
    if (forgotPwdBtn && forgotPwdHint) {
      forgotPwdBtn.addEventListener("click", () => {
        forgotPwdHint.classList.toggle("hidden");
      });
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    initTheme();
    initSidebarDrawer();
    initNotifications();
    initLiveSearch();
    initProgressRings();
    initToasts();
    initAuthTabs();
    initPasswordToggles();
    initModalsAndMenus();
  });
})();
