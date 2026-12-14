"""Rebuild the static homepage from the original CSV (standard library only)."""
import csv
from collections import defaultdict
from datetime import date
from fractions import Fraction
from html import escape
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
all_sales = defaultdict(list)
groups = defaultdict(list)
annual = defaultdict(lambda: defaultdict(list))
market = defaultdict(list)
taxes = defaultdict(Fraction)
taxable_prices = defaultdict(int)
tax_count = 0
test_price = 250_000
savoy_days = []
excluded = 0
with (ROOT / 'data/college_town_home_sales.csv').open(newline='', encoding='utf-8') as source:
    for row in csv.DictReader(source):  # Identifiers remain text.
        price = int(row['sale_price'])
        key = row["city"], row["state"]
        all_sales[key].append(price)
        if not 10_000 <= price <= 5_000_000:
            excluded += 1
            continue
        groups[key].append(price)
        campus = row['university']
        year = row['sale_date'][:4]
        if year in ('2024', '2025'):
            annual[campus][year].append(price)
        if row['contract_date'] and row['list_date']:
            elapsed = date.fromisoformat(row['contract_date']) - date.fromisoformat(row['list_date'])
            market[campus].append(elapsed.days)
            if key == ('Savoy', 'IL') and price == test_price:
                savoy_days.append(elapsed.days)
        tax = Fraction(row['tax_annual_amount'] or '0')
        if 0 < tax * 10 < price:
            taxes[campus] += tax
            taxable_prices[campus] += price
            tax_count += 1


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

# Q4–Q6 share the price range, but each has its own eligible rows.
changes = {}
year_labels = {}
for campus, years in annual.items():
    start, end = (Fraction(median(years[y])) for y in ('2024', '2025'))
    changes[campus] = 100 * (end - start) / start
    year_labels[campus] = f'{dollars(start)} → {dollars(end)}'

durations = {u: median(days) for u, days in market.items()}
rates = {u: 100 * taxes[u] / taxable_prices[u] for u in taxes}


def extremes(values, select):
    target = select(values.values())
    return sorted(u for u in values if values[u] == target)


def campus_chart(values, format_value, highlights, labels=None, ascending=False):
    low = min(0, min(values.values()))
    span = max(values.values()) - low
    origin = float(-low / span)
    bars = []
    for u in sorted(values, key=values.get, reverse=not ascending):
        value = values[u]
        start = float((min(value, 0) - low) / span)
        width = float(abs(value) / span)
        color = 'loss' if value < 0 else 'focus' if u in highlights else ''
        note = f'<small>{labels[u]}</small>' if labels else ''
        bars.append(f"""
        <li class="{color}">
          <span>{escape(u)}{note}</span>
          <span class="axis" aria-hidden="true"><i style="left:{start:.6%};width:{width:.6%}"></i></span>
          <b>{format_value(value)}</b>
        </li>""")
    return f'<ul class="campus" style="--zero:{origin:.6%}">' + ''.join(bars) + '</ul>'


def signed(value):
    return f'{float(value):+.6f}%'


def change_text(u):
    v = changes[u]
    return f'{escape(u)} ({signed(v)}, exactly {v.numerator}/{v.denominator}%)'


def names(areas):
    return ', '.join(map(escape, areas))


leaders4 = extremes(changes, max)
declines = sorted(u for u in changes if changes[u] < 0)
fast, slow = extremes(durations, min), extremes(durations, max)
high, low = extremes(rates, max), extremes(rates, min)
year_counts = [sum(len(y[k]) for y in annual.values()) for k in ('2024', '2025')]
questions += f"""
    <section id="q4">
      <p class="eyebrow">Q4</p>
      <h2>Where did median sale prices rise most from 2024 to 2025?</h2>
      <p><strong>Largest increase</strong> · {' and '.join(map(change_text, leaders4))}.</p>
      <p><strong>Declines</strong> · {' and '.join(map(change_text, declines))}.</p>
      <p>Q4–Q6 group sales by university and include prices from $10,000 to $5,000,000 inclusive.
      The closing date places {year_counts[0]:,} sales in 2024 and {year_counts[1]:,} in 2025.
      Each bar shows the change relative to the 2024 median. Declines extend left of zero.</p>
      {campus_chart(changes, signed, leaders4, year_labels)}
    </section>
    <section id="q5">
      <p class="eyebrow">Q5</p>
      <h2>Where did homes go under contract fastest?</h2>
      <p><strong>Fastest at {min(durations.values()):g} days</strong> · {names(fast)}.</p>
      <p><strong>Slowest at {max(durations.values()):g} days</strong> · {names(slow)}.</p>
      <p>Median days from listing to contract for {sum(map(len, market.values())):,} sales with both dates.
      Missing dates vary by campus, so these medians describe only sales with recorded dates.</p>
      {campus_chart(durations, lambda v: f'{v:g} days', fast + slow, ascending=True)}
    </section>
    <section id="q6">
      <p class="eyebrow">Q6</p>
      <h2>Where were annual property taxes highest relative to sale prices?</h2>
      <p><strong>Highest</strong> · {names(high)} ({float(max(rates.values())):.6f}%).</p>
      <p><strong>Lowest</strong> · {names(low)} ({float(min(rates.values())):.6f}%).</p>
      <p>For {tax_count:,} sales, annual tax was positive and strictly below 10% of the sale price.
      Each percentage divides total annual tax by total sale price for those same sales in the campus area.</p>
      {campus_chart(rates, lambda v: f'{float(v):.6f}%', high + low)}
    </section>
"""

# Keep the single-sale comparison separate from Q3's citywide rankings.
athens = ('Athens', 'GA')
original = sorted(all_sales[athens])
without_top = original[:-1]
insights = f"""
    <section id="insights">
      <p class="eyebrow">Part 2</p>
      <h2>Insights</h2>
      <h3>P1 — Data quality</h3>
      <p>How much can one sale change the picture of a local housing market? In Athens, GA, one of the {len(original):,} sales has a reported price of {dollars(original[-1])}. The data description sheet flags this problem in <a href="https://github.com/YifanDong1216/campustown-home-sales-site/blob/main/docs/data_description_sheet.md#L204-L207">“Five things that will bite you,” item 3, “Some prices are impossible.”</a> The CSV alone cannot tell us whether that price is accurate. We can still measure how much it affects the results.</p>
      <table>
        <caption>Athens, GA · Removing only the {dollars(original[-1])} sale</caption>
        <thead><tr><th scope="col">Sale price</th><th scope="col">Before</th><th scope="col">After</th></tr></thead>
        <tbody>
          <tr><th scope="row">Mean</th><td>{dollars(mean(original))}</td><td>{dollars(mean(without_top))}</td></tr>
          <tr><th scope="row">Median</th><td>{dollars(median(original))}</td><td>{dollars(median(without_top))}</td></tr>
        </tbody>
      </table>
      <p>The mean divides the total sale price by the number of sales. Removing the largest sale takes {dollars(original[-1])} out of the total while reducing the count by just one. The median depends on the middle of the sorted prices. In Athens, the two middle prices before removal and the single middle price afterward were all {dollars(median(original))}.</p>
      <p><a href="#q3">Q3</a> asks a separate question. What happens to the rankings when every city follows the same price rule? Keeping sales from $10,000 through $5,000,000 inclusive leaves {len(groups[athens]):,} Athens sales, compared with {len(without_top):,} in the single-sale test. The filtered mean is {dollars(filtered[athens])}, and Athens moves from rank {before.index(athens)+1} to rank {after.index(athens)+1} by mean sale price.</p>
      <h3>P2 — Working with a coding agent</h3>
      <p>Codex helped me turn calculations from a CSV into an interactive webpage. For <a href="#q8">Q8</a>, I wanted to know what a visitor would see if they entered the same price in both boxes. That gave me a way to check whether the page included sales exactly at the limits.</p>
      <p>With both inputs set to {dollars(test_price)}, the browser test confirmed that the chart and written answer updated together. Savoy, IL, had the shortest median time on market at {median(savoy_days):g} days from {len(savoy_days)} sale. A second test used $1–$9,999. That entire range falls below the project’s minimum price, and the page displayed the no-matching-sales message.</p>
      <p>In a Jupyter notebook, I could use pandas or SQL to inspect the rows behind the first result. I could filter for Savoy sales at that exact price, require both dates, and subtract the listing date from the contract date. With only one qualifying row, I could check the median directly against that interval.</p>
      <p>I prefer using Codex to build the website and pandas or SQL to check key results. For Q8, the browser test showed whether both the chart and written answer responded to a visitor’s input, while a notebook would let me inspect the exact sale behind the three-day result.</p>
    </section>
"""

page = '''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>College-town home sales by city and campus</title>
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
    .campus { padding: 0; background: white; font-variant-numeric: tabular-nums; }
    .campus li { display: grid; grid-template-columns: 40% 1fr 12ch; gap: .8rem; align-items: center; padding: .7rem; border-bottom: 1px solid #d8e1e5; line-height: 1.3; }
    .campus small { display: block; color: #435a66; margin-top: .2rem; }
    .campus b { text-align: right; }
    .campus .focus { color: #00624e; background: #e5f6ef; }
    .campus .loss { color: #a33c15; background: #fff2eb; }
    .axis { position: relative; height: .8rem; background: #dee8ed; }
    .axis i { position: absolute; height: 100%; background: #568294; }
    .focus i, .loss i { background: currentColor; }
    .axis::after { content: ""; position: absolute; left: var(--zero); inset-block: -.18rem; border-left: 1px solid #172e3c; }
    @media (max-width: 42rem) {
      .campus li { grid-template-columns: 1fr auto; font-size: .875rem; gap: .5rem; }
      .axis { grid-area: 2 / 1 / 3 / 3; }
    }
    #insights h3 { color: #185e70; margin-top: 1.6rem; }
    #insights table { max-width: 38rem; margin: 1.4rem 0; }
    #insights td { width: auto; }
    #insights td:last-child { background: #def3e9; font-weight: 600; }
    @media (max-width: 24rem) {
      #insights table { font-size: .78rem; }
    }
  </style>
  <link rel="stylesheet" href="explore.css">
  <link rel="stylesheet" href="dashboard.css">
  <script defer src="dashboard.js"></script>
  <script defer src="explore.js"></script>
</head>
<body>
  <main>
DASHBOARD
    <section id="q1">
    <p class="eyebrow">College-town home sales · Q1</p>
    <h2>Which city had the highest median sale price?</h2>
    <p><strong>ANSWER</strong></p>
    <p>Q1 includes INCLUDED sales across CITIES cities and towns, priced from $10,000 to $5,000,000 inclusive. Visitor filters do not affect Q1–Q6.</p>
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
    </section>
QUESTIONS
EXPLORE
INSIGHTS
METHODS
    <p>Source values are as reported, not independently verified against county records. These medians describe the sales in this dataset, not all homes in each city.</p>
    <p><a href="data/college_town_home_sales.csv">Original CSV data</a> · <a href="docs/data_description_sheet.md">Data description and limitations</a></p>
  </main>
  <footer>
    <p>College-town home sales dataset, version 1.0 (2026). University of Illinois-Deloitte Foundation Center for Business Emerging Technologies. Data collected March 2026.</p>
  </footer>
</body>
</html>
'''
for template in ('dashboard', 'methods'):
    page = page.replace(template.upper(), (ROOT / f'scripts/{template}.html').read_text(encoding='utf-8').rstrip())
page = page.replace('INSIGHTS', insights.strip('\n'))
page = page.replace('EXPLORE', (ROOT / 'scripts/explore.html').read_text(encoding='utf-8').rstrip())
page = page.replace('QUESTIONS', questions)
page = page.replace('ANSWER', answer)
page = page.replace('INCLUDED', f'{included:,}').replace('CITIES', str(len(groups))).replace('EXCLUDED', f'{excluded:,}').replace('ROWS', '\n'.join(rows))
(ROOT / 'index.html').write_text(page, encoding='utf-8')
