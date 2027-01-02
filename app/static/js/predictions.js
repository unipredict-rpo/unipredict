const predictionsSection = document.querySelector(".predictions");
const predictionsPreview = predictionsSection.dataset.preview === "true";

const filters = document.querySelectorAll(".prediction-filters button");
const grid = document.querySelector(".prediction-grid");

let cards = Array.from(grid.querySelectorAll(".prediction-tile"));
let eventsLoaded = predictionsPreview;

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

function formatEventDate(value) {
  return new Date(value).toLocaleDateString("sl-SI", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    timeZone: "Europe/Ljubljana"
  });
}

function createEventIcon(name) {
  const icon = document.createElement("i");
  icon.dataset.lucide = name;

  return icon;
}

function renderFeaturedEvent(event) {
  const featured = document.querySelector("#featured-event");

  if (!event) {
    featured.hidden = true;
    return;
  }

  document.querySelector("#featured-photo-title").textContent =
    event.category_name;

  document.querySelector("#featured-start").textContent =
    formatEventDate(event.starts_at);

  document.querySelector("#featured-category").textContent =
    event.category_name;

  document.querySelector("#question").textContent =
    event.question;

  document.querySelector("#featured-criterion").textContent =
    event.criterion;

  document.querySelector("#featured-count").textContent =
    `${event.count} udeležencev`;

  document.querySelector("#featured-deadline").dateTime =
    event.deadline;

  document.querySelector("#featured-deadline-text").textContent =
    formatEventDate(event.deadline);

  document.querySelector("#featured-link").href =
    `/dogodki/${Number(event.id)}`;

  document.querySelector("#featured-joined").hidden =
    !event.my_prediction;

  featured.hidden = false;
}

function createEventCard(event) {
  const card = document.createElement("article");

  card.className = "prediction-tile";
  card.dataset.category = event.category_name;
  card.dataset.count = event.count;

  const image = document.createElement("img");

  image.src = predictionsSection.dataset.image;
  image.alt = "";

  const content = document.createElement("div");

  const tileHeading = document.createElement("div");
  tileHeading.className = "tile-heading";

  const category = document.createElement("strong");

  category.className = "tile-category";
  category.textContent = event.category_name;

  tileHeading.append(category);

  if (event.state === "upcoming") {
    const upcoming = document.createElement("strong");

    upcoming.className = "tile-joined";
    upcoming.textContent = "Prihodnji teden";

    tileHeading.append(upcoming);

  } else if (event.my_prediction) {
    const joined = document.createElement("strong");

    joined.className = "tile-joined";

    joined.append(
      createEventIcon("check"),
      document.createTextNode(" Sodeluješ")
    );

    tileHeading.append(joined);
  }

  const title = document.createElement("h3");
  const link = document.createElement("a");

  link.className = "tile-link";
  link.href = `/dogodki/${Number(event.id)}`;
  link.textContent = event.question;

  title.append(link);

  const results = document.createElement("div");
  results.className = "tile-results";

  content.append(tileHeading, title, results);

  if (event.yes_percent != null) {
    const yesPercent = Number(event.yes_percent);

    const yes = document.createElement("strong");
    const no = document.createElement("span");

    yes.textContent = `DA ${yesPercent} %`;
    no.textContent = `NE ${100 - yesPercent} %`;

    results.append(yes, no);

    const bar = document.createElement("div");
    const barFill = document.createElement("div");

    bar.className = "bar";
    bar.setAttribute("aria-hidden", "true");

    barFill.style.width = `${yesPercent}%`;

    bar.append(barFill);
    content.append(bar);

  } else {
    const noPredictions = document.createElement("span");

    noPredictions.textContent = "Še ni oddanih napovedi.";

    results.append(noPredictions);
  }

  const meta = document.createElement("div");
  meta.className = "event-meta";

  const participants = document.createElement("span");

  participants.append(
    createEventIcon("users"),
    document.createTextNode(` ${event.count} udeležencev`)
  );

  const deadline = document.createElement("time");

  deadline.dateTime = event.deadline;

  deadline.append(
    createEventIcon("calendar"),
    document.createTextNode(
      " " + formatEventDate(event.deadline)
    )
  );

  meta.append(participants, deadline);

  content.append(meta);
  card.append(image, content);

  return card;
}

function scrollToResults() {
  const reducedMotion =
    matchMedia("(prefers-reduced-motion: reduce)").matches;

  heading.scrollIntoView({
    behavior: reducedMotion ? "instant" : "smooth"
  });
}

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

function hideSearch() {
  const query = searchInput.value.trim();

  activeSearch.querySelector("strong").textContent = query;
  activeSearch.hidden = !query;

  searchInput.disabled = true;
  closeSearch.hidden = true;

  searchBox.classList.remove("open");
  openSearch.setAttribute("aria-expanded", "false");
}

document.addEventListener("click", event => {
  if (
    searchBox.classList.contains("open") &&
    !searchBox.contains(event.target)
  ) {
    hideSearch();
  }
});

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

searchBox.onkeydown = event => {
  if (event.isComposing) return;

  if (event.key === "Escape") {
    closeSearch.click();
  }

  if (
    event.key === "Enter" &&
    event.target === searchInput
  ) {
    event.preventDefault();

    showPage(1);
    hideSearch();

    heading.focus({ preventScroll: true });

    scrollToResults();
  }
};

searchInput.oninput = () => showPage(1);

function searchText(text) {
  return text.toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "");
}

function moveFilterLine() {
  const active = document.querySelector(
    '.prediction-filters button[aria-pressed="true"]'
  );

  filterLine.style.transform =
    `translateX(${active.offsetLeft}px)`;

  filterLine.style.width =
    `${active.offsetWidth}px`;
}

const filterObserver = new ResizeObserver(moveFilterLine);

for (const button of filters) {
  filterObserver.observe(button);

  button.onclick = () => {
    for (const filter of filters) {
      filter.setAttribute(
        "aria-pressed",
        filter === button
      );
    }

    moveFilterLine();

    button.scrollIntoView({
      block: "nearest",
      inline: "nearest"
    });

    showPage(1);
  };
}

function showPage(page) {
  if (!eventsLoaded) return;

  const category = document.querySelector(
    '.prediction-filters button[aria-pressed="true"]'
  ).dataset.category;

  const query = searchText(searchInput.value.trim());

  const results = cards.filter(card => {
    const matchesCategory =
      category === "Vse" ||
      card.dataset.category === category;

    const question =
      card.querySelector("h3").textContent.trim();

    return matchesCategory &&
      searchText(
        question + " " + card.dataset.category
      ).includes(query);
  });

  if (order.value === "oldest") {
    results.reverse();

  } else if (order.value === "popular") {
    results.sort(
      (a, b) => Number(b.dataset.count) - Number(a.dataset.count)
    );
  }

  const start = (page - 1) * pageSize;

  grid.replaceChildren(
    ...results.slice(start, start + pageSize)
  );

  emptyMessage.textContent = query
    ? "Ni zadetkov za to iskanje."
    : "V tej kategoriji še ni napovedi.";

  emptyMessage.hidden = results.length > 0;

  window.lucide?.createIcons();

  const lastPage = Math.ceil(results.length / pageSize);

  pages.replaceChildren();
  pages.hidden = lastPage <= 1;

  if (pages.hidden) return;

  addPageButton(
    "«", "Prva stran", 1, page === 1
  );

  addPageButton(
    "‹", "Prejšnja stran", page - 1, page === 1
  );

  for (let number = 1; number <= lastPage; number++) {
    const button = addPageButton(
      number, "Stran " + number, number, false
    );

    if (number === page) {
      button.setAttribute("aria-current", "page");
    }
  }

  addPageButton(
    "›", "Naslednja stran", page + 1, page === lastPage
  );

  addPageButton(
    "»", "Zadnja stran", lastPage, page === lastPage
  );
}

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

async function loadEvents() {
  const loading = document.querySelector("#events-loading");
  const errorMessage = document.querySelector("#events-error");

  try {
    const events = await getEvents();

    if (!Array.isArray(events)) {
      throw new Error("Neveljaven odgovor API-ja.");
    }

    cards = events.map(createEventCard);

    renderFeaturedEvent(events[0]);

    eventsLoaded = true;

    showPage(1);

  } catch (error) {
    errorMessage.textContent =
      error.message || "Nalaganje dogodkov ni uspelo.";

    errorMessage.hidden = false;

  } finally {
    loading.hidden = true;
  }
}

order.onchange = () => showPage(1);

if (predictionsPreview) {
  showPage(1);
} else {
  loadEvents();
}

if (location.hash === "#iskanje") {
  openSearch.click();
}