const predictionForm = document.querySelector("#event-prediction-form");
const predictionPreview = document.querySelector("#event-prediction-preview");

// prikazemo izbiro in vlozek
predictionForm.addEventListener("submit", event => {
  event.preventDefault();
  const { answer, stake } = predictionForm.elements;
  const balance = Number(predictionForm.dataset.balance);
  const amount = stake.valueAsNumber;
  const remaining = balance - amount;
  const format = value => value.toLocaleString("sl-SI", { useGrouping: "always" });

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
  if (holdTimer !== null || !predictionPreview.open) return;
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

function confirmPrediction() {
  cancelHold();
  if (!predictionPreview.open) return;
  const { answer, stake } = predictionForm.elements;
  const question = document.querySelector("#event-title").textContent;
  const message = "Poskusna napoved potrjena · " + answer.value + " · " + stake.value + " TUM";
  predictionPreview.close();
  addNotification(message + " — " + question);
  showNotice(message);
}
