(() => {
  "use strict";

  const root = document.documentElement;
  root.classList.add("js");

  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const finePointer = window.matchMedia("(pointer: fine)").matches;

  const $ = (selector, scope = document) => scope.querySelector(selector);
  const $$ = (selector, scope = document) => Array.from(scope.querySelectorAll(selector));

  /* ---------------------------------------------------------------- boot */
  const boot = $("#boot");
  if (boot) {
    let seen = false;
    try {
      seen = sessionStorage.getItem("oni.boot") === "1";
    } catch {
      seen = false;
    }

    const ready = () => {
      document.body.classList.add("is-ready");
      try {
        sessionStorage.setItem("oni.boot", "1");
      } catch {
        // Storage is optional.
      }
      revealTerminal();
    };

    if (seen || reducedMotion) {
      ready();
    } else {
      window.setTimeout(ready, 620);
    }
  } else {
    revealTerminal();
  }

  /* --------------------------------------------------------------- theme */
  const themeToggle = $("#theme-toggle");

  function readTheme() {
    try {
      const stored = localStorage.getItem("oni.theme");
      if (stored === "light" || stored === "dark") return stored;
    } catch {
      // Ignore storage failures.
    }
    return "dark";
  }

  function applyTheme(theme) {
    root.setAttribute("data-theme", theme);
    const meta = $('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", theme === "light" ? "#f3efe6" : "#0b0b0c");
    if (!themeToggle) return;
    const next = theme === "dark" ? "light" : "dark";
    themeToggle.setAttribute("aria-label", `Switch to ${next} mode`);
    themeToggle.setAttribute("aria-pressed", String(theme === "light"));
    themeToggle.textContent = theme === "dark" ? "◐" : "◑";
  }

  applyTheme(readTheme());

  if (themeToggle) {
    themeToggle.addEventListener("click", () => {
      const current = root.getAttribute("data-theme") === "light" ? "light" : "dark";
      const next = current === "dark" ? "light" : "dark";
      applyTheme(next);
      try {
        localStorage.setItem("oni.theme", next);
      } catch {
        // Ignore storage failures.
      }
    });
  }

  /* ---------------------------------------------------------------- menu */
  const nav = $("#nav");
  const menuToggle = $("#menu-toggle");

  if (nav && menuToggle) {
    const closeMenu = () => {
      nav.classList.remove("is-open");
      menuToggle.setAttribute("aria-expanded", "false");
      menuToggle.setAttribute("aria-label", "Open menu");
    };

    menuToggle.addEventListener("click", () => {
      const open = nav.classList.toggle("is-open");
      menuToggle.setAttribute("aria-expanded", String(open));
      menuToggle.setAttribute("aria-label", open ? "Close menu" : "Open menu");
    });

    nav.addEventListener("click", (event) => {
      if (event.target instanceof HTMLAnchorElement) closeMenu();
    });

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape") closeMenu();
    });
  }

  /* ----------------------------------------------------------- scroll UI */
  const header = $("#site-header");
  const progress = $("#scroll-progress");

  let ticking = false;
  function onScroll() {
    if (ticking) return;
    ticking = true;
    window.requestAnimationFrame(() => {
      const y = window.scrollY;
      if (header) header.classList.toggle("is-scrolled", y > 6);
      if (progress) {
        const max = document.documentElement.scrollHeight - window.innerHeight;
        progress.style.width = max > 0 ? `${Math.min(100, (y / max) * 100)}%` : "0";
      }
      ticking = false;
    });
  }

  onScroll();
  window.addEventListener("scroll", onScroll, { passive: true });
  window.addEventListener("resize", onScroll);

  /* -------------------------------------------------------------- reveal */
  const revealItems = $$(".reveal");
  if (!reducedMotion && "IntersectionObserver" in window) {
    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            observer.unobserve(entry.target);
          }
        }
      },
      { rootMargin: "0px 0px -6% 0px", threshold: 0.08 },
    );
    revealItems.forEach((item) => observer.observe(item));
  } else {
    revealItems.forEach((item) => item.classList.add("is-visible"));
  }

  /* ----------------------------------------------------------- workflow */
  const steps = $$(".step");
  const meter = $("#workflow-meter-fill");
  const caption = $("#workflow-caption");

  if (steps.length && "IntersectionObserver" in window) {
    const stepObserver = new IntersectionObserver(
      (entries) => {
        const visible = entries
          .filter((entry) => entry.isIntersecting)
          .sort((a, b) => b.intersectionRatio - a.intersectionRatio);
        if (!visible.length) return;
        const step = visible[0].target;
        const index = steps.indexOf(step);
        steps.forEach((item, i) => item.classList.toggle("is-active", i === index));
        if (meter) meter.style.width = `${((index + 1) / steps.length) * 100}%`;
        if (caption) caption.textContent = step.dataset.caption || "";
      },
      { rootMargin: "-18% 0px -58% 0px", threshold: [0.2, 0.5, 0.8] },
    );
    steps.forEach((step) => stepObserver.observe(step));
  }

  /* --------------------------------------------------------- terminal */
  const terminalLines = $$("[data-terminal] .t-line");

  function revealTerminal() {
    if (!terminalLines.length) return;
    if (reducedMotion) {
      terminalLines.forEach((line) => line.classList.add("is-visible"));
      return;
    }
    terminalLines.forEach((line, index) => {
      window.setTimeout(() => line.classList.add("is-visible"), 120 + index * 155);
    });
  }

  if (!boot) revealTerminal();

  /* -------------------------------------------------------------- tilt */
  if (finePointer && !reducedMotion) {
    $$("[data-tilt]").forEach((card) => {
      let frame = 0;
      card.addEventListener("pointermove", (event) => {
        if (frame) return;
        frame = window.requestAnimationFrame(() => {
          const rect = card.getBoundingClientRect();
          const x = (event.clientX - rect.left) / rect.width - 0.5;
          const y = (event.clientY - rect.top) / rect.height - 0.5;
          card.style.transform = `perspective(1000px) rotateX(${(-y * 4).toFixed(2)}deg) rotateY(${(x * 5).toFixed(2)}deg)`;
          frame = 0;
        });
      });
      card.addEventListener("pointerleave", () => {
        card.style.transform = "";
      });
    });
  }

  /* ------------------------------------------------------------- glitch */
  const hannya = $("#hannya");
  if (hannya) {
    hannya.addEventListener("click", () => {
      if (reducedMotion) return;
      const stage = hannya.closest(".hero-stage");
      if (!stage) return;
      stage.classList.remove("glitch");
      void stage.offsetWidth;
      stage.classList.add("glitch");
      window.setTimeout(() => stage.classList.remove("glitch"), 560);
    });
  }

  let konami = [];
  const code = ["ArrowUp", "ArrowUp", "ArrowDown", "ArrowDown", "ArrowLeft", "ArrowRight", "ArrowLeft", "ArrowRight", "b", "a"];
  document.addEventListener("keydown", (event) => {
    konami.push(event.key);
    konami = konami.slice(-code.length);
    if (konami.join(",") === code.join(",") && hannya) {
      hannya.click();
      konami = [];
    }
  });

  /* -------------------------------------------------------------- copy */
  $$("[data-copy-target]").forEach((button) => {
    button.addEventListener("click", async () => {
      const target = document.getElementById(button.dataset.copyTarget);
      if (!target) return;
      const text = target.textContent || "";
      try {
        await navigator.clipboard.writeText(text.trim());
      } catch {
        const area = document.createElement("textarea");
        area.value = text.trim();
        area.style.position = "fixed";
        area.style.opacity = "0";
        document.body.appendChild(area);
        area.select();
        try {
          document.execCommand("copy");
        } catch {
          // Clipboard is best-effort.
        }
        area.remove();
      }
      const original = button.textContent;
      button.textContent = "Copied";
      window.setTimeout(() => {
        button.textContent = original;
      }, 1400);
    });
  });

  /* --------------------------------------------------------- code tabs */
  const tabs = $$("[data-tab]");
  const panels = $$("[data-panel]");

  if (tabs.length) {
    tabs.forEach((tab) => {
      tab.addEventListener("click", () => {
        const target = tab.dataset.tab;
        tabs.forEach((item) => {
          const on = item === tab;
          item.classList.toggle("is-on", on);
          item.setAttribute("aria-selected", String(on));
        });
        panels.forEach((panel) => {
          const on = panel.dataset.panel === target;
          panel.classList.toggle("is-on", on);
          panel.hidden = !on;
        });
      });
    });
  }

  /* --------------------------------------------------------- docs filter */
  const docsSearch = $("#docs-search");
  const docCards = $$(".doc-card");
  const filterChips = $$("[data-filter]");
  const docsEmpty = $("#docs-empty");
  let activeFilter = "all";

  function applyDocsFilter() {
    if (!docCards.length) return;
    const query = (docsSearch?.value || "").trim().toLowerCase();
    let shown = 0;

    docCards.forEach((card) => {
      const tags = (card.dataset.tags || "").toLowerCase();
      const text = card.textContent.toLowerCase();
      const tagOk = activeFilter === "all" || tags.includes(activeFilter);
      const queryOk = !query || text.includes(query) || tags.includes(query);
      const visible = tagOk && queryOk;
      card.hidden = !visible;
      if (visible) shown += 1;
    });

    if (docsEmpty) docsEmpty.hidden = shown !== 0;
  }

  if (docsSearch) docsSearch.addEventListener("input", applyDocsFilter);

  filterChips.forEach((chip) => {
    chip.addEventListener("click", () => {
      activeFilter = chip.dataset.filter || "all";
      filterChips.forEach((item) => item.classList.toggle("is-on", item === chip));
      applyDocsFilter();
    });
  });

  /* ----------------------------------------------------------- docs nav */
  const docsNavSearch = $("#docs-nav-search");
  if (docsNavSearch) {
    docsNavSearch.addEventListener("input", () => {
      const query = docsNavSearch.value.trim().toLowerCase();
      $$(".docs-nav a[href^='#']").forEach((link) => {
        link.hidden = Boolean(query) && !link.textContent.toLowerCase().includes(query);
      });
    });
  }

  const docSections = $$("[data-doc-section]");
  const docLinks = $$(".docs-nav a[href^='#']");
  if (docSections.length && "IntersectionObserver" in window) {
    const docObserver = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (!entry.isIntersecting) continue;
          const id = entry.target.id;
          docLinks.forEach((link) => {
            link.classList.toggle("is-active", link.getAttribute("href") === `#${id}`);
          });
        }
      },
      { rootMargin: "-12% 0px -70% 0px", threshold: 0 },
    );
    docSections.forEach((section) => docObserver.observe(section));
  }

  /* --------------------------------------------------------------- year */
  const year = $("#year");
  if (year) year.textContent = String(new Date().getFullYear());
})();
