// prejsnji polozaj strani potrebujemo za dolocanje smeri pomikanja
let previousY = window.scrollY;

window.addEventListener("scroll", () => {
  // negativne vrednosti ob pomiku cez vrh strani obravnavamo kot nic
  const currentY = Math.max(0, window.scrollY);
  if (currentY === previousY) return;

  // pri pomikanju navzdol skrijemo zgornjo vrstico, pri pomikanju navzgor jo prikazemo
  const scrollingDown = currentY > previousY;
  document.body.classList.toggle("header-hidden", scrollingDown && currentY > 0);
  previousY = currentY;

  // zapri meni med pomikanjem
  if (menu && menu.classList.contains("open")) {
    showMenu(false);
  }
}, { passive: true });

// poisci prvi element, ki ustreza podanemu selektorju
const find = selector => document.querySelector(selector);
const menu = find(".sidebar");
const helpPanel = find("#help");

// preveri, ali je zaslon sirok najvec 800 slikovnih pik
const mobile = matchMedia("(max-width: 800px)");

// vrednost true odpre meni, false ga zapre
function showMenu(open) {
  if (!open && helpPanel.matches(":popover-open")) helpPanel.hidePopover();
  menu.classList.toggle("open", open);

  // na telefonu zatemnimo ozadje in preprecimo klike ter fokus na elementih za menijem
  find(".scrim").hidden = !open || !mobile.matches;
  find("main").inert = find(".topbar").inert = open && mobile.matches;

  // bralnikom zaslona sporocimo, ali je meni odprt
  document.querySelectorAll("[data-menu]").forEach(button => button.setAttribute("aria-expanded", open));

  // ob odprtju premaknemo fokus v meni, ob zaprtju pa nazaj na gumb v zgornji vrstici
  if (mobile.matches) find(open ? ".sidebar button" : ".topbar button").focus();
}

if (menu) {
  // klik na gumb obrne trenutno stanje menija
  document.querySelectorAll("[data-menu]").forEach(button => {
    button.onclick = () => showMenu(!menu.classList.contains("open"));
  });

  // na telefonu klik na zatemnjeno ozadje zapre meni
  find(".scrim").onclick = () => showMenu(false);

  // ob prehodu med mobilnim in namiznim prikazom zapremo meni
  mobile.onchange = () => { if (menu.classList.contains("open")) showMenu(false); };

  // tipka escape zapre odprti meni
  document.addEventListener("keydown", event => {
    if (helpPanel.matches(":popover-open")) return;
    if (event.key === "Escape" && menu.classList.contains("open")) showMenu(false);
  });

  // zapri meni ob kliku izven njega
  document.addEventListener("click", (event) => {
    if (!menu.classList.contains("open")) return;

    if (helpPanel.contains(event.target)) return;
    if (!menu.contains(event.target) && !event.target.closest("[data-menu]")) {
      showMenu(false);
    }
  });
}

// shrani nastavitev v brskalnik ali prikazi opozorilo, ce shranjevanje ne uspe
function save(key, value) {
  try {
    localStorage.setItem(key, value);
  } catch {
    find("#storage-error").hidden = false;
  }
}

// na korenskem elementu strani nastavimo temo za celoten dokument
const root = document.documentElement;
const accountTheme = find("#account-theme");

// spremljamo, ali uporabnik v sistemu uporablja temno temo
const systemDark = matchMedia("(prefers-color-scheme: dark)");

// uporabi izbrano temo brez spreminjanja shranjene nastavitve
function applyTheme(theme) {
  root.dataset.theme = theme;

  // pri sistemski temi uporabimo trenutno nastavitev naprave
  const dark = theme === "dark" || (theme === "system" && systemDark.matches);
  root.dataset.bsTheme = dark ? "dark" : "light";
  if (accountTheme) accountTheme.setAttribute("aria-checked", dark);
  if (menu) {
    // gumb prikazuje temo, na katero lahko preklopimo
    const label = dark ? "Svetla tema" : "Temna tema";
    find(".theme span").textContent = label;
    find(".theme").setAttribute("aria-label", label);
  }
}

// ob rocni izbiri temo takoj uporabimo in shranimo za naslednji obisk
function changeTheme(theme) {
  applyTheme(theme);
  save("tema", theme);
}

// ob nalaganju uporabimo shranjeno temo ali sistemsko nastavitev
applyTheme(root.dataset.theme || "system");

// ob spremembi sistemske teme ponovno preverimo uporabnikovo izbiro
systemDark.onchange = () => applyTheme(root.dataset.theme);

// oba menija uporabljata isto nastavitev teme
function toggleTheme() {
  changeTheme(root.dataset.bsTheme === "dark" ? "light" : "dark");
}

if (menu) find(".theme").onclick = toggleTheme;
if (accountTheme) accountTheme.onclick = toggleTheme;

// obrazec je na voljo samo na straneh z gumbom za oddajo napovedi
const predict = find("#predict");
if (predict) {
  // izbrani odgovor prikazemo v oknu za potrditev in omogocimo gumb za oddajo
  document.querySelectorAll('[name="choice"]').forEach(radio => radio.onchange = () => {
    find("#answer").textContent = radio.value;
    predict.disabled = false;
  });

  // klik odpre okno za pregled napovedi brez posiljanja podatkov
  predict.onclick = () => find("dialog").showModal();
}

// ob prvem odprtju odstranimo stevec, obvestila pa ostanejo v seznamu
const alertsPanel = find("#alerts");
const alertCount = find(".alert-count");

// novo obvestilo dodamo na vrh in obnovimo stevec po branju
function addNotification(message) {
  const item = document.createElement("li");
  item.textContent = message;
  const list = alertsPanel.querySelector(".alert-list");
  list.prepend(item);
  list.scrollTop = 0;

  const bell = find(".alert-bell");
  alertCount.textContent = alertCount.isConnected ? Number(alertCount.textContent) + 1 : 1;
  bell.append(alertCount);
  bell.setAttribute("aria-label", "Obvestila, neprebrano: " + alertCount.textContent);
}

if (alertCount) {
  const bell = find(".alert-bell");
  bell.setAttribute("aria-label", "Obvestila, neprebrano: " + alertCount.textContent);

  alertsPanel.addEventListener("toggle", event => {
    if (event.newState === "open") {
      alertCount.remove();
      bell.setAttribute("aria-label", "Obvestila");
    }
  });
}


// isto pravilo velja pri registraciji in urejanju profila
function nicknameError(value) {
  if (!/^[\p{L}\p{Nd}_]+$/u.test(value)) {
    return "Uporabi samo črke, številke in podčrtaj.";
  }
  if (!/^[\p{L}\p{Nd}_]{3,20}$/u.test(value)) {
    return "Vzdevek mora imeti od 3 do 20 znakov.";
  }
  return "";
}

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
