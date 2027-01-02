// prejsnji polozaj strani potrebujemo za dolocanje smeri pomikanja
let previousY = window.scrollY;

window.addEventListener("scroll", () => {
  const currentY = Math.max(0, window.scrollY);

  if (currentY === previousY) return;

  const scrollingDown = currentY > previousY;

  document.body.classList.toggle(
    "header-hidden",
    scrollingDown && currentY > 0
  );

  previousY = currentY;

  if (menu && menu.classList.contains("open")) {
    showMenu(false);
  }
}, { passive: true });

const find = selector => document.querySelector(selector);
const menu = find(".sidebar");
const helpPanel = find("#help");

const mobile = matchMedia("(max-width: 800px)");

function showMenu(open) {
  if (!open && helpPanel.matches(":popover-open")) {
    helpPanel.hidePopover();
  }

  menu.classList.toggle("open", open);

  find(".scrim").hidden = !open || !mobile.matches;

  find("main").inert =
    find(".topbar").inert = open && mobile.matches;

  document.querySelectorAll("[data-menu]").forEach(button => {
    button.setAttribute("aria-expanded", open);
  });

  if (mobile.matches) {
    find(open ? ".sidebar button" : ".topbar button").focus();
  }
}

if (menu) {
  document.querySelectorAll("[data-menu]").forEach(button => {
    button.onclick = () => showMenu(!menu.classList.contains("open"));
  });

  find(".scrim").onclick = () => showMenu(false);

  mobile.onchange = () => {
    if (menu.classList.contains("open")) {
      showMenu(false);
    }
  };

  document.addEventListener("keydown", event => {
    if (helpPanel.matches(":popover-open")) return;

    if (event.key === "Escape" && menu.classList.contains("open")) {
      showMenu(false);
    }
  });

  document.addEventListener("click", event => {
    if (!menu.classList.contains("open")) return;

    if (helpPanel.contains(event.target)) return;

    if (
      !menu.contains(event.target) &&
      !event.target.closest("[data-menu]")
    ) {
      showMenu(false);
    }
  });
}

function save(key, value) {
  try {
    localStorage.setItem(key, value);
  } catch {
    find("#storage-error").hidden = false;
  }
}

const root = document.documentElement;
const accountTheme = find("#account-theme");

const systemDark = matchMedia("(prefers-color-scheme: dark)");

function applyTheme(theme) {
  root.dataset.theme = theme;

  const dark = theme === "dark" ||
    (theme === "system" && systemDark.matches);

  root.dataset.bsTheme = dark ? "dark" : "light";

  if (accountTheme) {
    accountTheme.setAttribute("aria-checked", dark);
  }

  if (menu) {
    const label = dark ? "Svetla tema" : "Temna tema";

    find(".theme span").textContent = label;
    find(".theme").setAttribute("aria-label", label);
  }
}

function changeTheme(theme) {
  applyTheme(theme);
  save("tema", theme);
}

applyTheme(root.dataset.theme || "system");

systemDark.onchange = () => applyTheme(root.dataset.theme);

function toggleTheme() {
  changeTheme(
    root.dataset.bsTheme === "dark" ? "light" : "dark"
  );
}

if (menu) find(".theme").onclick = toggleTheme;

if (accountTheme) accountTheme.onclick = toggleTheme;

const predict = find("#predict");

if (predict) {
  document.querySelectorAll('[name="choice"]').forEach(radio => {
    radio.onchange = () => {
      find("#answer").textContent = radio.value;
      predict.disabled = false;
    };
  });

  predict.onclick = () => find("dialog").showModal();
}

// obvestila
const alertsPanel = find("#alerts");
let alertCount = find(".alert-count");

function addNotification(message) {
  if (!alertsPanel) return;

  const item = document.createElement("li");
  item.textContent = message;

  const list = alertsPanel.querySelector(".alert-list");

  find("#alerts-empty")?.remove();

  list.prepend(item);
  list.scrollTop = 0;

  const bell = find(".alert-bell");

  if (!alertCount) {
    alertCount = document.createElement("span");
    alertCount.className = "alert-count";
  }

  alertCount.textContent = alertCount.isConnected
    ? Number(alertCount.textContent) + 1
    : 1;

  bell.append(alertCount);

  bell.setAttribute(
    "aria-label",
    "Obvestila, neprebrano: " + alertCount.textContent
  );
}

if (alertsPanel) {
  const bell = find(".alert-bell");

  if (alertCount) {
    bell.setAttribute(
      "aria-label",
      "Obvestila, neprebrano: " + alertCount.textContent
    );
  }

  alertsPanel.addEventListener("toggle", event => {
    if (event.newState === "open") {
      alertCount?.remove();

      bell.setAttribute("aria-label", "Obvestila");
    }
  });
}

// preverjanje vzdevka
function nicknameError(value) {
  if (!/^[\p{L}\p{Nd}_]+$/u.test(value)) {
    return "Uporabi samo črke, številke in podčrtaj.";
  }

  if (!/^[\p{L}\p{Nd}_]{3,20}$/u.test(value)) {
    return "Vzdevek mora imeti od 3 do 20 znakov.";
  }

  return "";
}

// odjava
const logoutButton = document.querySelector("#logout-button");

if (logoutButton) {
  logoutButton.onclick = async () => {
    logoutButton.disabled = true;

    try {
      await authRequest("/api/auth/logout", {});

      window.location.href = "/";

    } catch (error) {
      alert(error.message);

      logoutButton.disabled = false;
    }
  };
}

// prikaz podatkov uporabnika v navigaciji
function renderNavigationProfile(profile) {
  document.querySelectorAll("[data-profile-name]").forEach(element => {
    element.textContent = profile.username;
  });

  document.querySelectorAll("[data-profile-avatar]").forEach(avatar => {
    const initials = avatar.querySelector("span");

    if (initials) {
      initials.textContent = profile.username.slice(0, 2).toUpperCase();
    }
  });
}

function renderNavigationBalance(balance) {
  const value = Number.isSafeInteger(balance)
    ? balance.toLocaleString("sl-SI", {
        useGrouping: "always"
      }) + " TUM"
    : "— TUM";

  document.querySelectorAll("[data-tum]").forEach(element => {
    element.textContent = value;
  });
}

async function loadNavigationFaculty(facultyId) {
  const response = await fetch("/api/faculties");

  if (!response.ok) {
    throw new Error("Pridobivanje fakultet ni uspelo.");
  }

  const faculties = await response.json();

  const faculty = faculties.find(item => item.id === facultyId);

  document.querySelectorAll("[data-profile-faculty]").forEach(element => {
    element.textContent = faculty?.short_name || "";
    element.hidden = !faculty;
  });
}

async function loadNavigationBalance() {
  const statistics = await getProfileStatistics();

  renderNavigationBalance(statistics.available_points);
}

async function loadNavigationProfile() {
  if (!logoutButton) return;

  try {
    const profile = await getProfile();

    renderNavigationProfile(profile);

    const tasks = [];

    if (profile.faculty_id !== null && profile.faculty_id !== undefined) {
      tasks.push(loadNavigationFaculty(profile.faculty_id));
    }

    if (profile.role === "student") {
      tasks.push(loadNavigationBalance());
    }

    const responses = await Promise.allSettled(tasks);

    responses.forEach(response => {
      if (response.status === "rejected") {
        console.error(response.reason);
      }
    });

  } catch (error) {
    console.error("Pridobivanje uporabniških podatkov ni uspelo.", error);
  }
}

loadNavigationProfile();