const myTools = document.querySelector(".my-tools");
const myFilters = myTools.querySelectorAll("[data-filter]");
const mySearch = myTools.querySelector("input");
const myOrder = myTools.querySelector("select");
const myList = document.querySelector(".my-list");
const myBody = myList.querySelector("tbody");
const myRows = Array.from(myBody.rows);
const myPages = document.querySelector(".prediction-pages");
const perPage = 6;

function normalizeQuery(text) {
  return text.trim().toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
}

function renderHistory(page) {
  const filter = myTools.querySelector('[aria-pressed="true"]').dataset.filter;
  const query = normalizeQuery(mySearch.value);
  const rows = myRows.filter(row =>
    (filter === "all" || row.dataset.group === filter) &&
    normalizeQuery(row.cells[0].textContent).includes(query)
  );
  // seznam je ze urejen od najnovejse oddaje
  if (myOrder.value === "oldest") rows.reverse();
  const last = Math.ceil(rows.length / perPage);
  const start = (page - 1) * perPage;
  const end = Math.min(start + perPage, rows.length);
  myBody.replaceChildren(...rows.slice(start, end));
  myList.hidden = rows.length === 0;
  document.querySelector(".my-empty").hidden = !myList.hidden;
  document.querySelector("#moje-napovedi footer small").textContent =
    rows.length ? `Prikazano: ${start + 1}–${end} od ${rows.length}` : "0 zadetkov";

  myPages.replaceChildren();
  myPages.hidden = last <= 1;
  if (myPages.hidden) return;
  function addPage(text, label, target) {
    const button = document.createElement("button");
    button.textContent = text;
    button.setAttribute("aria-label", label);
    button.disabled = target < 1 || target > last;
    if (target === page) button.setAttribute("aria-current", "page");
    button.onclick = () => {
      renderHistory(target);
      myTools.focus({ preventScroll: true });
      myTools.scrollIntoView({ block: "start" });
    };
    myPages.append(button);
  }
  addPage("‹", "Prejšnja stran", page - 1);
  for (let number = 1; number <= last; number++) addPage(number, "Stran " + number, number);
  addPage("›", "Naslednja stran", page + 1);
}

for (const button of myFilters) {
  button.onclick = () => {
    for (const option of myFilters) option.setAttribute("aria-pressed", option === button);
    renderHistory(1);
  };
}
mySearch.oninput = myOrder.onchange = () => renderHistory(1);
renderHistory(1);
