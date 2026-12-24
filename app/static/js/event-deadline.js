// rok je zapisan s casovnim pasom, zato ga primerjamo v milisekundah
const eventDeadline = Date.parse(document.querySelector(".event-facts time").dateTime);
let deadlineTimer;

function checkDeadline() {
  clearTimeout(deadlineTimer);
  const remaining = eventDeadline - Date.now();
  if (remaining > 0) {
    // dolge roke preverjamo po delih zaradi omejitve casovnika
    deadlineTimer = setTimeout(checkDeadline, Math.min(remaining, 86400000));
    return true;
  }

  const status = document.querySelector(".event-status");
  status.classList.replace("event-status--open", "event-status--waiting");
  status.textContent = "Čaka na izid";
  document.querySelector(".event-prediction h3").textContent = "Stanje dogodka";
  document.querySelector("#deadline-message").hidden = false;
  document.querySelectorAll("[data-until-deadline]").forEach(element => {
    element.hidden = true;
  });

  // ze poslano napoved zakljucimo sele po odgovoru streznika
  const dialog = document.querySelector("#event-prediction-preview");
  if (dialog?.open && !dialog.querySelector("#confirm-preview").disabled) dialog.close();
  return false;
}

checkDeadline();
window.addEventListener("pageshow", checkDeadline);
document.addEventListener("visibilitychange", checkDeadline);
