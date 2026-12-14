# College-Town Home Sales

[Explore the live site](https://yifandong1216.github.io/campustown-home-sales-site/)

How much do homes sell for near a university, and how quickly do they go under contract? Compare 35,442 recorded sales across 18 cities and towns near 11 U.S. campuses.

## Try Explore

Choose a city on the map or select a campus area. Narrow the results by sale year, bedroom count, price, living area, or garage availability. The median sale price, sales count, charts, and sortable table update together.

To compare two cities, try selecting three bedrooms and a sale year, then choose a city on each side. Both cities use the same filters except location. **Copy link** saves the view in a shareable URL.

## What the ten questions show

| Questions | What you can learn |
| --- | --- |
| [Q1–Q3 · City prices](https://yifandong1216.github.io/campustown-home-sales-site/#q1) | Find the highest median sale price, compare means with medians, and see how extreme prices affect city rankings. |
| [Q4–Q6 · Campus areas](https://yifandong1216.github.io/campustown-home-sales-site/#q4) | Compare median price changes from 2024 to 2025, time from listing to contract, and annual property taxes as a share of sale prices. |
| [Q7–Q8 · Bedrooms and budget](https://yifandong1216.github.io/campustown-home-sales-site/#q7) | Find the lowest city median for an exact bedroom count or the shortest median time on market within a price range. Check how many sales support each result. |
| [Q9 · Monthly sales](https://yifandong1216.github.io/campustown-home-sales-site/#q9) | Pick a city and year to see all 12 monthly sales counts and the busiest months. |
| [Q10 · Distance to campus](https://yifandong1216.github.io/campustown-home-sales-site/#q10) | Set a campus, budget, and minimum bedroom count to see how many sales qualify and their median distance to campus. |

Explore leaves the ten questions unchanged. Q1–Q6 show fixed results, while Q7–Q10 each have their own controls.

## Reading the results

Most comparisons include sales from **$10,000 through $5,000,000**, including both endpoints. Q2 uses every sale, Q3 compares both price rules, and Q9 includes every sale with a closing date. We measure days on market from listing to contract and require both dates.

[Insights](https://yifandong1216.github.io/campustown-home-sales-site/#insights) shows why one reported $81,510,000 sale in Athens, GA, changes the mean while leaving the median unchanged. [Data and Methods](https://yifandong1216.github.io/campustown-home-sales-site/#methods) explains the calculations and how missing values are handled.

## How I built it

I used ChatGPT Codex Cloud to turn the [original CSV](data/college_town_home_sales.csv) into a website built with Python, HTML, CSS, and JavaScript. I worked in stages, reviewing browser previews and pull requests as Codex added the analyses, interactive filters, and charts. I used independent CSV and SQL checks to verify key results and browser tests to check that the charts and written answers changed together.

The map uses [US Atlas state outlines](https://cdn.jsdelivr.net/npm/us-atlas@3/states-10m.json) under the [ISC license](assets/us-atlas-LICENSE.txt). The site hosts [Inter](https://fontsource.org/fonts/inter) locally under the [SIL Open Font License 1.1](assets/inter/OFL.txt).

## Rebuild and preview locally

From the repository root, run these commands with Python 3. No third-party Python packages are needed.

```sh
python3 scripts/build_city_prices.py
python3 -m http.server 8000 --bind 127.0.0.1
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/). The generator reads the CSV, calculates Q1–Q6, and writes `index.html` using the HTML templates in `scripts/`. Explore and Q7–Q10 use JavaScript to fetch the CSV over HTTP and calculate results in the browser.

After changing the generator or templates, regenerate and commit `index.html` with the source changes. The [GitHub Pages workflow](.github/workflows/pages.yml) publishes the committed files on pushes to `main` without running the generator.

## Dataset citation

College-town home sales dataset, version 1.0 (2026). University of Illinois-Deloitte Foundation Center for Business Emerging Technologies. Data collected March 2026.

[Data description and limitations](docs/data_description_sheet.md)
