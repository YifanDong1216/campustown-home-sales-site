"""Rebuild the static homepage from the original CSV (standard library only)."""
import csv
from collections import defaultdict
from html import escape
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
groups = defaultdict(list)
excluded = 0
with (ROOT / 'data/college_town_home_sales.csv').open(newline='', encoding='utf-8') as source:
    for row in csv.DictReader(source):  # Identifiers remain text; only price is converted.
        price = int(row['sale_price'])
        if not 10_000 <= price <= 5_000_000:
            excluded += 1
            continue
        groups[(row['city'], row['state'])].append(price)


def dollars(value):
    return f'${value:,.2f}' if value % 1 else f'${value:,.0f}'


medians = {key: median(prices) for key, prices in groups.items()}
highest = max(medians.values())
leaders = []
rows = []
for key in sorted(medians, key=lambda key: (-medians[key], key)):
    label = escape(', '.join(key))
    value = medians[key]
    if value == highest:
        leaders.append(label)
    style = ' class="leader"' if value == highest else ''
    rows.append(
        f'          <tr{style}><th scope="row">{label}</th>'
        f'<td><span class="bar" aria-hidden="true" style="width:{value / highest:.4%}"></span>'
        f'{dollars(value)}</td><td>{len(groups[key]):,}</td></tr>'
    )

subject = ' and '.join(leaders)
verb = 'had' if len(leaders) == 1 else 'tied for'
answer = f'{subject} {verb} the highest median sale price at {dollars(highest)}.'
included = sum(map(len, groups.values()))
page = '''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Median home sale price by city</title>
  <link rel="icon" href="data:,">
  <style>
    :root { color-scheme: light; font-family: system-ui, sans-serif; color: #172e3c; background: #f4f7f8; }
    body { max-width: 54rem; margin: auto; padding: 2rem 1rem; line-height: 1.6; }
    h1 { line-height: 1.2; font-size: clamp(1.8rem, 5vw, 2.7rem); }
    .eyebrow { color: #38665d; font-weight: 700; }
    table { width: 100%; border-collapse: collapse; background: white; margin: 2rem 0; font-variant-numeric: tabular-nums; }
    caption { text-align: left; font-weight: 700; margin-bottom: .6rem; }
    th, td { padding: .7rem .6rem; border-bottom: 1px solid #d8e1e5; text-align: right; }
    th:first-child { text-align: left; }
    thead { background: #173e46; color: white; }
    tbody th { font-weight: 500; }
    tbody tr:nth-child(even) { background: #f0f5f5; }
    td:first-of-type { width: 55%; }
    .bar { display: block; height: .65rem; background: #568294; border-radius: 0 .2rem .2rem 0; }
    tbody tr.leader { background: #def3e9; color: #074e40; font-weight: 700; }
    .leader th { font-weight: inherit; }
    .leader .bar { background: #00735a; }
    @media (max-width: 40rem) {
      table { font-size: .875rem; }
      th, td { padding: .55rem .25rem; }
      td:first-of-type { width: 42%; }
    }
    a { color: #185e70; }
    footer { margin-top: 2rem; font-size: .875rem; color: #435a66; }
  </style>
</head>
<body>
  <main>
    <p class="eyebrow">College-town home sales · Q1</p>
    <h1>Which city had the highest median sale price?</h1>
    <p><strong>ANSWER</strong></p>
    <p>Q1 includes INCLUDED sales across CITIES cities and towns, priced from $10,000 to $5,000,000 inclusive. Visitor filters do not affect these results.</p>
    <table>
      <caption>Median sale price by city (USD)</caption>
      <thead><tr><th scope="col">City, state</th><th scope="col">Median price</th><th scope="col">Sales</th></tr></thead>
      <tbody>
ROWS
      </tbody>
    </table>
    <h2>How these prices are calculated</h2>
    <p>The source includes implausible prices. We excluded EXCLUDED sales outside the stated range.</p>
    <p>Each city and state is calculated separately. The median is the middle sale price when prices are sorted; for an even number of sales, it is the average of the two middle prices. Every qualifying sale row is kept, including repeated street addresses that may represent separate units or sales. No filters are applied to dates or property type.</p>
    <p>Source values are as reported, not independently verified against county records. These medians describe the sales in this dataset, not all homes in each city.</p>
    <p><a href="data/college_town_home_sales.csv">Original CSV data</a> · <a href="docs/data_description_sheet.md">Data description and limitations</a></p>
  </main>
  <footer>
    <p>College-town home sales dataset, version 1.0 (2026). University of Illinois-Deloitte Foundation Center for Business Emerging Technologies. Data collected March 2026.</p>
  </footer>
</body>
</html>
'''
page = page.replace('ANSWER', answer)
page = page.replace('INCLUDED', f'{included:,}').replace('CITIES', str(len(groups))).replace('EXCLUDED', f'{excluded:,}').replace('ROWS', '\n'.join(rows))
(ROOT / 'index.html').write_text(page, encoding='utf-8')
