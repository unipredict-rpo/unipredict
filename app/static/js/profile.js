const historyButton = document.querySelector(".history-toggle");

// na zacetku prikazemo samo zadnje stiri spremembe
historyButton.onclick = () => {
  const expanded = historyButton.getAttribute("aria-expanded") === "true";
  historyButton.setAttribute("aria-expanded", !expanded);
  if (expanded) document.querySelector("#history").scrollTop = 0;
  historyButton.querySelector("span").textContent = expanded ? "Prikaži vse" : "Prikaži manj";
};

const editDialog = document.querySelector("#profile-edit");
const editForm = editDialog.querySelector("form");
const photoInput = document.querySelector("#edit-photo");
const photoError = document.querySelector("#photo-error");
const profileName = document.querySelector("#profile-name");
const profileProgram = document.querySelector("#profile-program");
const editStatus = document.querySelector("#profile-edit-status");
const currentPassword = document.querySelector("#edit-current-password");
const newPassword = document.querySelector("#edit-new-password");
const confirmPassword = document.querySelector("#edit-confirm-password");

let nickname = "drag1sa";
let email = "ime@student.um.si";
let savedPhoto = "";
let draftPhoto = "";

// prikazemo sliko ali zacetnice, ce slike ni
function updateAvatar(avatar, name, photo) {
  const initials = avatar.querySelector("span");
  const image = avatar.querySelector("img");
  initials.textContent = name.split(/\s+/).slice(0, 2).map(word => word[0]).join("").toUpperCase();
  initials.hidden = Boolean(photo);
  image.hidden = !photo;
  if (photo) image.src = photo;
  else image.removeAttribute("src");
}

document.querySelector(".edit-profile").onclick = () => {
  editForm.elements.fullName.value = profileName.textContent;
  editForm.elements.program.value = profileProgram.textContent;
  editForm.elements.nickname.value = nickname;
  editForm.elements.email.value = email;
  updateAvatar(editDialog.querySelector(".avatar"), profileName.textContent, savedPhoto);
  editDialog.showModal();
};

photoInput.onchange = () => {
  if (draftPhoto) URL.revokeObjectURL(draftPhoto);
  draftPhoto = "";
  photoError.textContent = "";
  const file = photoInput.files[0];
  if (file) {
    if (["image/jpeg", "image/png", "image/webp"].includes(file.type) && file.size <= 5 * 1024 * 1024) {
      draftPhoto = URL.createObjectURL(file);
    } else {
      photoInput.value = "";
      photoError.textContent = "Izberi sliko JPG, PNG ali WebP do 5 MB.";
    }
  }
  updateAvatar(editDialog.querySelector(".avatar"), profileName.textContent, draftPhoto || savedPhoto);
};

function validateProfilePasswords() {
  const changing = Boolean(currentPassword.value || newPassword.value || confirmPassword.value);
  currentPassword.setCustomValidity(changing && !currentPassword.value ? "Vnesi trenutno geslo." : "");
  newPassword.setCustomValidity(changing && newPassword.value.length < 15 ? "Vnesi najmanj 15 znakov." : "");
  confirmPassword.setCustomValidity(changing && newPassword.value !== confirmPassword.value ? "Gesli se ne ujemata." : "");
  return changing;
}

editForm.oninput = event => {
  event.target.setCustomValidity("");
  validateProfilePasswords();
};

editForm.onsubmit = event => {
  event.preventDefault();
  const changingPassword = validateProfilePasswords();
  if (changingPassword) editDialog.querySelector(".edit-password").open = true;

  const name = editForm.elements.fullName.value.trim();
  const program = editForm.elements.program.value.trim();
  const nextNickname = editForm.elements.nickname.value.trim();
  editForm.elements.fullName.setCustomValidity(name ? "" : "Vnesi ime in priimek.");
  editForm.elements.program.setCustomValidity(program ? "" : "Vnesi študijski program.");
  editForm.elements.nickname.setCustomValidity(nextNickname.length >= 3 ? "" : "Vnesi najmanj 3 znake.");
  if (!editForm.reportValidity()) return;

  profileName.textContent = name;
  profileProgram.textContent = program;
  nickname = nextNickname;
  email = editForm.elements.email.value;
  if (draftPhoto) {
    if (savedPhoto) URL.revokeObjectURL(savedPhoto);
    savedPhoto = draftPhoto;
    draftPhoto = "";
  }

  updateAvatar(document.querySelector("#profile-avatar"), name, savedPhoto);
  editStatus.textContent = changingPassword
    ? "Profil je posodobljen v predogledu. Geslo računa ni bilo spremenjeno."
    : "Profil je posodobljen v predogledu.";
  editDialog.close();
};

document.querySelector("#cancel-profile-edit").onclick = () => editDialog.close();
editDialog.onclose = () => {
  if (draftPhoto) URL.revokeObjectURL(draftPhoto);
  draftPhoto = "";
  editForm.reset();
  for (const input of editForm.querySelectorAll("input")) input.setCustomValidity("");
  photoError.textContent = "";
  validateProfilePasswords();
  editDialog.querySelector(".edit-password").open = false;
};
