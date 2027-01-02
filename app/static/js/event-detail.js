const eventPage = document.querySelector(".event-detail");
const eventPreview = eventPage.dataset.preview === "true";
const eventGuest = eventPage.dataset.guest === "true";
const eventAdmin = eventPage.dataset.admin === "true";
const eventId = Number(eventPage.dataset.eventId);

const predictionForm = document.querySelector("#event-prediction-form");
const predictionPreview = document.querySelector("#event-prediction-preview");
const result = document.querySelector("#prediction-result");
const predictionError = document.querySelector("#prediction-error");
const confirmButton = document.querySelector("#confirm-preview");
const notice = document.querySelector(".prediction-notice");

const format = value => value.toLocaleString("sl-SI", {
  useGrouping: "always"
});

const eventLabels = {
  open: "Odprto za napovedi",
  upcoming: "Prihodnji teden",
  waiting: "Čaka na izid",
  resolved: "Izid objavljen",
  cancelled: "Razveljavljeno"
};

let submitPrediction = null;
let noticeTimer;
let holdTimer = null;

const noticeDuration = 3000;
const holdDuration = 2000;

function formatEventDate(value) {
  const date = new Date(value);

  const day = date.toLocaleDateString("sl-SI", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    timeZone: "Europe/Ljubljana"
  });

  const time = date.toLocaleTimeString("sl-SI", {
    hour: "2-digit",
    minute: "2-digit",
    timeZone: "Europe/Ljubljana"
  });

  return day + " ob " + time;
}

function renderEvent(event) {
  document.querySelector("#event-category").textContent =
    event.category_name;

  document.querySelector("#event-title").textContent =
    event.question;

  document.querySelector("#event-count").textContent =
    event.count + " udeležencev";

  document.querySelector("#event-criterion").textContent =
    event.criterion;

  const status = document.querySelector(".event-status");

  status.className = "event-status event-status--" + event.state;
  status.textContent = eventLabels[event.state];

  const deadline = document.querySelector("[data-deadline]");

  deadline.dateTime = event.deadline;
  deadline.textContent = formatEventDate(event.deadline);

  const start = document.querySelector("#event-start");

  start.dateTime = event.starts_at;
  start.textContent = formatEventDate(event.starts_at);

  if (eventAdmin) {
    renderAdminEvent(event);
  } else {
    renderCommunity(event);
    renderPrediction(event);

    if (event.state === "open") {
      initDeadline(event.deadline);
    }
  }

  document.querySelector("#event-header").hidden = false;
  document.querySelector("#event-content").hidden = false;

  if (window.lucide) {
    lucide.createIcons();
  }
}

function renderAdminEvent(event) {
  const message = document.querySelector("#event-admin-message");
  const action = document.querySelector("#event-admin-action");
  const cancel = document.querySelector("#event-admin-cancel");

  message.hidden = true;
  action.hidden = true;
  cancel.hidden = true;

  if (event.state === "cancelled") {
    message.textContent = "Dogodek je razveljavljen.";
    message.hidden = false;
    return;
  }

  if (event.result) {
    message.textContent =
      "Izid: " + event.result + " · " + (event.result_source || "");

    message.hidden = false;
    action.textContent = "Popravi izid";

  } else if (event.state === "waiting") {
    message.textContent =
      "Rok je potekel. Za objavo izida dodaj vir ali pojasnilo.";

    message.hidden = false;
    action.textContent = "Vnesi izid";

  } else {
    action.textContent = "Uredi dogodek";

    if (event.count > 0) {
      message.textContent =
        "Po prvi napovedi so vprašanje, rok in začetek zaklenjeni.";

      message.hidden = false;
    }
  }

  action.hidden = false;

  cancel.hidden = event.status !== "open" || Boolean(event.result);
}

function renderCommunity(event) {
  const communityResults = document.querySelector("#community-results");
  const communityEmpty = document.querySelector("#community-empty");

  const hasPredictions = event.yes_percent !== null &&
                         event.yes_percent !== undefined;

  communityResults.hidden = !hasPredictions;
  communityEmpty.hidden = hasPredictions;

  if (hasPredictions) {
    const yes = Number(event.yes_percent);

    document.querySelector("#event-yes").textContent = yes + " %";

    document.querySelector("#event-no").textContent =
      (100 - yes) + " %";

    document.querySelector("#event-bar").style.width = yes + "%";
  }
}

function renderPrediction(event) {
  const heading = document.querySelector("#event-prediction-heading");
  const existing = document.querySelector("#event-existing-prediction");
  const message = document.querySelector("#event-state-message");
  const source = document.querySelector("#event-result-source");
  const joined = document.querySelector("#event-joined");

  const prediction = event.my_prediction;

  heading.textContent = event.state === "open"
    ? "Tvoja napoved"
    : "Stanje dogodka";

  existing.hidden = !prediction || eventGuest;
  message.hidden = true;
  source.hidden = true;
  joined.hidden = true;

  if (prediction && !eventGuest) {
    document.querySelector("#existing-answer").textContent =
      prediction.answer;

    document.querySelector("#existing-stake").textContent =
      format(prediction.stake) + " TUM";
  }

  if (predictionForm) {
    predictionForm.hidden = true;
    result.hidden = true;

    predictionPreview.querySelector(".preview-question").textContent =
      event.question;
  }

  if (eventGuest) {
    document.querySelector("#event-login-message").hidden = true;
    document.querySelector("#event-login-button").hidden = true;
  }

  if (event.state === "cancelled") {
    message.textContent =
      "Dogodek je razveljavljen. Oddaja napovedi ni mogoča.";

  } else if (event.state === "resolved") {
    message.textContent = "Izid: ";

    const answer = document.createElement("strong");
    answer.textContent = event.result;
    message.append(answer);

    if (event.result_source) {
      source.textContent = event.result_source;
      source.hidden = false;
    }

  } else if (event.state === "upcoming") {
    message.textContent =
      "Napoved lahko oddaš v tednu, v katerem poteče rok. Preveri znova v ponedeljek.";

  } else if (event.state === "waiting") {
    message.textContent =
      "Rok za napoved je potekel. Čaka na izid.";

  } else if (event.state === "open") {

    if (prediction && !eventGuest) {
      joined.hidden = false;

    } else if (eventGuest) {
      document.querySelector("#event-login-message").hidden = false;
      document.querySelector("#event-login-button").hidden = false;

    } else if (predictionForm) {
      predictionForm.hidden = false;
      connectPrediction(event.balance, predictionRequest);
    }

    return;
  }

  message.hidden = false;
}

async function loadEvent() {
  const loading = document.querySelector("#event-loading");
  const error = document.querySelector("#event-load-error");

  try {
    const event = await getEventDetails(eventId);

    renderEvent(event);

  } catch {
    error.textContent = "Podatkov dogodka ni bilo mogoče pridobiti.";
    error.hidden = false;

  } finally {
    loading.hidden = true;
  }
}

function updateBalance(balance) {
  const known = Number.isSafeInteger(balance);

  const text = known
    ? format(balance) + " TUM"
    : "— TUM";

  document.querySelectorAll("[data-tum]").forEach(label => {
    label.textContent = text;
  });

  predictionForm.dataset.balance = known ? balance : "";

  const stake = predictionForm.elements.stake;

  stake.max = known
    ? Math.min(500, Math.floor(balance / 50) * 50)
    : 0;

  const blocked = !known || balance < 50;

  predictionForm.querySelector("button").disabled = blocked;

  result.hidden = !blocked;

  result.textContent = !known
    ? "Stanje ni na voljo."
    : blocked
      ? "Za napoved potrebuješ vsaj 50 TUM."
      : "";
}

function connectPrediction(balance, submit) {
  if (typeof submit !== "function") {
    throw new TypeError("Manjka funkcija za oddajo napovedi.");
  }

  submitPrediction = submit;

  updateBalance(balance);

  confirmButton.textContent = "Drži 2 s za oddajo";

  predictionPreview.querySelector(".preview-note").textContent =
    "Po oddaji napovedi ne moreš spremeniti.";
}

function showNotice(message) {
  clearTimeout(noticeTimer);

  const button = document.createElement("button");

  button.type = "button";
  button.textContent = message;

  button.setAttribute(
    "aria-label",
    message + ". Odpri obvestila"
  );

  button.setAttribute("aria-controls", "alerts");

  button.style.setProperty(
    "--notice-duration",
    noticeDuration + "ms"
  );

  button.onclick = () => {
    clearTimeout(noticeTimer);

    button.remove();

    document.body.classList.remove("header-hidden");

    document.querySelector(".alert-bell")?.focus({
      preventScroll: true
    });

    document.querySelector("#alerts")?.showPopover();
  };

  notice.replaceChildren(button);

  noticeTimer = setTimeout(
    () => button.remove(),
    noticeDuration
  );
}

function cancelHold() {
  clearTimeout(holdTimer);

  holdTimer = null;

  confirmButton.classList.remove("holding");
}

function startHold() {
  if (
    confirmButton.disabled ||
    holdTimer !== null ||
    !predictionPreview.open ||
    !checkDeadline()
  ) {
    return;
  }

  confirmButton.classList.add("holding");

  holdTimer = setTimeout(
    confirmPrediction,
    holdDuration
  );
}

async function confirmPrediction() {
  cancelHold();

  if (
    !predictionPreview.open ||
    confirmButton.disabled ||
    !checkDeadline()
  ) {
    return;
  }

  const { answer, stake } = predictionForm.elements;

  const question = document.querySelector("#event-title").textContent;

  const payload = {
    answer: answer.value,
    stake: stake.valueAsNumber
  };

  const summary = payload.answer + " · " + payload.stake + " TUM";

  let message = "Poskusna napoved potrjena · " + summary;

  if (submitPrediction) {
    const cancelButton = predictionPreview.querySelector("[type=submit]");
    const label = confirmButton.textContent;

    confirmButton.disabled = cancelButton.disabled = true;

    confirmButton.textContent = "Oddajam …";
    predictionError.hidden = true;

    try {
      const response = await submitPrediction(
        Number(predictionForm.dataset.eventId),
        payload
      );

      if (response?.success !== true) {
        predictionError.textContent =
          response?.error || "Oddaja napovedi ni potrjena.";

        predictionError.hidden = false;

        return;
      }

      updateBalance(response.balance);

      predictionForm.hidden = true;
      result.hidden = false;

      result.textContent = "Sodeluješ · " + summary;

      if (!Number.isSafeInteger(response.balance)) {
        result.textContent += " · Stanje ni na voljo.";
      }

      message = "Napoved oddana · " + summary;

    } catch {
      predictionError.textContent =
        "Potrditve ni bilo mogoče pridobiti. Pred ponovno oddajo preveri svoje napovedi.";

      predictionError.hidden = false;

      return;

    } finally {
      confirmButton.disabled = cancelButton.disabled = false;
      confirmButton.textContent = label;

      if (!predictionError.hidden) {
        checkDeadline();
      }
    }
  }

  predictionPreview.close();

  if (typeof addNotification === "function") {
    addNotification(message + " — " + question);
  }

  showNotice(message);

  if (submitPrediction) {
    await loadEvent();
  }
}

function initPredictionForm() {
  if (!predictionForm || !predictionPreview) {
    return;
  }

  predictionForm.addEventListener("submit", event => {
    event.preventDefault();

    if (!checkDeadline() || predictionForm.hidden) {
      return;
    }

    const { answer, stake } = predictionForm.elements;

    const balance = Number(predictionForm.dataset.balance);
    const amount = stake.valueAsNumber;
    const remaining = balance - amount;

    if (
      !Number.isSafeInteger(balance) ||
      !Number.isSafeInteger(amount) ||
      amount < 50 ||
      amount > 500 ||
      amount % 50 !== 0 ||
      remaining < 0 ||
      !["DA", "NE"].includes(answer.value)
    ) {
      return;
    }

    const values = {
      choice: answer.value,
      opposite: answer.value === "DA" ? "NE" : "DA",
      stake: format(amount) + " TUM",
      remaining: format(remaining) + " TUM",
      payout: format(2 * amount),
      gain: "+" + format(amount),
      total: format(balance + amount),
      loss: "−" + format(amount),
      left: format(remaining)
    };

    predictionPreview.querySelectorAll("[data-preview]").forEach(field => {
      field.textContent = values[field.dataset.preview];
    });

    predictionError.hidden = true;

    predictionPreview.showModal();
  });

  confirmButton.style.setProperty(
    "--hold-duration",
    holdDuration + "ms"
  );

  confirmButton.addEventListener("touchstart", event => {
    if (event.cancelable && event.touches.length === 1) {
      event.preventDefault();
    }
  }, { passive: false });

  confirmButton.addEventListener("contextmenu", event => {
    if (event.pointerType === "touch" || holdTimer !== null) {
      event.preventDefault();
    }
  });

  confirmButton.addEventListener("pointerdown", event => {
    if (event.isPrimary && event.button === 0) {
      startHold();
    }
  });

  confirmButton.addEventListener("pointermove", event => {
    if (holdTimer === null) {
      return;
    }

    const bounds = confirmButton.getBoundingClientRect();

    if (
      event.clientX < bounds.left ||
      event.clientX > bounds.right ||
      event.clientY < bounds.top ||
      event.clientY > bounds.bottom
    ) {
      cancelHold();
    }
  });

  for (const type of [
    "pointerup",
    "pointerleave",
    "pointercancel",
    "blur"
  ]) {
    confirmButton.addEventListener(type, cancelHold);
  }

  confirmButton.addEventListener("keydown", event => {
    if (event.key !== " " && event.key !== "Enter") {
      return;
    }

    event.preventDefault();

    if (!event.repeat) {
      startHold();
    }
  });

  confirmButton.addEventListener("keyup", event => {
    if (event.key === " " || event.key === "Enter") {
      cancelHold();
    }
  });

  window.addEventListener("blur", cancelHold);

  document.addEventListener("visibilitychange", cancelHold);

  predictionPreview.addEventListener("close", cancelHold);
  predictionPreview.addEventListener("cancel", cancelHold);

  predictionPreview.addEventListener("cancel", event => {
    if (confirmButton.disabled) {
      event.preventDefault();
    }
  });
}

initPredictionForm();

if (eventPreview) {
  const status = document.querySelector(".event-status");

  if (status.classList.contains("event-status--open")) {
    initDeadline(
      document.querySelector("[data-deadline]").dateTime
    );
  }

} else {
  loadEvent();
}