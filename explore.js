"use strict";

const byId = id => document.getElementById(id);
const count = n => n.toLocaleString("en-US");
const dollars = new Intl.NumberFormat("en-US", {style:"currency", currency:"USD"});
const money = n => n == null ? "—" : Number.isInteger(n) ? "$" + count(n) : dollars.format(n);
const list = new Intl.ListFormat("en-US");
const rows = [];
const eligible = [];
let cities;

// Parse quoted commas, escaped quotes and embedded line breaks in the source CSV.
function* records(text) {
  let fields = [], field = "", quoted = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (ch === '"') {
      if (quoted && text[i+1] === '"') {
        field += '"';
        i++;
      } else quoted = !quoted;
    } else if (!quoted && (ch === "," || ch === "\n" || ch === "\r")) {
      fields.push(field);
      field = "";
      if (ch !== ",") {
        if (fields.length > 1) yield fields;
        fields = [];
        if (ch === "\r" && text[i+1] === "\n") i++;
      }
    } else field += ch;
  }
  if (fields.length) yield [...fields, field];
}

function loadRows(csv) {
  const data = records(csv);
  const header = data.next().value;
  const index = Object.fromEntries(header.map((name, i) => [name, i]));
  for (const fields of data) {
    const get = name => fields[index[name]];
    const row = {
      city: get("city") + ", " + get("state"),
      garage: garageLabel(get("has_garage")),
      area: get("living_area_sqft") === "" ? null : Number(get("living_area_sqft")),
      lat: Number(get("latitude")),
      lon: Number(get("longitude")),
      price: Number(get("sale_price")),
      beds: Number(get("beds")),
      campus: get("university"),
      miles: get("miles_to_campus") ? Number(get("miles_to_campus")) : null,
      year: get("sale_date").slice(0, 4),
      month: Number(get("sale_date").slice(5, 7)),
      days: get("contract_date") && get("list_date")
        ? (Date.parse(get("contract_date")) - Date.parse(get("list_date"))) / 86400000
        : null
    };
    rows.push(row);
    if (row.price >= 10000 && row.price <= 5000000) eligible.push(row);
  }
}

function median(values) {
  if (!values.length) return null;
  values.sort((a,b) => a-b);
  const mid = Math.floor(values.length / 2);
  return values.length % 2 ? values[mid] : (values[mid-1] + values[mid]) / 2;
}

function cityChart(matches, metric, format, title) {
  const groups = new Map(cities.map(city => [city, []]));
  for (const row of matches) groups.get(row.city).push(row[metric]);
  const stats = cities.map(city => {
    const values = groups.get(city);
    return {city, n: values.length, value: median(values)};
  });
  stats.sort((a,b) => (a.value ?? Infinity) - (b.value ?? Infinity));
  const low = stats[0].value;
  const max = Math.max(1, ...stats.map(s => s.value));
  const names = stats.filter(s => s.value === low).map(s => s.city);
  const chart = document.createElement("ul");
  chart.className = "campus";
  for (const {city, n, value} of stats) {
    const item = document.createElement("li");
    if (n && value === low) item.className = "focus";
    item.innerHTML = `<span></span><span class="axis" aria-hidden="true"><i style="width:${100*value/max}%"></i></span>
      <b>${n ? format(value) : "—"}</b><small>${count(n)} ${n === 1 ? "sale" : "sales"}</small>`;
    item.firstChild.textContent = city;
    chart.append(item);
  }
  return [matches.length ? `${title} of ${format(low)} in ${list.format(names)}.` : "No matching sales. Try different settings.", chart];
}

function bedrooms() {
  return cityChart(eligible.filter(r => r.beds === +byId("beds").value),
    "price", money, "Lowest median price");
}

function market() {
  const min = byId("minPrice").valueAsNumber;
  const max = byId("maxPrice").valueAsNumber;
  if (!Number.isFinite(min) || !Number.isFinite(max)) return ["Enter both prices."];
  if (min > max) return ["Minimum price must be at or below maximum price."];
  return cityChart(eligible.filter(r => r.days !== null && r.price >= min && r.price <= max),
    "days", v => v + (v === 1 ? " day" : " days"), "Shortest median time");
}

function monthly() {
  const months = "January February March April May June July August September October November December".split(" ");
  const city = byId("city").value, year = byId("year").value;
  const totals = Array(12).fill(0);
  for (const r of rows) {
    if (r.city === city && r.year === year) totals[r.month-1]++;
  }
  const peak = Math.max(...totals);
  const busiest = months.filter((m,i) => totals[i] === peak);
  const narrow = matchMedia("(max-width: 620px)").matches;
  const points = totals.map((n,i) => [narrow ? 50 + 28*i : 72 + 60*i, 188 - 150*n/(peak || 1)]);
  const chart = document.createElement("div");
  chart.className = "months";
  chart.innerHTML = `<div class="scale-note">${peak ? "Sales · 0 to " + count(peak) : "No recorded sales"}<span>Closing month · ${year}</span></div><svg viewBox="0 0 ${narrow ? 374 : 766} 260" role="img" aria-label="${months.map((m,i) => m+' '+totals[i]).join(', ')}">
    <g class="ticks" text-anchor="end">
      ${[...new Set([0, Math.floor(peak/2), peak])].map(n => {
        const y = 188 - 150*n/(peak || 1);
        return `<path d="M36 ${y}H${narrow ? 372 : 762}"/><text x="30" y="${y+4}">${count(n)}</text>`;
      }).join("")}
    </g>
    <polyline fill="none" stroke="#285b77" stroke-width="3" points="${points.join(' ')}"/>
    ${points.map(([x,y],i) => `<g data-tip="${months[i]} ${year} · ${count(totals[i])} ${totals[i] === 1 ? "sale" : "sales"}" font-size="${narrow ? 13 : 16}" text-anchor="middle" class="${peak && totals[i] === peak ? "peak" : ""}">
      <rect x="${x-(narrow ? 14 : 30)}" y="12" width="${narrow ? 28 : 60}" height="240" fill="transparent"/>
      <circle cx="${x}" cy="${y}" r="5"/>
      <text x="${x}" y="241" font-weight="bold">${count(totals[i])}</text>
      <text x="${x}" y="218">${months[i].slice(0,3)}</text></g>`).join("")}
    </svg>`;
  return [peak ? `Busiest in ${city} in ${year} — ${list.format(busiest)} (${peak} ${peak === 1 ? "sale" : "sales"}${busiest.length > 1 ? " each" : ""}).`
    : "No sales recorded for this city and year.", chart];
}

function distance() {
  const budget = byId("budget").valueAsNumber;
  if (!Number.isFinite(budget)) return ["Enter a maximum budget."];
  const campus = byId("campus").value, minimum = +byId("minimum").value;
  const matches = eligible.filter(r => r.campus === campus && r.price <= budget && r.beds >= minimum);
  if (!matches.length) return ["No matching sales. Try a higher budget or fewer bedrooms."];
  const miles = matches.map(r => r.miles).filter(Number.isFinite);
  const value = median(miles);
  const summary = count(matches.length) + (matches.length === 1 ? " matching sale" : " matching sales");
  if (value === null) return [summary + ". No recorded distances."];
  const max = Math.max(...miles);
  const chart = document.createElement("div");
  chart.className = "distance";
  chart.innerHTML = `<strong>${count(value)} mi</strong> · ${count(miles.length)} ${miles.length === 1 ? "sale" : "sales"} with recorded distance
    <div class="track"><i style="width:${100*value/(max || 1)}%"></i></div>
    <small><span>0 mi</span><span>Farthest match · ${count(max)} mi</span></small>`;
  return [`${summary} at ${campus}. Median distance to campus is ${count(value)} ${value === 1 ? "mile" : "miles"}.`, chart];
}

function options(id, values, selected) {
  const select = byId(id);
  for (const v of values) select.add(new Option(v, v, false, v === selected));
}

function connect(id, compute) {
  const section = byId(id);
  const answer = document.createElement("p");
  answer.setAttribute("role", "status");
  const plot = document.createElement("div");
  const heading = document.createElement("h3");
  heading.className = "chart-title";
  heading.textContent = {
    q7: "Median sale price (USD) and sales by city",
    q8: "Median time on market (days) and sales by city",
    q9: "Number of sales by closing month",
    q10: "Median distance to campus (miles)"
  }[id];
  section.append(answer, heading, plot);
  function update() {
    const [text, chart] = compute();
    answer.textContent = text;
    heading.hidden = !chart;
    plot.replaceChildren(chart || "");
  }
  section.querySelector("fieldset").disabled = false;
  section.addEventListener("input", update);
  if (id === "q9") matchMedia("(max-width: 620px)").addEventListener("change", update);
  update();
}

// Keep full CSV values for filtering and shared URLs, even in narrow controls.
function fitCampusLabels(select) {
  const compact = {
    "The University of North Carolina at Chapel Hill": "UNC–Chapel Hill",
    "University of Illinois Urbana-Champaign": "Illinois Urbana-Champaign",
    "The Pennsylvania State University": "Penn State",
    "University of California, Davis": "UC Davis",
    "University of Wisconsin-Madison": "UW–Madison"
  };
  const observer = new ResizeObserver(() => {
    for (const option of select.options) {
      if (Object.hasOwn(compact, option.value)) {
        const label = select.clientWidth < 430 ? compact[option.value] : option.value;
        if (option.text !== label) option.text = label;
      }
    }
  });
  observer.observe(select);
}

async function start() {
  const response = await fetch("data/college_town_home_sales.csv");
  if (!response.ok) throw Error(response.status);
  loadRows(await response.text());
  if (!eligible.length) throw Error("No eligible sales in the CSV");
  const unique = key => [...new Set(rows.map(r => r[key]))].sort();
  cities = unique("city");
  const beds = Array.from({length: Math.max(...unique("beds"))}, (_, i) => i + 1);
  options("beds", beds, 3);
  options("minimum", [0, ...beds], 2);
  options("city", cities, "Champaign, IL");
  options("year", unique("year").filter(Boolean), "2025");
  options("campus", unique("campus"), "University of Illinois Urbana-Champaign");
  connect("q7", bedrooms);
  connect("q8", market);
  connect("q9", monthly);
  connect("q10", distance);
  setupDashboard();
  fitCampusLabels(byId("place"));
  fitCampusLabels(byId("campus"));
  byId("loading").remove();
}

start().catch(error => {
  console.error(error);
  for (const status of document.querySelectorAll("#loadDash, #loading")) {
    status.textContent = "Home sales could not load. Reload the page to try again.";
  }
});
