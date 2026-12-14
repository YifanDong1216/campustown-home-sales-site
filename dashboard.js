"use strict";

const themeButton = document.getElementById("theme");
function setTheme(dark) {
  document.documentElement.classList.toggle("dark", dark);
  themeButton.textContent = dark ? "Light mode" : "Dark mode";
}
setTheme(localStorage.getItem("theme") === "dark");
themeButton.onclick = () => {
  const dark = !document.documentElement.classList.contains("dark");
  setTheme(dark);
  localStorage.setItem("theme", dark ? "dark" : "light");
};

function garageLabel(value) {
  return value === "1" ? "Yes" : value === "0" ? "No" : "Unknown";
}

function buildMap(cities, rows, place, update) {
  const box = byId("atlas"), svg = box.querySelector("svg");
  const pins = cities.map(city => {
    const records = rows.filter(r => r.city === city);
    const lat = median(records.map(r => r.lat));
    const lon = median(records.map(r => r.lon));
    const button = document.createElement("button");
    button.type = "button";
    button.dataset.tip = city;
    button.dataset.lat = lat;
    button.dataset.lon = lon;
    button.setAttribute("aria-label", city);
    button.onclick = () => {
      place.value = city;
      update();
    };
    box.append(button);
    return {button, city, lat, lon};
  });

  // Use the same projection as states.svg. Only labels move to prevent collisions.
  new ResizeObserver(() => {
    const w = box.clientWidth, h = box.clientHeight;
    const compact = w < 650;
    const occupied = [];
    svg.replaceChildren();
    for (const [i, pin] of pins.entries()) {
      const {button, city, lat, lon} = pin;
      const x = (lon + 126) * w / 62;
      const y = h/2 + (37.5 - lat) * w * 17/868;
      button.textContent = compact ? i+1 : city.split(",")[0];
      const a = button.offsetWidth/2, b = button.offsetHeight/2;
      let best = Infinity, left, top;
      for (let cy = b+2; cy <= h-b; cy += 4) {
        for (let cx = a+2; cx <= w-a; cx += 4) {
          const cost = (cx-x)**2 + (cy-y)**2;
          if (cost >= best || (Math.abs(cx-x)<a+3 && Math.abs(cy-y)<b+3)) continue;
          if (pins.some(p => Math.abs((p.lon+126)*w/62-cx)<a+3 &&
            Math.abs(h/2+(37.5-p.lat)*w*17/868-cy)<b+3)) continue;
          if (occupied.some(p => Math.abs(p.x-cx)<a+p.a+3 && Math.abs(p.y-cy)<b+p.b+3)) continue;
          best = cost;
          left = cx;
          top = cy;
        }
      }
      occupied.push({x:left, y:top, a, b});
      button.style.left = left-a+"px";
      button.style.top = top-b+"px";
      svg.insertAdjacentHTML("beforeend", `<line x1="${x}" y1="${y}" x2="${left}" y2="${top}"/><circle cx="${x}" cy="${y}" r="3"/>`);
      svg.lastChild.onclick = button.onclick;
    }
    byId("mapKey").hidden = !compact;
  }).observe(box);
  return pins;
}

function setupDashboard() {
  const place = byId("place"), filters = byId("filters");
  const fields = [...document.querySelectorAll("#dashboard select, #filters input:not([type=range])")];
  const headers = [...document.querySelectorAll("#results button")];
  const data = new URLSearchParams(location.search);
  const maxArea = Math.max(...eligible.map(r => r.area));
  for (const id of ["small","large","lower","upper"]) byId(id).max = maxArea;
  byId("large").value = maxArea;
  const unique = key => [...new Set(eligible.map(r => r[key]))].filter(Boolean).sort();
  for (const [label, values] of [["Cities", cities],["Campus areas",unique("campus")]]) {
    const group = document.createElement("optgroup");
    group.label = label;
    for (const value of values) group.append(new Option(value, value));
    place.append(group);
  }
  options("rooms", unique("beds").sort((a,b)=>a-b));
  options("sold", unique("year"));
  options("first", cities, "Champaign, IL");
  options("second", cities, "Urbana, IL");
  const defaults = new Map(fields.map(f => [f, f.value]));
  for (const field of fields) {
    if (!data.has(field.id)) continue;
    field.value = data.get(field.id);
    if (!field.value && field.tagName === "SELECT") field.value = defaults.get(field);
  }
  let sort = headers.some(h => h.dataset.key === data.get("sort")) ? data.get("sort") : "city";
  let direction = data.get("order") === "desc" ? -1 : 1;
  const key = document.createElement("div");
  key.id = "mapKey";
  byId("atlas").after(key);
  cities.forEach((city,i) => {
    const button = document.createElement("button");
    button.textContent = `${i+1} · ${city}`;
    button.onclick = () => { place.value = city; refresh(); };
    key.append(button);
  });
  const pins = buildMap(cities, rows, place, refresh);

  function sync(source) {
    for (const [number, range, fallback] of [["small","lower",0],["large","upper",maxArea]]) {
      const input = byId(number), handle = byId(range);
      if (source === handle) input.value = handle.value;
      if (input.value !== "") input.value = Math.max(0, Math.min(maxArea, Math.round(input.valueAsNumber)));
      handle.value = input.value || fallback;
    }
    // Keep the other endpoint intact while a visitor types a multi-digit value.
    if (source?.type === "range" && +byId("lower").value > +byId("upper").value) {
      const movingLow = source.id === "lower";
      source.value = byId(movingLow ? "upper" : "lower").value;
      byId(movingLow ? "small" : "large").value = source.value;
    }
    const low = +byId("lower").value, high = +byId("upper").value;
    byId("lower").style.zIndex = low === maxArea ? 2 : 1;
    const track = document.querySelector(".handles");
    track.style.setProperty("--lo", 100*low/maxArea+"%");
    track.style.setProperty("--hi", 100*high/maxArea+"%");
  }

  function save() {
    const url = new URL(location.href);
    for (const field of fields) url.searchParams.set(field.id, field.value);
    url.searchParams.set("sort",sort);
    url.searchParams.set("order",direction === 1 ? "asc" : "desc");
    history.replaceState(null,"",url);
  }

  function update() {
    const f = Object.fromEntries(fields.map(el => [el.id, el.value]));
    const min = +byId("lower").value, max = +byId("upper").value;
    const base = eligible.filter(r =>
      (!f.sold || f.sold === r.year) && (!f.rooms || +f.rooms === r.beds) &&
      r.price >= (f.floor || 10000) && r.price <= (f.ceiling || 5000000) &&
      (f.garage === "Any" || f.garage === r.garage) &&
      (r.area == null ? min === 0 && max === maxArea : r.area >= min && r.area <= max));
    const matches = base.filter(r => !f.place || r.city === f.place || r.campus === f.place);
    byId("priceStat").textContent = money(median(matches.map(r => r.price)));
    byId("salesStat").textContent = count(matches.length);
    byId("notice").textContent = min > max ? "Minimum living area exceeds maximum living area." : f.floor && f.ceiling && +f.floor > +f.ceiling
      ? "Minimum price exceeds maximum price."
      : matches.length ? "" : "No matching sales. Change a filter or reset filters.";
    byId("mapLabel").textContent = f.place || "All locations";
    for (const id of ["place","first","second"]) {
      const field = byId(id);
      const label = field.value || field.selectedOptions[0].text;
      const note = field.nextElementSibling;
      note.textContent = label;
      note.hidden = !field.value || label.length * 9 < field.clientWidth - 28;
    }
    for (const pin of pins) pin.button.setAttribute("aria-pressed", pin.city === f.place);
    for (const id of ["first","second"]) {
      const values = base.filter(r => r.city === f[id]).map(r => r.price);
      byId(id+"Result").textContent = !values.length ? "No matching sales" : `${money(median(values))} · ${count(values.length)} ${values.length === 1 ? "sale" : "sales"}`;
    }
    const years = new Map(), groups = new Map();
    for (const r of matches) {
      const year = r.year || "Undated";
      years.set(year, (years.get(year)||0)+1);
      if (!groups.has(r.city)) groups.set(r.city, []);
      groups.get(r.city).push(r.price);
    }
    const peak = Math.max(...years.values());
    byId("annual").innerHTML = [...years].sort().map(([year,n]) =>
      `<div data-tip="${year} · ${count(n)} ${n === 1 ? "sale" : "sales"}">${year}<span class="track"><i style="width:${100*n/peak}%"></i></span><b>${count(n)}</b></div>`
    ).join("") || "No matching sales";
    const stats = [...groups].map(([city, values]) => ({city, median:median(values), sales:values.length}));
    stats.sort((a,b) => direction * (sort === "city" ? a.city.localeCompare(b.city) : a[sort]-b[sort]));
    const body = document.querySelector("#results tbody");
    body.replaceChildren();
    const highest = Math.max(...stats.map(s => s.median));
    for (const row of stats) {
      const tr = body.insertRow();
      for (const value of [row.city,money(row.median),count(row.sales)]) tr.insertCell().textContent = value;
      tr.cells[1].style.setProperty("--share",100*row.median/highest+"%");
    }
    if (!stats.length) {
      const cell = body.insertRow().insertCell();
      cell.colSpan = 3;
      cell.textContent = "No matching sales";
    }
    for (const h of headers) {
      h.parentElement.setAttribute("aria-sort", h.dataset.key !== sort ? "none" : direction === 1 ? "ascending" : "descending");
    }
  }

  function refresh(event) {
    sync(event?.target);
    update();
    save();
  }
  byId("dashboard").addEventListener("input",refresh);
  window.addEventListener("resize", update);
  for (const h of headers) h.onclick = () => {
    direction = h.dataset.key === sort ? -direction : 1;
    sort = h.dataset.key;
    refresh();
  };
  byId("reset").onclick = () => {
    for (const [field,value] of defaults) field.value = value;
    sort = "city";
    direction = 1;
    refresh();
  };
  byId("copy").onclick = async () => {
    save();
    try {
      await navigator.clipboard.writeText(location.href.split("#")[0]+"#dashboard");
      byId("copy").textContent = "Copied!";
    } catch {
      byId("copy").textContent = "Copy the address bar";
    }
    setTimeout(() => byId("copy").textContent = "Copy link",2000);
  };
  for (const id of ["first","second","reset","copy"]) byId(id).disabled = false;
  filters.disabled = false;
  byId("loadDash").remove();
  sync();
  update();
}
