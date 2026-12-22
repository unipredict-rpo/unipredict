const filters = document.querySelectorAll(".prediction-filters button");
const grid = document.querySelector(".prediction-grid");
const cards = Array.from(grid.querySelectorAll(".prediction-tile"));
const order = document.querySelector("#prediction-order");
const emptyMessage = document.querySelector("#no-predictions");

const pages = document.querySelector(".prediction-pages");
const pageSize = 8;
const filterLine = document.querySelector(".filter-line");

const searchBox = document.querySelector(".prediction-search");
const searchInput = document.querySelector("#search-query");
const openSearch = document.querySelector("#open-search");
const closeSearch = document.querySelector("#close-search");

const activeSearch = document.querySelector(".active-search");
const heading = document.querySelector("#napovedi");

// prikazemo zacetek rezultatov tudi pri uporabi tipkovnice
function scrollToResults() {
  const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;
  heading.scrollIntoView({ behavior: reducedMotion ? "instant" : "smooth" });
}

// ob kliku na lupo odpremo iskanje in prikazemo seznam napovedi
openSearch.onclick = () => {
  searchBox.classList.add("open");
  openSearch.setAttribute("aria-expanded", "true");
  searchInput.disabled = false;
  closeSearch.hidden = false;
  searchInput.focus({ preventScroll: true });
  searchInput.select();
  activeSearch.hidden = true;
  scrollToResults();
};

// skrijemo polje brez brisanja besedila ali spremembe rezultatov
function hideSearch() {
  const query = searchInput.value.trim();
  activeSearch.querySelector("strong").textContent = query;
  activeSearch.hidden = !query;
  searchInput.disabled = true;
  closeSearch.hidden = true;
  searchBox.classList.remove("open");
  openSearch.setAttribute("aria-expanded", "false");
}

// klik zunaj iskalnika ne preusmeri fokusa nazaj na lupo
document.addEventListener("click", event => {
  if (searchBox.classList.contains("open") && !searchBox.contains(event.target)) {
    hideSearch();
  }
});

// z gumbom za zapiranje pocistimo tudi iskanje
closeSearch.onclick = () => {
  searchInput.value = "";
  hideSearch();
  openSearch.focus({ preventScroll: true });
  showPage(1);
};

activeSearch.querySelector("button").onclick = () => {
  searchInput.value = "";
  activeSearch.hidden = true;
  showPage(1);
  heading.focus({ preventScroll: true });
};

// enter potrdi iskanje in zapre tipkovnico na telefonu
searchBox.onkeydown = event => {
  if (event.isComposing) return;
  if (event.key === "Escape") closeSearch.click();
  if (event.key === "Enter" && event.target === searchInput) {
    event.preventDefault();
    showPage(1);
    hideSearch();
    heading.focus({ preventScroll: true });
    scrollToResults();
  }
};

searchInput.oninput = () => showPage(1);

// za primerjavo odstranimo sumnike in velike crke
function searchText(text) {
  return text.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
}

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
  const query = searchText(searchInput.value.trim());
  const results = cards.filter(card => {
    const matchesCategory = category === "Vse" || card.dataset.category === category;
    const question = card.querySelector("h3").textContent.trim();
    return matchesCategory && searchText(question + " " + card.dataset.category).includes(query);
  });

  if (order.value === "oldest") {
    results.reverse();
  } else if (order.value === "popular") {
    results.sort((a, b) => Number(b.dataset.count) - Number(a.dataset.count));
  }

  // na izbrani strani prikazemo do osem kartic
  const start = (page - 1) * pageSize;
  grid.replaceChildren(...results.slice(start, start + pageSize));
  emptyMessage.textContent = query ? "Ni zadetkov za to iskanje." : "V tej kategoriji še ni napovedi.";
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
    heading.focus({ preventScroll: true });
    heading.scrollIntoView();
  };
  pages.append(button);
  return button;
}

order.onchange = () => showPage(1);
showPage(1);

// iskanje iz profila odpremo na seznamu napovedi
if (location.hash === "#iskanje") openSearch.click();
