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
  showAuthMode("login");
};

authDialog.showModal();
