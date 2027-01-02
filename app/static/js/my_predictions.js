const myPage = document.querySelector("#moje-napovedi");
const myPreview = myPage.dataset.preview === "true";

const myTools = document.querySelector(".my-tools");
const myFilters = myTools.querySelectorAll("[data-filter]");
const mySearch = myTools.querySelector("input");
const myOrder = myTools.querySelector("select");
const myList = document.querySelector(".my-list");
const myBody = myList.querySelector("tbody");
const myPages = document.querySelector(".prediction-pages");

let myRows = Array.from(myBody.rows);

const perPage = 6;

const myStatuses = {
  open: ["clock", "Aktivna"],
  upcoming: ["calendar", "Prihodnja"],
  waiting: ["hourglass", "Čaka na izid"],
  correct: ["check", "Pravilna"],
  wrong: ["x", "Napačna"],
  cancelled: ["ban", "Razveljavljena"]
};

function normalizeQuery(text) {
  return text.trim().toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "");
}

function createPredictionRow(item) {
  const active = item.status === "pending";

  let state;

  if (active) {
    state = item.state;
  } else if (item.status === "incorrect") {
    state = "wrong";
  } else {
    state = item.status;
  }

  const [icon, status] = myStatuses[state];

  const row = document.createElement("tr");

  row.dataset.group = active ? "active" : "finished";

  const eventCell = document.createElement("td");
  const link = document.createElement("a");
  const image = document.createElement("img");
  const description = document.createElement("span");
  const question = document.createElement("b");
  const category = document.createElement("small");

  link.href = `/dogodki/${Number(item.event_id)}?nazaj=moje`;

  image.src = myList.dataset.image;
  image.alt = "";

  question.textContent = item.question;
  category.textContent = item.category;

  description.append(question, category);
  link.append(image, description);
  eventCell.append(link);

  const answerCell = document.createElement("td");
  const answer = document.createElement("b");

  answerCell.dataset.label = "Tvoja izbira";
  answer.textContent = item.answer;
  answerCell.append(answer);

  const stakeCell = document.createElement("td");

  stakeCell.dataset.label = "Vložek";
  stakeCell.textContent = `${item.stake} TUM`;

  const profitCell = document.createElement("td");

  profitCell.dataset.label = "Izid";

  if (active) {
    profitCell.textContent = "—";

  } else if (state === "cancelled") {
    profitCell.textContent = "0 TUM";

  } else {
    const profit = document.createElement("b");
    const value = Number(item.profit);

    profit.className = value > 0 ? "good" : "bad";

    profit.textContent =
      `${value >= 0 ? "+" : ""}${value} TUM`;

    profitCell.append(profit);
  }

  const statusCell = document.createElement("td");
  const statusLabel = document.createElement("span");
  const statusIcon = document.createElement("i");

  statusLabel.className = `my-status ${state}`;
  statusIcon.dataset.lucide = icon;

  statusLabel.append(
    statusIcon,
    document.createTextNode(" " + status)
  );

  statusCell.append(statusLabel);

  row.append(
    eventCell,
    answerCell,
    stakeCell,
    profitCell,
    statusCell
  );

  return row;
}

function renderHistory(page) {
  const filter = myTools.querySelector(
    '[aria-pressed="true"]'
  ).dataset.filter;

  const query = normalizeQuery(mySearch.value);

  const rows = myRows.filter(row =>
    (filter === "all" || row.dataset.group === filter) &&
    normalizeQuery(row.cells[0].textContent).includes(query)
  );

  if (myOrder.value === "oldest") {
    rows.reverse();
  }

  const last = Math.ceil(rows.length / perPage);
  const start = (page - 1) * perPage;
  const end = Math.min(start + perPage, rows.length);

  myBody.replaceChildren(...rows.slice(start, end));

  myList.hidden = rows.length === 0;

  document.querySelector("#my-no-results").hidden =
    rows.length !== 0;

  document.querySelector("#moje-napovedi footer small").textContent =
    rows.length
      ? `Prikazano: ${start + 1}–${end} od ${rows.length}`
      : "0 zadetkov";

  window.lucide?.createIcons();

  myPages.replaceChildren();
  myPages.hidden = last <= 1;

  if (myPages.hidden) return;

  function addPage(text, label, target) {
    const button = document.createElement("button");

    button.textContent = text;
    button.setAttribute("aria-label", label);

    button.disabled = target < 1 || target > last;

    if (target === page) {
      button.setAttribute("aria-current", "page");
    }

    button.onclick = () => {
      renderHistory(target);

      myTools.focus({ preventScroll: true });
      myTools.scrollIntoView({ block: "start" });
    };

    myPages.append(button);
  }

  addPage("‹", "Prejšnja stran", page - 1);

  for (let number = 1; number <= last; number++) {
    addPage(number, "Stran " + number, number);
  }

  addPage("›", "Naslednja stran", page + 1);
}

async function loadMyPredictions() {
  const loading = document.querySelector("#my-loading");
  const errorMessage = document.querySelector("#my-error");

  try {
    const stats = await getProfileStatistics();

    const active = stats.overall.pending_predictions;

    const finished =
      stats.overall.resolved_predictions +
      stats.overall.cancelled_predictions;

    const profit = stats.overall.profit;

    document.querySelector("#my-active").textContent =
      active;

    document.querySelector("#my-finished").textContent =
      finished;

    document.querySelector("#my-success").textContent =
      stats.success_percent != null
        ? stats.success_percent + " %"
        : "—";

    document.querySelector("#my-profit").textContent =
      `${profit > 0 ? "+" : ""}${profit} TUM`;

    const counts = {
      all: stats.total_predictions,
      active: active,
      finished: finished
    };

    for (const button of myFilters) {
      button.textContent =
        `${button.dataset.title} (${counts[button.dataset.filter]})`;
    }

    const hasHistory = stats.history.length > 0;

    myRows = stats.history.map(createPredictionRow);

    document.querySelector("#my-history").hidden =
      !hasHistory;

    document.querySelector("#my-no-history").hidden =
      hasHistory;

    if (hasHistory) {
      renderHistory(1);
    }

  } catch (error) {
    errorMessage.textContent =
      error.message || "Nalaganje napovedi ni uspelo.";

    errorMessage.hidden = false;

  } finally {
    loading.hidden = true;
  }
}

for (const button of myFilters) {
  button.onclick = () => {
    for (const option of myFilters) {
      option.setAttribute(
        "aria-pressed",
        option === button
      );
    }

    renderHistory(1);
  };
}

mySearch.oninput = myOrder.onchange = () => renderHistory(1);

if (myPreview) {
  if (myRows.length > 0) {
    renderHistory(1);
  }
} else {
  loadMyPredictions();
}