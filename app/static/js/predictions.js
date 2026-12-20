const filters = document.querySelectorAll(".prediction-filters button");
const grid = document.querySelector(".prediction-grid");
const cards = Array.from(grid.querySelectorAll(".prediction-tile"));
const order = document.querySelector("#prediction-order");
const emptyMessage = document.querySelector("#no-predictions");

const pages = document.querySelector(".prediction-pages");
const pageSize = 8;
const filterLine = document.querySelector(".filter-line");

// crto poravnamo z levim robom in sirino izbranega gumba
function moveFilterLine() {
  const active = document.querySelector('.prediction-filters button[aria-pressed="true"]');
  filterLine.style.transform = `translateX(${active.offsetLeft}px)`;
  filterLine.style.width = `${active.offsetWidth}px`;
}

// ob nalaganju ikon se lahko spremeni sirina gumbov
const filterObserver = new ResizeObserver(moveFilterLine);

// prikazemo samo kartice iz izbrane kategorije
for (const button of filters) {
  filterObserver.observe(button);
  button.onclick = () => {
    for (const filter of filters) {
      filter.setAttribute("aria-pressed", filter === button);
    }

    moveFilterLine();
    button.scrollIntoView({ block: "nearest", inline: "nearest" });

    showPage(1);
  };
}

// najprej filtriramo in razvrstimo vse napovedi
function showPage(page) {
  const category = document.querySelector('.prediction-filters button[aria-pressed="true"]').dataset.category;
  const results = cards.filter(card => category === "Vse" || card.dataset.category === category);

  if (order.value === "oldest") {
    results.reverse();
  } else if (order.value === "popular") {
    results.sort((a, b) => Number(b.dataset.count) - Number(a.dataset.count));
  }

  // na izbrani strani prikazemo do osem kartic
  const start = (page - 1) * pageSize;
  grid.replaceChildren(...results.slice(start, start + pageSize));
  emptyMessage.hidden = results.length > 0;

  const lastPage = Math.ceil(results.length / pageSize);
  pages.replaceChildren();
  pages.hidden = lastPage <= 1;
  if (pages.hidden) return;

  addPageButton("«", "Prva stran", 1, page === 1);
  addPageButton("‹", "Prejšnja stran", page - 1, page === 1);
  for (let number = 1; number <= lastPage; number++) {
    const button = addPageButton(number, "Stran " + number, number, false);
    if (number === page) button.setAttribute("aria-current", "page");
  }
  addPageButton("›", "Naslednja stran", page + 1, page === lastPage);
  addPageButton("»", "Zadnja stran", lastPage, page === lastPage);
}

// po izbiri strani se vrnemo na naslov seznama
function addPageButton(text, label, target, disabled) {
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = text;
  button.setAttribute("aria-label", label);
  button.disabled = disabled;
  button.onclick = () => {
    showPage(target);
    const heading = document.querySelector("#napovedi");
    heading.focus({ preventScroll: true });
    heading.scrollIntoView();
  };
  pages.append(button);
  return button;
}

order.onchange = () => showPage(1);
showPage(1);
