"use strict";

const byId = id => document.getElementById(id);
const count = n => n.toLocaleString("en-US");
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
    "price", v => "$" + count(v), "Lowest median price");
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
  const points = totals.map((n,i) => [narrow ? 16 + 28*i : 32 + 60*i, 188 - 150*n/(peak || 1)]);
  const chart = document.createElement("div");
  chart.className = "months";
  chart.tabIndex = 0;
  chart.innerHTML = `<svg viewBox="0 0 ${narrow ? 340 : 724} 238" role="img" aria-label="${months.map((m,i) => m+' '+totals[i]).join(', ')}">
    <path d="M12 188H${narrow ? 332 : 712} M12 113H${narrow ? 332 : 712} M12 38H${narrow ? 332 : 712}" stroke="#d8e1e5"/>
    <polyline fill="none" stroke="#285b77" stroke-width="3" points="${points.join(' ')}"/>
    ${points.map(([x,y],i) => `<g font-size="${narrow ? 13 : 16}" text-anchor="middle" fill="${peak && totals[i] === peak ? '#a33c15' : '#173e46'}">
      <circle cx="${x}" cy="${y}" r="5"/>
      <text x="${x}" y="${y-12}" font-weight="bold">${totals[i]}</text>
      <text x="${x}" y="220">${months[i].slice(0,3)}</text></g>`).join("")}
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
  chart.innerHTML = `Median distance · ${count(miles.length)} with recorded distances
    <div class="track"><i style="width:${100*value/(max || 1)}%"></i></div>
    <small><span>0 mi</span><span>Farthest match · ${max} mi</span></small>`;
  return [`${summary} at ${campus}. Median distance to campus is ${count(value)} miles.`, chart];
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
  section.append(answer, plot);
  function update() {
    const [text, chart] = compute();
    answer.textContent = text;
    plot.replaceChildren(chart || "");
  }
  section.querySelector("fieldset").disabled = false;
  section.addEventListener("input", update);
  if (id === "q9") matchMedia("(max-width: 620px)").addEventListener("change", update);
  update();
}

async function start() {
  const response = await fetch("data/college_town_home_sales.csv");
  if (!response.ok) throw Error(response.status);
  loadRows(await response.text());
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
  byId("loading").remove();
}

start().catch(error => {
  console.error(error);
  if (byId("loadDash")) byId("loadDash").textContent = "Unable to load sales. Try reloading.";
  byId("loading").textContent = "Unable to load sales. Reload the page to try again.";
});
