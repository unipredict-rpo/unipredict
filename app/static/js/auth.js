const authDialog = document.querySelector("#auth");

// prijava, registracija in ponastavitev gesla si delijo isto okno
function showAuthMode(mode) {
  for (const section of authDialog.querySelectorAll("section")) {
    section.hidden = section.id !== mode;
    if (!section.hidden) {
      authDialog.querySelector("h2").textContent = section.dataset.title;
    }
  }
  authDialog.scrollTop = 0;
}

for (const button of authDialog.querySelectorAll("[data-mode]")) {
  button.onclick = () => {
    showAuthMode(button.dataset.mode);
    authDialog.querySelector("section:not([hidden]) input").focus();
  };
}

// ob kliku na oko spremenimo samo vidnost izbranega gesla
for (const button of authDialog.querySelectorAll(".password button")) {
  button.onclick = () => {
    const input = button.previousElementSibling;
    const reveal = input.type === "password";
    input.type = reveal ? "text" : "password";
    button.setAttribute("aria-pressed", reveal);
  };
}

// skupen odziv tudi za kartice na naslednjih straneh
document.addEventListener("click", event => {
  if (!event.target.closest("[data-login]")) return;
  if (menu.classList.contains("open")) showMenu(false);
  authDialog.showModal();
});

authDialog.querySelector(".auth-close").onclick = () => authDialog.close();

// zapremo samo ob kliku zunaj robov okna
authDialog.onclick = event => {
  if (event.target !== authDialog) return;
  const box = authDialog.getBoundingClientRect();
  if (event.clientX < box.left || event.clientX > box.right ||
      event.clientY < box.top || event.clientY > box.bottom) {
    authDialog.close();
  }
};

// ob zapiranju odstranimo vnesene podatke in znova skrijemo gesla
authDialog.onclose = () => {
  for (const input of authDialog.querySelectorAll("input, select")) input.value = "";
  for (const button of authDialog.querySelectorAll('.password [aria-pressed="true"]')) {
    button.click();
  }
  resetSignup();
  showAuthMode("login");
};

const signup = authDialog.querySelector("#signup");
const fields = signup.querySelectorAll("input, select");
const signupButton = signup.querySelector(".btn-primary");
const signupStatus = signup.querySelector("#signup-status");
const password = signup.querySelector("#signup-1");
const confirmation = signup.querySelector("#signup-2");

// prazno sporocilo pomeni, da je vrednost veljavna
function fieldError(field) {
  if (!field.value.trim()) {
    return field.id === "faculty" ? "Izberi fakulteto." : "Izpolni to polje.";
  }
  if (field.type === "email" && field.validity.typeMismatch) {
    return "Vnesi veljaven e-poštni naslov.";
  }
  if (field.id === "nickname" && (field.value.trim().length < field.minLength || field.value.length > field.maxLength)) {
    return "Vzdevek mora imeti od 3 do 20 znakov.";
  }
  if (field === password && field.value.length < field.minLength) {
    return "Geslo mora imeti najmanj 15 znakov.";
  }
  if (field === confirmation && field.value !== password.value) {
    return "Gesli se ne ujemata.";
  }
  return "";
}

// napako prikazemo po izhodu iz polja, nato jo sproti posodabljamo
function validateSignup() {
  let valid = true;
  for (const field of fields) {
    const error = fieldError(field);
    if (error) valid = false;
    if (field.dataset.checked) {
      field.setAttribute("aria-invalid", Boolean(error));
      document.getElementById(field.id + "-error").textContent = error;
    }
  }

  const match = !fieldError(password) && !fieldError(confirmation);
  const message = signup.querySelector("#signup-2-error");
  message.classList.toggle("match", match);
  if (match) message.textContent = "✓ Gesli se ujemata.";
  else if (!confirmation.dataset.checked) message.textContent = "";

  signupButton.disabled = !valid;
}

for (const field of fields) {
  field.onblur = () => {
    field.dataset.checked = "true";
    validateSignup();
  };
  field.oninput = () => {
    signupStatus.textContent = "";
    validateSignup();
  };
}

// v predogledu podatkov ne posiljamo na streznik
signupButton.onclick = () => {
  signupStatus.textContent = "Vnos je veljaven. To je predogled, račun ni ustvarjen.";
  signupStatus.scrollIntoView({ block: "nearest" });
};

function resetSignup() {
  for (const field of fields) {
    delete field.dataset.checked;
    field.removeAttribute("aria-invalid");
  }
  for (const message of signup.querySelectorAll(".field-error")) {
    message.textContent = "";
    message.classList.remove("match");
  }
  signupStatus.textContent = "";
  signupButton.disabled = true;
}

authDialog.showModal();
