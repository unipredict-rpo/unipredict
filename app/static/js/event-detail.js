const predictionForm = document.querySelector("#event-prediction-form");
const predictionPreview = document.querySelector("#event-prediction-preview");

// prikazemo izbiro in vlozek
predictionForm.addEventListener("submit", event => {
  event.preventDefault();
  const { answer, stake } = predictionForm.elements;
  predictionPreview.querySelector("#prediction-preview-summary").textContent =
    "Tvoja izbira: " + answer.value + " · " + stake.value + " TUM";
  const remaining = Number(predictionForm.dataset.balance) - stake.valueAsNumber;
  predictionPreview.querySelector("#prediction-preview-balance").textContent =
    "Preostale točke: " + remaining.toLocaleString("sl-SI") + " TUM";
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


document.querySelector("#confirm-preview").addEventListener("click", () => {
  const { answer, stake } = predictionForm.elements;
  const question = document.querySelector("#event-title").textContent;
  const message = "Poskusna napoved potrjena · " + answer.value + " · " + stake.value + " TUM";
  predictionPreview.close();
  addNotification(message + " — " + question);
  showNotice(message);
});
