# RatioLens

Enter balance sheet and income statement figures and get a ratio dashboard: 14 ratios across liquidity, profitability, leverage, and efficiency, each scored against benchmarks and explained, with an overall 0–100 health score.

Live demo: https://noahbulbring.github.io/ratiolens/ — click "Load sample company" to see a full analysis.

![RatioLens screenshot](screenshot.png)

## Ratios

| Category | Ratios |
|---|---|
| Liquidity | Current ratio · Quick ratio · Cash ratio |
| Profitability | Gross margin · Operating margin · Net margin · Return on equity · Return on assets |
| Leverage | Debt-to-equity · Debt ratio · Interest coverage |
| Efficiency | Asset turnover · Inventory turnover · Days sales outstanding |

Each ratio card shows the value, a benchmark meter, a status, and a one-line interpretation. Category grades (A–F) roll up into the health score.

## Run it

Written in Python with no dependencies (standard library only). The web app runs the same Python in your browser via [PyScript](https://pyscript.net), so your figures never leave your machine. The first visit downloads the Python runtime (about 10 MB); after that it's cached.

```bash
git clone https://github.com/NoahBulbring/ratiolens.git
cd ratiolens
python -m http.server 8000   # then open http://localhost:8000
```

PyScript loads the `.py` files over HTTP, so opening `index.html` straight from disk won't work.

### Command line

```bash
python ratiolens.py --sample
python ratiolens.py company.json   # keys: cash, receivables, inventory, current_assets, ...
```

### Tests

```bash
python -m unittest
```

The engine is `ratiolens.py`; `main.py` is the browser UI.

## Notes

Benchmark bands are general-purpose heuristics — healthy values differ by industry (a grocer's margins are not a SaaS company's). Not financial advice.

## License

MIT © Noah Bulbring
