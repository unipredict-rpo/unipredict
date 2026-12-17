let previousY = window.scrollY;

window.addEventListener("scroll", () => {
  const currentY = Math.max(0, window.scrollY);
  if (currentY === previousY) return;

  const scrollingDown = currentY > previousY;
  document.body.classList.toggle("header-hidden", scrollingDown && currentY > 0);
  previousY = currentY;
}, { passive: true });

const find = selector => document.querySelector(selector);
const menu = find(".sidebar");
const mobile = matchMedia("(max-width: 800px)");

function showMenu(open) {
  menu.classList.toggle("open", open);
  find(".scrim").hidden = !open || !mobile.matches;
  find("main").inert = find(".topbar").inert = open && mobile.matches;
  document.querySelectorAll("[data-menu]").forEach(button => button.setAttribute("aria-expanded", open));
  if (mobile.matches) find(open ? ".sidebar button" : ".topbar button").focus();
}

if (menu) {
  document.querySelectorAll("[data-menu]").forEach(button => {
    button.onclick = () => showMenu(!menu.classList.contains("open"));
  });
  find(".scrim").onclick = () => showMenu(false);
  mobile.onchange = () => { if (menu.classList.contains("open")) showMenu(false); };
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && menu.classList.contains("open")) showMenu(false);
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
const systemDark = matchMedia("(prefers-color-scheme: dark)");
function applyTheme(theme) {
  root.dataset.theme = theme;
  const dark = theme === "dark" || (theme === "system" && systemDark.matches);
  root.dataset.bsTheme = dark ? "dark" : "light";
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
if (menu) find(".theme").onclick = () => changeTheme(root.dataset.bsTheme === "dark" ? "light" : "dark");

const predict = find("#predict");
if (predict) {
  document.querySelectorAll('[name="choice"]').forEach(radio => radio.onchange = () => {
    find("#answer").textContent = radio.value;
    predict.disabled = false;
  });
  predict.onclick = () => find("dialog").showModal();
}
