const historyButton = document.querySelector(".history-toggle");

// na zacetku prikazemo samo zadnje stiri spremembe
historyButton.onclick = () => {
  const expanded = historyButton.getAttribute("aria-expanded") === "true";
  historyButton.setAttribute("aria-expanded", !expanded);
  historyButton.querySelector("span").textContent = expanded ? "Prikaži vse" : "Prikaži manj";
};
