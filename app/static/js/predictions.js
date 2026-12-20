const filters = document.querySelectorAll(".prediction-filters button");
const grid = document.querySelector(".prediction-grid");
const cards = Array.from(grid.querySelectorAll(".prediction-tile"));
const order = document.querySelector("#prediction-order");
const emptyMessage = document.querySelector("#no-predictions");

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
    const category = button.dataset.category;
    for (const filter of filters) {
      filter.setAttribute("aria-pressed", filter === button);
    }

    moveFilterLine();
    button.scrollIntoView({ block: "nearest", inline: "nearest" });

    for (const card of cards) {
      card.hidden = category !== "Vse" && card.dataset.category !== category;
    }
    emptyMessage.hidden = cards.some(card => !card.hidden);
  };
}

// razvrstimo kopijo, da ohranimo prvotni vrstni red
order.onchange = () => {
  const sorted = [...cards];
  if (order.value === "oldest") {
    sorted.reverse();
  } else if (order.value === "popular") {
    sorted.sort((a, b) => Number(b.dataset.count) - Number(a.dataset.count));
  }
  grid.append(...sorted);
};
