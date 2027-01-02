const editDialog = document.querySelector("#profile-edit");
const editForm = editDialog.querySelector("form");
const profileName = document.querySelector("#profile-name");
const editStatus = document.querySelector("#profile-edit-status");
const editError = document.querySelector("#profile-edit-error");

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
    local[0] + "•••••@" + domain;
}

showMaskedEmail();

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

document.querySelector(".edit-profile").onclick = () => {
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

// zavihka zamenjamo na isti strani, povezavi pa ohranita svoja naslova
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