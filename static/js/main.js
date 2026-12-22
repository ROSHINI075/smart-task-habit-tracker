/**
 * Smart Task & Habit Tracker - Frontend UI Interactions
 * Handles Light/Dark theme persistence, CSRF-protected fetch calls,
 * sidebar drawer, notifications, modals, live search, Web Speech AI voice
 * input/output, floating AI companion drawer, and live reminder pop-ups.
 */
(function () {
  const THEME_KEY = "stht_theme";

  const ICON_MOON =
    '<svg class="feather-icon" viewBox="0 0 24 24"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"></path></svg>';
  const ICON_SUN =
    '<svg class="feather-icon" viewBox="0 0 24 24"><circle cx="12" cy="12" r="5"></circle><line x1="12" y1="1" x2="12" y2="3"></line><line x1="12" y1="21" x2="12" y2="23"></line><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"></line><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"></line><line x1="1" y1="12" x2="3" y2="12"></line><line x1="21" y1="12" x2="23" y2="12"></line><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"></line><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"></line></svg>';

  function getCsrfToken() {
    const meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? meta.getAttribute("content") || "" : "";
  }

  function postJson(url, payload) {
    return fetch(url, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRF-Token": getCsrfToken(),
        Accept: "application/json",
      },
      body: JSON.stringify(payload || {}),
    });
  }

  function postForm(url, formMap) {
    const body = new URLSearchParams(formMap || {});
    return fetch(url, {
      method: "POST",
      headers: {
        "Content-Type": "application/x-www-form-urlencoded",
        "X-CSRF-Token": getCsrfToken(),
        Accept: "application/json",
      },
      body: body.toString(),
    });
  }

  function showToast(message, category = "info") {
    let container = document.querySelector(".toast-container");
    if (!container) {
      container = document.createElement("div");
      container.className = "toast-container";
      document.body.appendChild(container);
    }
    const toast = document.createElement("div");
    toast.className = `toast ${category}`;
    const span = document.createElement("span");
    span.textContent = message;
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "toast-close";
    btn.setAttribute("aria-label", "Close");
    btn.innerHTML = "&times;";
    btn.addEventListener("click", () => toast.remove());
    toast.appendChild(span);
    toast.appendChild(btn);
    container.appendChild(toast);
    setTimeout(() => {
      toast.style.opacity = "0";
      toast.style.transition = "opacity 0.3s ease";
      setTimeout(() => toast.remove(), 300);
    }, 4200);
  }

  function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem(THEME_KEY, theme);
    document.querySelectorAll("[data-theme-icon]").forEach((el) => {
      el.innerHTML = theme === "dark" ? ICON_SUN : ICON_MOON;
    });
    const themeSwitch = document.getElementById("profileThemeToggle");
    if (themeSwitch) themeSwitch.checked = theme === "dark";
  }

  function initTheme() {
    applyTheme(localStorage.getItem(THEME_KEY) || "light");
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

  function initNotifications() {
    const bellBtn = document.getElementById("notifBellBtn");
    const dropdown = document.getElementById("notifDropdown");
    const badge = document.getElementById("notifBadge");
    if (bellBtn && dropdown) {
      bellBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        const willOpen = !dropdown.classList.contains("open");
        dropdown.classList.toggle("open");
        if (willOpen && badge) {
          postJson("/notifications/read", {})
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
    }

    const markAllBtn = document.getElementById("markAllReadBtn");
    if (markAllBtn) {
      markAllBtn.addEventListener("click", () => {
        postJson("/notifications/read", {})
          .then((res) => {
            if (res.ok) window.location.reload();
          })
          .catch(() => {});
      });
    }
  }

  function initLiveSearch() {
    document.querySelectorAll("[data-search-target]").forEach((input) => {
      const container = document.querySelector(input.getAttribute("data-search-target"));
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

  function initToasts() {
    document.querySelectorAll(".toast").forEach((toast) => {
      const closeBtn = toast.querySelector(".toast-close");
      if (closeBtn) closeBtn.addEventListener("click", () => toast.remove());
      setTimeout(() => {
        toast.style.opacity = "0";
        toast.style.transition = "opacity 0.3s ease";
        setTimeout(() => toast.remove(), 300);
      }, 4200);
    });
  }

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

  function initSettingsTabs() {
    const tabs = document.querySelectorAll("[data-settings-tab]");
    if (!tabs.length) return;

    tabs.forEach((tab) => {
      tab.addEventListener("click", () => {
        const target = tab.getAttribute("data-settings-tab");
        tabs.forEach((t) => t.classList.toggle("active", t === tab));
        document.querySelectorAll("[data-settings-panel]").forEach((panel) => {
          panel.classList.toggle("hidden", panel.getAttribute("data-settings-panel") !== target);
        });
      });
    });
  }

  function initPasswordHelpers() {
    document.querySelectorAll("[data-toggle-password]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const input = document.getElementById(btn.getAttribute("data-toggle-password"));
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

    document.querySelectorAll("[data-strength-target]").forEach((input) => {
      const target = document.querySelector(input.getAttribute("data-strength-target"));
      if (!target) return;
      input.addEventListener("input", () => {
        const pw = input.value;
        let score = 0;
        if (pw.length >= 8) score++;
        if (/[a-z]/.test(pw) && /[A-Z]/.test(pw)) score++;
        if (/\d/.test(pw)) score++;
        if (/[^A-Za-z0-9]/.test(pw)) score++;
        const label = score <= 1 ? "Weak" : score <= 2 ? "Fair" : "Strong";
        target.textContent = pw ? `Password strength: ${label}` : "Enter a strong mixed password.";
      });
    });
  }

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

    document.querySelectorAll("[data-menu-toggle]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        const menu = btn.nextElementSibling;
        const wasOpen = menu && menu.classList.contains("open");
        document.querySelectorAll(".action-menu-dropdown.open").forEach((d) => d.classList.remove("open"));
        if (menu && !wasOpen) menu.classList.add("open");
      });
    });
    document.addEventListener("click", () => {
      document.querySelectorAll(".action-menu-dropdown.open").forEach((d) => d.classList.remove("open"));
    });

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

    const revealPwdBtn = document.getElementById("revealPasswordBtn");
    const pwdFieldWrap = document.getElementById("passwordChangeWrap");
    const pwdMaskHint = document.getElementById("passwordMaskHint");
    if (revealPwdBtn && pwdFieldWrap) {
      revealPwdBtn.addEventListener("click", () => {
        pwdFieldWrap.classList.toggle("hidden");
        const isShowing = !pwdFieldWrap.classList.contains("hidden");
        if (pwdMaskHint) pwdMaskHint.classList.toggle("hidden", isShowing);
        const input = document.getElementById("profPassword");
        if (isShowing && input) input.focus();
      });
    }

    const forgotPwdBtn = document.getElementById("forgotPasswordBtn");
    const forgotPwdHint = document.getElementById("forgotPasswordHint");
    if (forgotPwdBtn && forgotPwdHint) {
      forgotPwdBtn.addEventListener("click", () => {
        forgotPwdHint.classList.toggle("hidden");
      });
    }
  }

  /* ========================================================================
     Hybrid AI & Voice Companion (Web Speech API + One-Click Task/Habit)
     ======================================================================== */
  function speakText(text) {
    if (!("speechSynthesis" in window) || !text) return;
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(text);
    utter.rate = 1.02;
    window.speechSynthesis.speak(utter);
  }

  function startVoiceRecognition(micBtn, inputEl, statusEl, onTranscript) {
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRec) {
      showToast("Voice input requires Chrome/Edge Web Speech API. Type your query instead.", "info");
      return;
    }
    const rec = new SpeechRec();
    rec.lang = "en-US";
    rec.interimResults = false;
    micBtn.classList.add("listening");
    if (statusEl) statusEl.textContent = "Listening... speak your question or idea.";

    rec.onresult = (event) => {
      const transcript = event.results[0][0].transcript;
      inputEl.value = transcript;
      if (statusEl) statusEl.textContent = `Heard: "${transcript}"`;
      if (onTranscript) onTranscript(transcript);
    };
    rec.onerror = () => {
      if (statusEl) statusEl.textContent = "Could not hear voice input. Try again or type.";
    };
    rec.onend = () => {
      micBtn.classList.remove("listening");
    };
    rec.start();
  }

  function appendAiBubble(feed, role, text, suggestionType, payload, autoSpeak) {
    if (!feed) return;
    const bubble = document.createElement("div");
    bubble.className = `ai-bubble ${role}`;

    const meta = document.createElement("div");
    meta.className = "ai-bubble-meta";
    const author = document.createElement("span");
    author.textContent = role === "user" ? "You" : "GrowthTrack AI";
    meta.appendChild(author);

    if (role === "assistant") {
      const speakBtn = document.createElement("button");
      speakBtn.type = "button";
      speakBtn.className = "btn-ghost btn-sm";
      speakBtn.textContent = "🔊";
      speakBtn.title = "Read aloud";
      speakBtn.addEventListener("click", () => speakText(text));
      meta.appendChild(speakBtn);
    }

    const body = document.createElement("div");
    body.className = "ai-bubble-text";
    body.textContent = text;
    bubble.appendChild(meta);
    bubble.appendChild(body);

    if (role === "assistant" && suggestionType === "task" && payload && payload.title) {
      const row = document.createElement("div");
      row.className = "ai-action-row";
      const addBtn = document.createElement("button");
      addBtn.type = "button";
      addBtn.className = "btn btn-primary btn-sm";
      addBtn.textContent = `+ Add as Task: ${payload.title}`;
      addBtn.addEventListener("click", () => {
        postForm("/tasks", payload).then((res) => {
          if (res.ok) {
            showToast(`Added task '${payload.title}'!`, "success");
            addBtn.disabled = true;
            addBtn.textContent = "✓ Added to Tasks";
          }
        });
      });
      row.appendChild(addBtn);
      bubble.appendChild(row);
    } else if (role === "assistant" && suggestionType === "habit" && payload && payload.name) {
      const row = document.createElement("div");
      row.className = "ai-action-row";
      const addBtn = document.createElement("button");
      addBtn.type = "button";
      addBtn.className = "btn btn-success btn-sm";
      addBtn.textContent = `+ Add as Habit: ${payload.name}`;
      addBtn.addEventListener("click", () => {
        postForm("/habits", payload).then((res) => {
          if (res.ok) {
            showToast(`Added habit '${payload.name}'!`, "success");
            addBtn.disabled = true;
            addBtn.textContent = "✓ Added to Habits";
          }
        });
      });
      row.appendChild(addBtn);
      bubble.appendChild(row);
    }

    feed.appendChild(bubble);
    feed.scrollTop = feed.scrollHeight;
    if (role === "assistant" && autoSpeak) speakText(text);
  }

  function initAiCompanion() {
    let autoSpeak = document.body.getAttribute("data-voice-enabled") === "1";

    const voiceToggleBtn = document.getElementById("aiVoiceReplyToggle");
    if (voiceToggleBtn) {
      voiceToggleBtn.addEventListener("click", () => {
        autoSpeak = !autoSpeak;
        voiceToggleBtn.querySelector("span").textContent = `Auto-Speak: ${autoSpeak ? "On" : "Off"}`;
      });
    }

    // Read-aloud buttons on server-rendered messages
    document.querySelectorAll("[data-speak-text]").forEach((btn) => {
      btn.addEventListener("click", () => speakText(btn.getAttribute("data-speak-text")));
    });

    // One-click Add Task/Habit buttons on server-rendered messages
    document.querySelectorAll("[data-ai-create-task]").forEach((btn) => {
      btn.addEventListener("click", () => {
        postForm("/tasks", {
          title: btn.getAttribute("data-title"),
          description: btn.getAttribute("data-desc"),
          priority: btn.getAttribute("data-priority"),
          due_date: btn.getAttribute("data-due"),
        }).then((res) => {
          if (res.ok) {
            showToast("Task added from AI suggestion!", "success");
            btn.disabled = true;
            btn.textContent = "✓ Added to Tasks";
          }
        });
      });
    });

    document.querySelectorAll("[data-ai-create-habit]").forEach((btn) => {
      btn.addEventListener("click", () => {
        postForm("/habits", {
          name: btn.getAttribute("data-name"),
          description: btn.getAttribute("data-desc"),
          frequency: btn.getAttribute("data-freq"),
        }).then((res) => {
          if (res.ok) {
            showToast("Habit added from AI suggestion!", "success");
            btn.disabled = true;
            btn.textContent = "✓ Added to Habits";
          }
        });
      });
    });

    const wireChatSurface = (formId, inputId, feedId, micId, statusId) => {
      const form = document.getElementById(formId);
      const input = document.getElementById(inputId);
      const feed = document.getElementById(feedId);
      const mic = document.getElementById(micId);
      const statusEl = statusId ? document.getElementById(statusId) : null;
      if (!form || !input || !feed) return;

      const sendPrompt = (text) => {
        const prompt = (text || "").trim();
        if (!prompt) return;
        const empty = feed.querySelector(".empty-state");
        if (empty) empty.remove();
        appendAiBubble(feed, "user", prompt, "none", {}, false);
        input.value = "";

        postJson("/api/ai/chat", { message: prompt })
          .then((res) => res.json())
          .then((data) => {
            if (data.reply) {
              appendAiBubble(
                feed,
                "assistant",
                data.reply,
                data.suggested_type,
                data.suggested_payload,
                autoSpeak
              );
            }
          })
          .catch(() => showToast("Could not reach AI assistant.", "error"));
      };

      form.addEventListener("submit", (e) => {
        e.preventDefault();
        sendPrompt(input.value);
      });

      if (mic) {
        mic.addEventListener("click", () => {
          startVoiceRecognition(mic, input, statusEl, sendPrompt);
        });
      }

      if (formId === "aiStudioForm") {
        document.querySelectorAll("[data-ai-prompt]").forEach((chip) => {
          chip.addEventListener("click", () => sendPrompt(chip.getAttribute("data-ai-prompt")));
        });
      }
    };

    wireChatSurface("aiStudioForm", "aiStudioInput", "aiStudioFeed", "aiStudioMicBtn", "aiVoiceStatus");
    wireChatSurface("aiDrawerForm", "aiDrawerInput", "aiDrawerFeed", "aiDrawerMicBtn", null);

    // Floating Drawer open/close
    const fab = document.getElementById("aiFabBtn");
    const drawer = document.getElementById("aiDrawer");
    const closeBtn = document.getElementById("aiDrawerCloseBtn");
    if (fab && drawer) {
      fab.addEventListener("click", () => drawer.classList.toggle("open"));
      if (closeBtn) closeBtn.addEventListener("click", () => drawer.classList.remove("open"));
      document.querySelectorAll("[data-open-ai-drawer]").forEach((btn) => {
        btn.addEventListener("click", () => drawer.classList.add("open"));
      });
    }
  }

  /* ========================================================================
     Live Reminder Pop-up Scheduler + Optional Desktop Notifications
     ======================================================================== */
  function renderReminderPopup(item) {
    const container = document.getElementById("reminderPopupContainer");
    if (!container) return;
    const key = `${item.kind}-${item.id}`;
    if (container.querySelector(`[data-reminder-key="${key}"]`)) return;

    const card = document.createElement("div");
    card.className = "reminder-popup-card";
    card.setAttribute("data-reminder-key", key);
    card.innerHTML = `
      <div style="display:flex; justify-content:space-between; align-items:center;">
        <span class="badge badge-primary">${item.kind === "task" ? "Task Due Reminder" : "Scheduled Reminder"}</span>
        <span style="font-size:0.75rem; color:var(--text-subtle);">${item.time || item.due_date || "Today"}</span>
      </div>
      <div style="font-weight:600; font-size:0.92rem;"></div>
      <div class="reminder-popup-actions"></div>
    `;
    card.querySelectorAll("div")[2].textContent = item.title;
    const actions = card.querySelector(".reminder-popup-actions");

    if (item.kind === "reminder") {
      const snoozeBtn = document.createElement("button");
      snoozeBtn.type = "button";
      snoozeBtn.className = "btn btn-secondary btn-sm";
      snoozeBtn.textContent = "Snooze 15m";
      snoozeBtn.addEventListener("click", () => {
        postJson(`/api/reminders/${item.id}/snooze`, {}).then(() => {
          card.remove();
          showToast("Reminder snoozed for 15 minutes.", "info");
        });
      });

      const dismissBtn = document.createElement("button");
      dismissBtn.type = "button";
      dismissBtn.className = "btn btn-primary btn-sm";
      dismissBtn.textContent = "Dismiss";
      dismissBtn.addEventListener("click", () => {
        postJson(`/api/reminders/${item.id}/dismiss`, {}).then(() => card.remove());
      });
      actions.appendChild(snoozeBtn);
      actions.appendChild(dismissBtn);
    } else {
      const doneBtn = document.createElement("button");
      doneBtn.type = "button";
      doneBtn.className = "btn btn-success btn-sm";
      doneBtn.textContent = "Mark Done";
      doneBtn.addEventListener("click", () => {
        postJson(`/tasks/${item.id}/toggle`, {}).then(() => {
          card.remove();
          showToast(`Completed '${item.title}'!`, "success");
        });
      });

      const hideBtn = document.createElement("button");
      hideBtn.type = "button";
      hideBtn.className = "btn btn-secondary btn-sm";
      hideBtn.textContent = "Later";
      hideBtn.addEventListener("click", () => {
        sessionStorage.setItem(`dismissed_${key}`, "1");
        card.remove();
      });
      actions.appendChild(doneBtn);
      actions.appendChild(hideBtn);
    }
    container.appendChild(card);
  }

  function initReminders() {
    const desktopBtn = document.getElementById("requestDesktopNotifBtn");
    if (desktopBtn && "Notification" in window) {
      desktopBtn.addEventListener("click", () => {
        Notification.requestPermission().then((perm) => {
          showToast(`Browser notifications: ${perm}`, perm === "granted" ? "success" : "info");
        });
      });
    }

    const previewBtn = document.getElementById("testReminderPopupBtn");
    if (previewBtn) {
      previewBtn.addEventListener("click", () => {
        renderReminderPopup({
          kind: "task",
          id: 0,
          title: "Preview: Stay consistent with your daily plan!",
          due_date: "Now",
        });
      });
    }

    if (document.body.getAttribute("data-authenticated") !== "1") return;

    const pollDueReminders = () => {
      fetch("/api/reminders/due", { headers: { Accept: "application/json" } })
        .then((res) => (res.ok ? res.json() : null))
        .then((data) => {
          if (!data || !Array.isArray(data.due)) return;
          data.due.slice(0, 2).forEach((item) => {
            const key = `${item.kind}-${item.id}`;
            if (sessionStorage.getItem(`dismissed_${key}`)) return;
            renderReminderPopup(item);
            if (
              data.desktop_notif_enabled &&
              "Notification" in window &&
              Notification.permission === "granted" &&
              !sessionStorage.getItem(`desktop_sent_${key}`)
            ) {
              new Notification("GrowthTrack Reminder", { body: item.title });
              sessionStorage.setItem(`desktop_sent_${key}`, "1");
            }
          });
        })
        .catch(() => {});
    };

    pollDueReminders();
    setInterval(pollDueReminders, 60000);
  }

  document.addEventListener("DOMContentLoaded", () => {
    initTheme();
    initSidebarDrawer();
    initNotifications();
    initLiveSearch();
    initProgressRings();
    initToasts();
    initAuthTabs();
    initSettingsTabs();
    initPasswordHelpers();
    initModalsAndMenus();
    initAiCompanion();
    initReminders();
  });
})();
