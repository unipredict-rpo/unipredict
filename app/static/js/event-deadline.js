let eventDeadline = null;
let deadlineTimer;

function initDeadline(deadline) {
  eventDeadline = Date.parse(deadline);

  return checkDeadline();
}

function checkDeadline() {
  clearTimeout(deadlineTimer);

  if (!Number.isFinite(eventDeadline)) {
    return false;
  }

  const remaining = eventDeadline - Date.now();

  if (remaining > 0) {
    deadlineTimer = setTimeout(
      checkDeadline,
      Math.min(remaining, 86400000)
    );

    return true;
  }

  const status = document.querySelector(".event-status");

  if (!status.classList.contains("event-status--open")) {
    return false;
  }

  status.classList.replace(
    "event-status--open",
    "event-status--waiting"
  );

  status.textContent = "Čaka na izid";

  const heading = document.querySelector(
    "#event-prediction-heading"
  );

  if (heading) {
    heading.textContent = "Stanje dogodka";
  }

  const message = document.querySelector("#deadline-message");

  if (message) {
    message.hidden = false;
  }

  const joined = document.querySelector("#event-joined");

  if (joined) {
    joined.hidden = true;
  }

  document.querySelectorAll("[data-until-deadline]").forEach(element => {
    element.hidden = true;
  });

  const dialog = document.querySelector(
    "#event-prediction-preview"
  );

  if (
    dialog?.open &&
    !dialog.querySelector("#confirm-preview").disabled
  ) {
    dialog.close();
  }

  return false;
}

window.addEventListener("pageshow", checkDeadline);

document.addEventListener(
  "visibilitychange",
  checkDeadline
);