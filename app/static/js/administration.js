// spremembe testnih dogodkov ostanejo samo na odprti strani
const adminEvents = JSON.parse(document.querySelector("#admin-data").textContent);
const adminList = document.querySelector("#admin-events");
const adminFilters = document.querySelectorAll(".admin-tools [data-filter]");
const adminSearch = document.querySelector("#event-search");
const adminMessage = document.querySelector("#admin-message");
const adminDialog = document.querySelector("#admin-dialog");
const adminForm = adminDialog.querySelector("form");
const fields = adminForm.elements;
const actionError = document.querySelector("#action-error");
const states = { open: "Odprt", waiting: "Čaka na izid", resolved: "Zaključen", cancelled: "Razveljavljen" };
const actions = {
  create: "Nov dogodek", edit: "Uredi", result: "Vnesi izid",
  correct: "Popravi izid", cancel: "Razveljavi", remove: "Izbriši"
};
let nextDeadline;
let activeFilter = "all";
let selectedEvent;
let activeAction;

function adminState(item) {
  if (item.cancelled) return "cancelled";
  if (item.result) return "resolved";
  return Date.parse(item.deadline) <= Date.now() ? "waiting" : "open";
}

function allowedActions(item) {
  const state = adminState(item);
  if (state === "cancelled") return [];
  if (state === "resolved") return ["correct"];
  const options = [state === "waiting" ? "result" : "edit", "cancel"];
  if (!item.count) options.push("remove");
  return options;
}

function renderAdminEvents() {
  clearTimeout(nextDeadline);
  const now = Date.now();
  const deadlines = adminEvents.filter(item => adminState(item) === "open").map(item => Date.parse(item.deadline));
  if (deadlines.length) {
    nextDeadline = setTimeout(renderAdminEvents, Math.min(Math.min(...deadlines) - now + 1, 86400000));
  }
  const query = adminSearch.value.toLowerCase().trim();
  const counts = { all: 0, open: 0, waiting: 0, resolved: 0, cancelled: 0 };
  adminList.replaceChildren();
  for (const item of adminEvents) {
    if (!(item.question + " " + item.category).toLowerCase().includes(query)) continue;
    const state = adminState(item);
    counts.all++;
    counts[state]++;
    if (activeFilter !== "all" && state !== activeFilter) continue;

    const row = document.querySelector("#event-row").content.firstElementChild.cloneNode(true);
    row.querySelector("h2").textContent = item.question;
    row.querySelector(".admin-category").textContent = item.category;
    row.querySelector(".admin-count").textContent = item.count;
    const time = row.querySelector("time");
    time.dateTime = item.deadline;
    time.textContent = new Date(item.deadline).toLocaleString("sl-SI", { dateStyle: "medium", timeStyle: "short" });
    const status = row.querySelector(".event-status");
    status.classList.add("event-status--" + state);
    status.textContent = item.result ? "Izid: " + item.result : states[state];
    for (const action of allowedActions(item)) {
      const button = document.createElement("button");
      button.dataset.action = action;
      button.textContent = actions[action];
      button.setAttribute("aria-label", actions[action] + " – " + item.question);
      button.onclick = () => openAdminDialog(action, item);
      row.querySelector(".admin-actions").append(button);
    }
    adminList.append(row);
  }
  for (const filter of adminFilters) {
    filter.setAttribute("aria-pressed", filter.dataset.filter === activeFilter);
    filter.querySelector("span").textContent = counts[filter.dataset.filter];
  }
  document.querySelector("#admin-empty").hidden = Boolean(adminList.childElementCount);
}

// datetime-local prikazuje cas brskalnika, podatki dogodka so v UTC
function localDateValue(iso) {
  const date = new Date(iso);
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
}

function openAdminDialog(action, item) {
  if (item && !allowedActions(item).includes(action)) {
    renderAdminEvents();
    adminMessage.textContent = "Stanje dogodka se je spremenilo. Ponovno izberi dejanje.";
    return;
  }
  activeAction = action;
  selectedEvent = item;
  adminForm.reset();
  actionError.textContent = adminMessage.textContent = "";
  const editing = action === "create" || action === "edit";
  const result = action === "result" || action === "correct";
  const eventFields = document.querySelector("#event-fields");
  const resultFields = document.querySelector("#result-fields");
  eventFields.hidden = eventFields.disabled = !editing;
  resultFields.hidden = resultFields.disabled = !result;
  document.querySelector("#action-title").textContent = action === "edit" ? "Uredi dogodek" : actions[action];
  document.querySelector("#action-question").textContent = editing ? "" : item.question;
  if (editing) {
    const locked = Boolean(item?.count);
    for (const name of ["question", "category", "criterion"]) fields[name].value = item?.[name] ?? "";
    fields.question.disabled = locked;
    for (const name of ["deadline", "starts_at"]) {
      fields[name].disabled = locked;
      fields[name].value = item ? localDateValue(item[name]) : "";
    }
    document.querySelector("#date-note").textContent = locked
      ? "Po prvi napovedi so vprašanje, rok in začetek zaklenjeni."
      : "Časovni pas: " + Intl.DateTimeFormat().resolvedOptions().timeZone;
  }
  if (result) {
    document.querySelector("#result-criterion").textContent = item.criterion;
    fields.result.value = item.result || "";
    fields.result_source.value = item.result_source || "";
  }
  const warnings = {
    cancel: "Dogodek bo razveljavljen. Vložki se vrnejo študentom.",
    remove: "Dogodek nima napovedi. Izbrisa ni mogoče razveljaviti.",
    correct: "Popravek izida vpliva na točke in obe lestvici."
  };
  document.querySelector("#admin-warning").textContent = warnings[action] || "";
  const submit = adminForm.querySelector("[type=submit]");
  submit.classList.toggle("destructive", action === "cancel" || action === "remove");
  submit.textContent = editing ? "Shrani dogodek" : result ? "Shrani izid" : actions[action] + " dogodek";
  adminDialog.showModal();
}

function saveDemoAction(action, item) {
  if (item && !allowedActions(item).includes(action)) {
    throw new Error("Stanje dogodka se je spremenilo. Zapri okno in poskusi znova.");
  }
  if (action === "remove") {
    adminEvents.splice(adminEvents.indexOf(item), 1);
  } else if (action === "cancel") {
    item.cancelled = true;
  } else if (action === "result" || action === "correct") {
    const source = fields.result_source.value.trim();
    if (!source) throw new Error("Dodaj vir ali kratko pojasnilo.");
    item.result = fields.result.value;
    item.result_source = source;
  } else {
    const data = { category: fields.category.value, criterion: fields.criterion.value.trim() };
    if (!data.criterion) throw new Error("Vnesi kriterij za izid.");
    if (!item?.count) {
      data.question = fields.question.value.trim();
      if (!data.question) throw new Error("Vnesi vprašanje.");
      const deadline = new Date(fields.deadline.value);
      const start = new Date(fields.starts_at.value);
      if (deadline <= Date.now()) throw new Error("Rok mora biti v prihodnosti.");
      if (deadline > start) throw new Error("Rok ne sme biti po začetku dogodka.");
      data.deadline = deadline.toISOString();
      data.starts_at = start.toISOString();
    }
    if (item) Object.assign(item, data);
    else adminEvents.unshift({ ...data, count: 0 });
  }
}

adminForm.onsubmit = event => {
  event.preventDefault();
  try {
    saveDemoAction(activeAction, selectedEvent);
  } catch (error) {
    actionError.textContent = error.message;
    return;
  }
  adminDialog.close();
  if (activeAction === "create") {
    activeFilter = "all";
    adminSearch.value = "";
  }
  renderAdminEvents();
  const messages = {
    create: "Dogodek dodan.", edit: "Spremembe shranjene.", result: "Izid objavljen.",
    correct: "Izid popravljen.", cancel: "Dogodek razveljavljen.", remove: "Dogodek izbrisan."
  };
  adminMessage.textContent = "Testni prikaz · " + messages[activeAction];
};


for (const button of adminDialog.querySelectorAll("[data-close]")) button.onclick = () => adminDialog.close();
for (const filter of adminFilters) filter.onclick = () => {
  activeFilter = filter.dataset.filter;
  renderAdminEvents();
};
adminSearch.oninput = renderAdminEvents;
document.querySelector("#new-event").onclick = () => openAdminDialog("create");
renderAdminEvents();

// povezava s strani posameznega dogodka
const adminParams = new URLSearchParams(location.search);
const entry = adminEvents.find(item => String(item.id) === adminParams.get("event"));
if (entry && !entry.cancelled) {
  openAdminDialog(adminParams.get("action") === "cancel" ? "cancel" : allowedActions(entry)[0], entry);
  history.replaceState(null, "", location.pathname);
}
