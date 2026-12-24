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
let noticeTimer;
document.querySelector("#confirm-preview").addEventListener("click", () => {
  const { answer, stake } = predictionForm.elements;
  const question = document.querySelector("#event-title").textContent;
  const message = "Poskusna napoved potrjena · " + answer.value + " · " + stake.value + " TUM";
  predictionPreview.close();
  addNotification(message + " — " + question);
  notice.textContent = message;
  clearTimeout(noticeTimer);
  noticeTimer = setTimeout(() => { notice.textContent = ""; }, 4000);
});
