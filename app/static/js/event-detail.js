const predictionForm = document.querySelector("#event-prediction-form");
const predictionPreview = document.querySelector("#event-prediction-preview");

const format = value => value.toLocaleString("sl-SI", { useGrouping: "always" });
const result = document.querySelector("#prediction-result");
const predictionError = document.querySelector("#prediction-error");
let submitPrediction = null;

// stanje za prikaz vedno dobimo od streznika
function updateBalance(balance) {
  const known = Number.isSafeInteger(balance);
  const text = known ? format(balance) + " TUM" : "— TUM";
  document.querySelectorAll("[data-tum]").forEach(label => {
    label.textContent = text;
  });
  predictionForm.dataset.balance = known ? balance : "";
  const stake = predictionForm.elements.stake;
  stake.max = known ? Math.min(500, Math.floor(balance / 50) * 50) : 0;
  const blocked = !known || balance < 50;
  predictionForm.querySelector("button").disabled = blocked;
  result.hidden = !blocked;
  result.textContent = !known ? "Stanje ni na voljo." : blocked ? "Za napoved potrebuješ vsaj 50 TUM." : "";
}

// povezava z api je locena od poskusnega nacina
function connectPrediction(balance, submit) {
  if (typeof submit !== "function") throw new TypeError("Manjka funkcija za oddajo napovedi.");
  submitPrediction = submit;
  updateBalance(balance);
  confirmButton.textContent = "Drži 2 s za oddajo";
  predictionPreview.querySelector(".preview-note").textContent = "Po oddaji napovedi ne moreš spremeniti.";
}

// prikazemo izbiro in vlozek
predictionForm.addEventListener("submit", event => {
  event.preventDefault();
  if (!checkDeadline() || predictionForm.hidden) return;
  const { answer, stake } = predictionForm.elements;
  const balance = Number(predictionForm.dataset.balance);
  const amount = stake.valueAsNumber;
  const remaining = balance - amount;
  if (remaining < 0) return;

  // izplacilo vkljucuje vrnjen vlozek, neto prikazuje le spremembo stanja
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

// obvestilo ustvarimo samo ob izrecni potrditvi predogleda
const notice = document.querySelector(".prediction-notice");
const noticeDuration = 3000;
let noticeTimer;

// klik odpre seznam tudi ob skriti navigaciji
function showNotice(message) {
  clearTimeout(noticeTimer);
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = message;
  button.setAttribute("aria-label", message + ". Odpri obvestila");
  button.setAttribute("aria-controls", "alerts");
  button.style.setProperty("--notice-duration", noticeDuration + "ms");
  button.onclick = () => {
    clearTimeout(noticeTimer);
    button.remove();
    document.body.classList.remove("header-hidden");
    document.querySelector(".alert-bell").focus({ preventScroll: true });
    document.querySelector("#alerts").showPopover();
  };
  notice.replaceChildren(button);
  noticeTimer = setTimeout(() => button.remove(), noticeDuration);
}

// isti cas velja za polnjenje gumba in potrditev
const confirmButton = document.querySelector("#confirm-preview");
const holdDuration = 2000;
confirmButton.style.setProperty("--hold-duration", holdDuration + "ms");
let holdTimer = null;

function cancelHold() {
  clearTimeout(holdTimer);
  holdTimer = null;
  confirmButton.classList.remove("holding");
}

function startHold() {
  if (confirmButton.disabled || holdTimer !== null || !predictionPreview.open || !checkDeadline()) return;
  confirmButton.classList.add("holding");
  holdTimer = setTimeout(confirmPrediction, holdDuration);
}

// dolg dotik na gumbu naj ne odpre menija brskalnika
confirmButton.addEventListener("touchstart", event => {
  if (event.cancelable && event.touches.length === 1) event.preventDefault();
}, { passive: false });
confirmButton.addEventListener("contextmenu", event => {
  if (event.pointerType === "touch" || holdTimer !== null) event.preventDefault();
});

// predcasna sprostitev ali premik iz gumba prekine potrditev
confirmButton.addEventListener("pointerdown", event => {
  if (event.isPrimary && event.button === 0) startHold();
});
confirmButton.addEventListener("pointermove", event => {
  if (holdTimer === null) return;
  const bounds = confirmButton.getBoundingClientRect();
  if (event.clientX < bounds.left || event.clientX > bounds.right ||
      event.clientY < bounds.top || event.clientY > bounds.bottom) cancelHold();
});
for (const type of ["pointerup", "pointerleave", "pointercancel", "blur"]) {
  confirmButton.addEventListener(type, cancelHold);
}

// s tipkovnico drzimo preslednico ali enter
confirmButton.addEventListener("keydown", event => {
  if (event.key !== " " && event.key !== "Enter") return;
  event.preventDefault();
  if (!event.repeat) startHold();
});
confirmButton.addEventListener("keyup", event => {
  if (event.key === " " || event.key === "Enter") cancelHold();
});
window.addEventListener("blur", cancelHold);
document.addEventListener("visibilitychange", cancelHold);
predictionPreview.addEventListener("close", cancelHold);
predictionPreview.addEventListener("cancel", cancelHold);

// med oddajo preprecimo ponovno potrditev in zapiranje okna
predictionPreview.addEventListener("cancel", event => {
  if (confirmButton.disabled) event.preventDefault();
});

async function confirmPrediction() {
  cancelHold();
  if (!predictionPreview.open || confirmButton.disabled || !checkDeadline()) return;
  const { answer, stake } = predictionForm.elements;
  const question = document.querySelector("#event-title").textContent;
  const payload = { answer: answer.value, stake: stake.valueAsNumber };
  const summary = payload.answer + " · " + payload.stake + " TUM";
  let message = "Poskusna napoved potrjena · " + summary;

  if (submitPrediction) {
    const cancelButton = predictionPreview.querySelector("[type=submit]");
    const label = confirmButton.textContent;
    confirmButton.disabled = cancelButton.disabled = true;
    confirmButton.textContent = "Oddajam …";
    predictionError.hidden = true;
    try {
      const response = await submitPrediction(Number(predictionForm.dataset.eventId), payload);
      if (response?.success !== true) {
        predictionError.textContent = response?.error || "Oddaja napovedi ni potrjena.";
        predictionError.hidden = false;
        return;
      }

      // tudi brez novega stanja uspesne napovedi ne posiljamo znova
      updateBalance(response.balance);
      predictionForm.hidden = true;
      result.hidden = false;
      result.textContent = "Sodeluješ · " + summary;
      if (!Number.isSafeInteger(response.balance)) result.textContent += " · Stanje ni na voljo.";
      message = "Napoved oddana · " + summary;
    } catch {
      predictionError.textContent = "Potrditve ni bilo mogoče pridobiti. Pred ponovno oddajo preveri svoje napovedi.";
      predictionError.hidden = false;
      return;
    } finally {
      confirmButton.disabled = cancelButton.disabled = false;
      confirmButton.textContent = label;
      if (!predictionError.hidden) checkDeadline();
    }
  }

  predictionPreview.close();
  addNotification(message + " — " + question);
  showNotice(message);
}
if (predictionForm.dataset.preview === "false") {
  connectPrediction(
    Number(predictionForm.dataset.balance),
    predictionRequest
  );
}