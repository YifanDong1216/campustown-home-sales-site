"""Rebuild the static homepage from the original CSV (standard library only)."""
import csv
from collections import defaultdict
from fractions import Fraction
from html import escape
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
all_sales = defaultdict(list)
groups = defaultdict(list)
excluded = 0
with (ROOT / 'data/college_town_home_sales.csv').open(newline='', encoding='utf-8') as source:
    for row in csv.DictReader(source):  # Identifiers remain text; only price is converted.
        price = int(row['sale_price'])
        key = row["city"], row["state"]
        all_sales[key].append(price)
        if not 10_000 <= price <= 5_000_000:
            excluded += 1
            continue
        groups[key].append(price)


def dollars(value):
    value = float(value)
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

# Q2 uses every sale. Keep ratios exact until formatting for display.
def city_name(key):
    return escape(', '.join(key))


def mean(prices):
    return Fraction(sum(prices), len(prices))


means = {k: mean(v) for k, v in all_sales.items()}
centers = {k: Fraction(median(v)) for k, v in all_sales.items()}
gaps = {k: 100 * (means[k] - centers[k]) / centers[k] for k in means}
scale = max(*means.values(), *centers.values())
comparisons = []
answers = []
for key in sorted(gaps, key=gaps.get, reverse=True):
    city = city_name(key)
    avg, mid, gap = means[key], centers[key], gaps[key]
    winner = gap == max(gaps.values())
    if winner:
        prices = sorted(all_sales[key])
        rest = prices[:-1]
        answers.append(f"""
      <p><strong>{city} had the largest gap. Its mean was {dollars(avg)}, {float(gap):.6f}% above its median of {dollars(mid)}.</strong></p>
      <p>The largest reported sale of {dollars(prices[-1])} pulled the mean upward.
      Removing just that row would bring the mean to {dollars(mean(rest))} and the median to {dollars(median(rest))}.</p>
      <details><summary>Exact calculation for {city}</summary>
        <p>Mean = {dollars(sum(prices))} ÷ {len(prices):,} sales. Gap = {gap.numerator:,} ÷ {gap.denominator:,} percent.</p>
      </details>""")
    style = ' class="winner"' if winner else ''
    comparisons.append(f"""
        <li{style}>
          <strong>{city}</strong><b>{float(gap):+.2f}%</b>
          <span>Mean</span><span class="track"><i style="width:{float(avg / scale):.5%}"></i></span><span>{dollars(avg)}</span>
          <span>Median</span><span class="track"><i class="median" style="width:{float(mid / scale):.5%}"></i></span><span>{dollars(mid)}</span>
        </li>""")

# Q3 connects each city's two positions on equally spaced rank scales.
filtered = {k: mean(v) for k, v in groups.items()}
before = sorted(means, key=means.get, reverse=True)
after = sorted(filtered, key=filtered.get, reverse=True)
moves = []
lines = []
left = []
right = []
for old, key in enumerate(before, 1):
    new = after.index(key) + 1
    change = old - new
    direction = 'up' if change > 0 else 'down' if change < 0 else 'same'
    if change:
        unit = 'place' if abs(change) == 1 else 'places'
        moves.append(f'<li><strong>{city_name(key)}</strong> moved {direction} {abs(change)} {unit} from rank {old} to {new}.</li>')
    left.append(f'<div class="{direction}">{city_name(key)} <b>{old}</b></div>')
    right.append((new, f'<div class="{direction}"><b>{new}</b> {city_name(key)}</div>'))
    lines.append(f'<line class="{direction}" x1="0" y1="{old - .5}" x2="100" y2="{new - .5}" vector-effect="non-scaling-stroke"/>')

total = sum(map(len, all_sales.values()))
questions = f"""
    <section id="q2">
      <p class="eyebrow">Q2</p>
      <h2>Where is the mean furthest above the median?</h2>
{''.join(answers)}
      <p>All {total:,} sales are included. The gap is (mean − median) ÷ median × 100.
      Prices are shown to the cent when needed. All bars start at zero and share one dollar scale.</p>
      <ol class="pairs">{''.join(comparisons)}
      </ol>
    </section>
    <section id="q3">
      <p class="eyebrow">Q3</p>
      <h2>How does the price range change the rankings?</h2>
      <p>Rank 1 has the highest mean sale price. Keeping only sales from $10,000 through $5,000,000 inclusive changed {len(moves)} of the {len(before)} city rankings.</p>
      <ul>{''.join(moves)}</ul>
      <div class="slope">
        <strong>All sales<br/>{total:,} rows</strong><span></span><strong>In range<br/>{included:,} rows</strong>
        <div>{''.join(left)}</div>
        <svg style="height:{3 * len(before)}em" aria-hidden="true" viewBox="0 0 100 {len(before)}" preserveAspectRatio="none">{''.join(lines)}</svg>
        <div>{''.join(item for rank, item in sorted(right))}</div>
      </div>
    </section>
"""

page = '''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>College-town home sales by city</title>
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
    section { margin-top: 3rem; border-top: 2px solid #b6cace; }
    section h2 { margin-top: 0; line-height: 1.25; }
    summary { color: #185e70; cursor: pointer; }
    .pairs, .slope { background: white; padding: .6rem; font-variant-numeric: tabular-nums; }
    .pairs li { display: grid; grid-template-columns: 4em 1fr 12ch; align-items: center; gap: .15rem .6rem; padding: .7rem; border-bottom: 1px solid #d8e1e5; }
    .pairs strong { grid-column: span 2; }
    .pairs b, .pairs span:nth-of-type(3n) { text-align: right; }
    .winner { background: #def3e9; }
    .track { background: #edf2f4; }
    .track i { display: block; height: .65rem; background: #285b77; }
    .track .median { background: #00816f; }
    .slope { display: grid; grid-template-columns: 38% 24% 38%; align-items: center; }
    .slope > :nth-child(3n+1) { text-align: right; }
    .slope > div div { display: flex; align-items: center; gap: .4rem; height: 3em; line-height: 1.15; overflow-wrap: anywhere; }
    .slope > div:first-of-type div { justify-content: flex-end; }
    .slope b { min-width: 2ch; margin: 0 .3em; }
    .slope svg { width: 100%; stroke: #b6cace; stroke-width: 2; }
    .up, .down { font-weight: bold; stroke: currentColor; stroke-width: 3; }
    .up { color: #00735a; }
    .down { color: #aa4219; }
    @media (max-width: 40rem) {
      .pairs, .slope { font-size: .8rem; padding: .2rem; }
      .pairs li { padding: .5rem .2rem; }
      .slope { grid-template-columns: 42% 16% 42%; }
    }
  </style>
</head>
<body>
  <main>
    <p class="eyebrow">College-town home sales · Q1</p>
    <h1>Which city had the highest median sale price?</h1>
    <p><strong>ANSWER</strong></p>
    <p>Q1 includes INCLUDED sales across CITIES cities and towns, priced from $10,000 to $5,000,000 inclusive. Visitor filters do not affect Q1–Q3.</p>
    <table>
      <caption>Median sale price by city (USD)</caption>
      <thead><tr><th scope="col">City, state</th><th scope="col">Median price</th><th scope="col">Sales</th></tr></thead>
      <tbody>
ROWS
      </tbody>
    </table>
    <h2>How Q1 medians are calculated</h2>
    <p>The source includes implausible prices. We excluded EXCLUDED sales outside the stated range.</p>
    <p>Each city and state is calculated separately. The median is the middle sale price when prices are sorted; for an even number of sales, it is the average of the two middle prices. Every qualifying sale row is kept, including repeated street addresses that may represent separate units or sales. No filters are applied to dates or property type.</p>
QUESTIONS
    <p>Source values are as reported, not independently verified against county records. These medians describe the sales in this dataset, not all homes in each city.</p>
    <p><a href="data/college_town_home_sales.csv">Original CSV data</a> · <a href="docs/data_description_sheet.md">Data description and limitations</a></p>
  </main>
  <footer>
    <p>College-town home sales dataset, version 1.0 (2026). University of Illinois-Deloitte Foundation Center for Business Emerging Technologies. Data collected March 2026.</p>
  </footer>
</body>
</html>
'''
page = page.replace('QUESTIONS', questions)
page = page.replace('ANSWER', answer)
page = page.replace('INCLUDED', f'{included:,}').replace('CITIES', str(len(groups))).replace('EXCLUDED', f'{excluded:,}').replace('ROWS', '\n'.join(rows))
(ROOT / 'index.html').write_text(page, encoding='utf-8')
