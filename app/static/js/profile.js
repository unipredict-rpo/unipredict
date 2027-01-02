const editDialog = document.querySelector("#profile-edit");
const editForm = editDialog.querySelector("form");
const profileName = document.querySelector("#profile-name");
const editStatus = document.querySelector("#profile-edit-status");
const editError = document.querySelector("#profile-edit-error");
const editButton = document.querySelector(".edit-profile");

const currentPassword = document.querySelector("#edit-current-password");
const newPassword = document.querySelector("#edit-new-password");
const confirmPassword = document.querySelector("#edit-confirm-password");

const submitButton = editForm.querySelector('button[type="submit"]');
const cancelButton = document.querySelector("#cancel-profile-edit");

const preview = editDialog.dataset.preview === "true";

let email = editForm.elements.email.value;
let saving = false;

function showMaskedEmail() {
  const [local, domain] = email.split("@");

  document.querySelector("#profile-email").textContent =
    local && domain ? local[0] + "•••••@" + domain : "—";
}

function updateAvatar(avatar, name) {
  const initials = avatar.querySelector("span");
  const image = avatar.querySelector("img");

  initials.textContent = Array.from(name)
    .slice(0, 2)
    .join("")
    .toUpperCase();

  initials.hidden = false;

  if (image) {
    image.hidden = true;
    image.removeAttribute("src");
  }
}

function updateProfileDisplay(nickname) {
  profileName.textContent = nickname;

  updateAvatar(
    document.querySelector("#profile-avatar"),
    nickname
  );

  for (const label of document.querySelectorAll("[data-profile-name]")) {
    label.textContent = nickname;
  }

  for (const avatar of document.querySelectorAll("[data-profile-avatar]")) {
    updateAvatar(avatar, nickname);
  }
}

function renderProfileChart(history) {
  const chart = document.querySelector("#profile-chart");

  const balances = history.map(item =>
    Number(item.available_points)
  );

  if (balances.length === 0) {
    chart.textContent = "Za prikaz grafa še ni podatkov.";
    return;
  }

  const minimum = Math.min(0, ...balances);
  const maximum = Math.max(1000, ...balances);
  const range = maximum - minimum;
  const step = 510 / Math.max(1, balances.length - 1);

  const points = balances.map((balance, index) => {
    const x = 56 + index * step;
    const y = 168 - (balance - minimum) / range * 156;

    return `${x},${y}`;
  }).join(" ");

  let grid = "";

  for (let i = 0; i < 7; i++) {
    const y = 12 + i * 26;
    const label = Math.round(maximum - i * range / 6);

    grid += `
      <line x1="56" x2="575" y1="${y}" y2="${y}"/>
      <text x="45" y="${y + 5}" text-anchor="end">
        ${label}
      </text>
    `;
  }

  let markers = "";

  balances.forEach((balance, index) => {
    const x = 56 + index * step;
    const y = 168 - (balance - minimum) / range * 156;

    markers += `
      <line x1="${x}" x2="${x}" y1="12" y2="168"/>

      <circle cx="${x}" cy="${y}" r="4">
        <title>${index + 1}. teden: ${balance} TUM</title>
      </circle>

      <text x="${x}" y="190" text-anchor="middle">
        ${index + 1}. teden
      </text>
    `;
  });

  chart.innerHTML = `
    <svg viewBox="0 0 600 200" role="img"
         aria-label="Stanje po tednih v TUM: ${balances.join(", ")}">

      <defs>
        <linearGradient id="balance-fill" x2="0" y2="1">
          <stop stop-color="var(--primary)" stop-opacity="0.24"/>
          <stop offset="1" stop-color="var(--primary)" stop-opacity="0.03"/>
        </linearGradient>
      </defs>

      ${grid}

      <polygon
        points="56,168 ${points} ${56 + (balances.length - 1) * step},168"
        fill="url(#balance-fill)"/>

      <polyline
        points="${points}"
        fill="none"
        stroke="var(--primary)"
        stroke-width="2.5"/>

      ${markers}

    </svg>
  `;
}

function renderProfileHistory(history) {
  const list = document.querySelector("#history");

  list.replaceChildren();

  for (const item of history) {
    const row = document.createElement("li");
    const date = document.createElement("span");
    const change = document.createElement("b");

    const [year, month, day] = item.created_at
      .slice(0, 10)
      .split("-");

    date.textContent = `${day}. ${month}. ${year}`;

    const value = Number(item.balance_change);

    change.textContent = `${value >= 0 ? "+" : ""}${value} TUM`;

    if (value > 0) {
      change.classList.add("good");
    } else if (value < 0) {
      change.classList.add("bad");
    }

    row.append(
      date,
      document.createTextNode(item.question),
      change
    );

    list.append(row);
  }
}

async function loadProfile() {
  const loadError = document.querySelector("#profile-load-error");

  try {
    const [profile, stats, facultyResponse] = await Promise.all([
      getProfile(),
      getProfileStatistics(),
      fetch("/api/faculties")
    ]);

    if (!facultyResponse.ok) {
      throw new Error("Pridobivanje fakultet ni uspelo.");
    }

    const faculties = await facultyResponse.json();

    const faculty = faculties.find(
      item => item.id === profile.faculty_id
    );

    updateProfileDisplay(profile.username);

    document.querySelector("#profile-faculty").textContent =
      faculty?.short_name || "";

    email = profile.email;

    editForm.elements.nickname.value = profile.username;
    editForm.elements.email.value = email;

    showMaskedEmail();

    document.querySelector("#profile-balance").textContent =
      Number(stats.available_points).toLocaleString("sl-SI") + " TUM";

    document.querySelector("#profile-rank").textContent =
      stats.week.rank != null ? stats.week.rank + "." : "—";

    document.querySelector("#profile-success").textContent =
      stats.success_percent != null
        ? stats.success_percent + " %"
        : "—";

    const total = document.querySelector("#profile-total");

    total.textContent = stats.total_predictions;

    total.setAttribute(
      "aria-label",
      `Moje napovedi (${stats.total_predictions})`
    );

    const hasHistory = stats.history.length > 0;

    document.querySelector("#profile-history-panel").hidden =
      !hasHistory;

    document.querySelector("#profile-empty").hidden =
      hasHistory;

    if (hasHistory) {
      renderProfileChart(stats.weekly_history);
      renderProfileHistory(stats.history);
    }

    editButton.disabled = false;

  } catch (error) {
    loadError.textContent =
      error.message || "Nalaganje profila ni uspelo.";

    loadError.hidden = false;
  }
}

editButton.onclick = () => {
  editForm.elements.nickname.value = profileName.textContent;
  editForm.elements.email.value = email;
  editError.textContent = "";
  editStatus.textContent = "";

  editDialog.showModal();
};

function validateProfilePasswords() {
  const changing = Boolean(
    currentPassword.value ||
    newPassword.value ||
    confirmPassword.value
  );

  currentPassword.setCustomValidity(
    changing && !currentPassword.value
      ? "Vnesi trenutno geslo."
      : ""
  );

  newPassword.setCustomValidity(
    changing && newPassword.value.length < 15
      ? "Vnesi najmanj 15 znakov."
      : ""
  );

  confirmPassword.setCustomValidity(
    changing && newPassword.value !== confirmPassword.value
      ? "Gesli se ne ujemata."
      : ""
  );

  return changing;
}

editForm.oninput = event => {
  event.target.setCustomValidity("");
  editError.textContent = "";
  validateProfilePasswords();
};

editForm.onsubmit = async event => {
  event.preventDefault();

  if (saving) return;

  editError.textContent = "";

  const changingPassword = validateProfilePasswords();

  if (changingPassword) {
    editDialog.querySelector(".edit-password").open = true;
  }

  const nickname = editForm.elements.nickname.value.trim();

  editForm.elements.nickname.setCustomValidity(
    nicknameError(nickname)
  );

  if (!editForm.reportValidity()) return;

  const data = {};

  if (nickname !== profileName.textContent) {
    data.username = nickname;
  }

  if (changingPassword) {
    data.current_password = currentPassword.value;
    data.new_password = newPassword.value;
  }

  if (Object.keys(data).length === 0) {
    editDialog.close();
    return;
  }

  if (preview) {
    updateProfileDisplay(nickname);

    editStatus.textContent = changingPassword
      ? "Profil je posodobljen v predogledu. Geslo računa ni bilo spremenjeno."
      : "Profil je posodobljen v predogledu.";

    editDialog.close();
    return;
  }

  saving = true;
  submitButton.disabled = true;
  cancelButton.disabled = true;

  try {
    const result = await updateProfile(data);

    updateProfileDisplay(result.username);

    email = result.email;
    showMaskedEmail();

    editStatus.textContent = "Profil je uspešno posodobljen.";

    editDialog.close();

  } catch (error) {
    editError.textContent = error.message;

  } finally {
    saving = false;
    submitButton.disabled = false;
    cancelButton.disabled = false;
  }
};

cancelButton.onclick = () => {
  if (!saving) editDialog.close();
};

editDialog.addEventListener("cancel", event => {
  if (saving) event.preventDefault();
});

editDialog.onclose = () => {
  editForm.reset();

  for (const input of editForm.querySelectorAll("input")) {
    input.setCustomValidity("");
  }

  editError.textContent = "";

  validateProfilePasswords();

  editDialog.querySelector(".edit-password").open = false;
};

const profileTabs = document.querySelector(".profile-tabs");
const profileLinks = profileTabs.querySelectorAll("[data-profile-tab]");
const overviewPanel = document.querySelector("#profile-overview");
const settingsPanel = document.querySelector("#profile-settings");

function showProfileTab(tab) {
  profileTabs.dataset.active = tab;
  overviewPanel.hidden = tab !== "overview";
  settingsPanel.hidden = tab !== "settings";

  for (const link of profileLinks) {
    if (link.dataset.profileTab === tab) {
      link.setAttribute("aria-current", "page");
    } else {
      link.removeAttribute("aria-current");
    }
  }
}

for (const link of profileLinks) {
  link.onclick = event => {
    if (
      event.button !== 0 ||
      event.ctrlKey ||
      event.metaKey ||
      event.shiftKey ||
      event.altKey
    ) return;

    event.preventDefault();

    if (profileTabs.dataset.active === link.dataset.profileTab) return;

    history.pushState(null, "", link.href);

    showProfileTab(link.dataset.profileTab);
  };
}

window.addEventListener("popstate", () => {
  const settings =
    new URLSearchParams(location.search).get("tab") === "nastavitve";

  showProfileTab(settings ? "settings" : "overview");
});

if (preview) {
  showMaskedEmail();
} else {
  loadProfile();
}