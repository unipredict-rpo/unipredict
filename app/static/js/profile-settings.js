// izbira teme se posodobi tudi ob preklopu v stranskem meniju
const themeOptions = document.querySelectorAll("[data-theme-option]");

function updateThemeOptions() {
  for (const button of themeOptions) {
    button.setAttribute("aria-pressed", button.dataset.themeOption === root.dataset.theme);
  }
}

for (const button of themeOptions) {
  button.onclick = () => changeTheme(button.dataset.themeOption);
}
new MutationObserver(updateThemeOptions).observe(root, { attributeFilter: ["data-theme"] });
updateThemeOptions();

// v predogledu nastavitve obvestil shranimo lokalno
for (const input of document.querySelectorAll("[data-notification]")) {
  const key = "obvestila-" + input.dataset.notification;
  try {
    const value = localStorage.getItem(key);
    if (value !== null) input.checked = value === "true";
  } catch {}
  input.onchange = () => save(key, input.checked);
}

// uporabimo isto odjavo kot v zgornjem meniju
document.querySelector("#settings-logout")?.addEventListener("click", () => {
  document.querySelector("#logout-button").click();
});
