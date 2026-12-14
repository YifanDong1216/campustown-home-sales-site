// Visible chart labels remain the accessible source of each value.
(() => {
  const tip = document.createElement("div");
  tip.id = "chart-tip";
  tip.hidden = true;
  tip.setAttribute("aria-hidden", "true");
  document.body.append(tip);

  const selector = "[data-tip], #q1 tbody tr, #results tbody tr, .pairs li, .campus li, .slope > div > div, .distance";
  let current;

  function hide() {
    tip.hidden = true;
    current = null;
  }

  function describe(row) {
    if (row.dataset.tip) return row.dataset.tip;
    if (row.cells) {
      if (row.cells.length !== 3) return "";
      const [city, price, sales] = Array.from(row.cells, c => c.textContent.trim());
      return city + " · " + price + " · " + sales + (sales === "1" ? " sale" : " sales");
    }
    if (row.closest(".slope")) {
      const rank = row.querySelector("b").textContent;
      const city = row.innerText.replace(rank, "").trim();
      const scope = row.parentElement.nextElementSibling ? "All prices" : "Filtered";
      return city + " · " + scope + " · Rank " + rank;
    }
    if (row.matches(".distance")) return row.firstElementChild.textContent + " to campus (median)";
    return row.innerText.trim().replace(/\n+/g, " · ");
  }

  function show(event) {
    const row = event.target.closest(selector);
    if (!row) return hide();
    if (row === current) return;
    const text = describe(row);
    if (!text) return hide();
    current = row;
    tip.textContent = text;
    tip.hidden = false;
    const rect = row.getBoundingClientRect();
    const x = event.clientX || rect.left + rect.width / 2;
    const y = event.clientY || rect.top;
    const left = Math.min(x - tip.offsetWidth / 2, innerWidth - tip.offsetWidth - 12);
    tip.style.left = Math.max(8, left) + "px";
    tip.style.top = (y > tip.offsetHeight + 18 ? y - tip.offsetHeight - 12 : y + 14) + "px";
  }

  document.addEventListener("pointerover", show);
  document.addEventListener("pointerout", e => {
    if (current && (!(e.relatedTarget instanceof Node) || !current.contains(e.relatedTarget))) hide();
  });
  document.addEventListener("focusin", show);
  document.addEventListener("keydown", e => { if (e.key === "Escape") hide(); });
  for (const type of ["focusout", "input", "click", "scroll", "resize"]) {
    window.addEventListener(type, hide, true);
  }
})();
