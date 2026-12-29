const authDialog = document.querySelector("#auth");

const login = authDialog.querySelector("#login");
const loginButton = login.querySelector(".btn-primary");
const loginStatus = login.querySelector("#login-status");

loginButton.onclick = async () => {
  const email = login.querySelector("#login-email").value;
  const password = login.querySelector("#login-1").value;

  loginStatus.textContent = "";
  loginButton.disabled = true;

  try {
    await authRequest("/api/auth/login", {
      email: email,
      password: password
    });

    window.location.reload();
  } catch (error) {
    loginStatus.textContent = error.message;
  } finally {
    loginButton.disabled = false;
  }
};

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
  loginStatus.textContent = "";
  resetSignup();
  showAuthMode("login");
};

const signup = authDialog.querySelector("#signup");
const fields = signup.querySelectorAll("input, select");
const signupButton = signup.querySelector(".btn-primary");
const signupStatus = signup.querySelector("#signup-status");
const password = signup.querySelector("#signup-1");
const confirmation = signup.querySelector("#signup-2");

let signupPending = false;

async function loadFaculties() {
  const faculty = signup.querySelector("#faculty");

  try {
    const response = await fetch("/api/faculties");

    if (!response.ok) {
      throw new Error("Pridobivanje fakultet ni uspelo.");
    }

    const faculties = await response.json();

    for (const item of faculties) {
      const option = document.createElement("option");
      option.value = item.id;
      option.textContent = item.short_name + " - " + item.name;
      faculty.appendChild(option);
    }

  } catch (error) {
    signupStatus.textContent = "Pridobivanje fakultet ni uspelo.";
  }
}

// prazno sporocilo pomeni, da je vrednost veljavna
function fieldError(field) {
  if (!field.value.trim()) {
    return field.id === "faculty" ? "Izberi fakulteto." : "Izpolni to polje.";
  }
  if (field.type === "email" && field.validity.typeMismatch) {
    return "Vnesi veljaven e-poštni naslov.";
  }
  if (field.id === "nickname") return nicknameError(field.value);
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

  signupButton.disabled = !valid || signupPending;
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

signupButton.onclick = async () => {
  validateSignup();
  if (signupButton.disabled) return;

  const email = signup.querySelector("#signup-email").value;
  const username = signup.querySelector("#nickname").value;
  const facultyId = Number(signup.querySelector("#faculty").value);

  signupStatus.textContent = "";
  signupPending = true;
  signupButton.disabled = true;

  try {
    await authRequest("/api/auth/register", {
      email: email,
      username: username,
      password: password.value,
      faculty_id: facultyId
    });

    login.querySelector("#login-email").value = email;
    login.querySelector("#login-1").value = "";

    for (const field of fields) {
      field.value = "";
    }

    resetSignup();
    showAuthMode("login");

    loginStatus.textContent =
      "Registracija je uspešna. Sedaj se lahko prijaviš.";

  } catch (error) {
    signupStatus.textContent = error.message;
    signupStatus.scrollIntoView({ block: "nearest" });
  } finally {
    signupPending = false;
    validateSignup();
  }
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

loadFaculties();

if (authDialog.hasAttribute("data-auto-open")) authDialog.showModal();