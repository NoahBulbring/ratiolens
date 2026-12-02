"""RatioLens engine: financial ratios, benchmark scoring, and plain-English interpretation.

Used by the browser app (main.py, via PyScript) and runnable on its own:

    python ratiolens.py --sample
    python ratiolens.py company.json
"""
from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from typing import Callable

INPUT_FIELDS: list[tuple[str, list[tuple[str, str]]]] = [
    ("Balance sheet", [
        ("cash", "Cash & equivalents"),
        ("receivables", "Accounts receivable"),
        ("inventory", "Inventory"),
        ("current_assets", "Total current assets"),
        ("total_assets", "Total assets"),
        ("current_liabilities", "Total current liabilities"),
        ("total_liabilities", "Total liabilities"),
        ("equity", "Shareholders’ equity"),
    ]),
    ("Income statement", [
        ("revenue", "Revenue"),
        ("cogs", "Cost of goods sold"),
        ("op_income", "Operating income (EBIT)"),
        ("interest", "Interest expense"),
        ("net_income", "Net income"),
    ]),
]
FIELD_IDS = [fid for _, fields in INPUT_FIELDS for fid, _ in fields]

# made-up mid-sized company, roughly healthy
SAMPLE: dict[str, float] = {
    "cash": 85000, "receivables": 120000, "inventory": 140000,
    "current_assets": 355000, "total_assets": 720000,
    "current_liabilities": 165000, "total_liabilities": 330000, "equity": 390000,
    "revenue": 1450000, "cogs": 940000, "op_income": 155000,
    "interest": 18000, "net_income": 98000,
}

CATEGORIES = ["Liquidity", "Profitability", "Leverage", "Efficiency"]
INF = math.inf


def div(a: float, b: float) -> float:
    """Division with IEEE semantics (x/0 -> ±inf, 0/0 -> nan), as in the original JavaScript."""
    if b == 0:
        if a == 0 or math.isnan(a):
            return math.nan
        return math.copysign(INF, a) * math.copysign(1, b)
    return a / b


def _fixed(x: float, places: int) -> str:
    return str(Decimal(x).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP))


def fmt_x(v: float) -> str:
    return _fixed(v, 2) + "×"


def fmt_pct(v: float) -> str:
    return _fixed(v * 100, 1) + "%"


def js_round(x: float) -> int:
    """Round half up, like JavaScript's Math.round (Python's round() is half-to-even)."""
    whole = math.floor(x)
    return whole + 1 if x - whole >= 0.5 else whole


def fmt_days(v: float) -> str:
    return f"{js_round(v)} days"


def band_score(v: float, poor: float, good: float) -> float:
    """Score 0 (poor) to 1 (strong), linear between the two bounds.
    For debt ratios good < poor, so the bands get passed (poor, good)
    and the same math works."""
    return max(0.0, min(1.0, (v - poor) / (good - poor)))


@dataclass(frozen=True)
class Ratio:
    cat: str
    name: str
    fmt: Callable[[float], str]
    calc: Callable[[dict[str, float]], float]
    score: Callable[[float], float]
    explain: Callable[[float], str]


RATIOS: list[Ratio] = [
    Ratio("Liquidity", "Current ratio", fmt_x,
          lambda d: div(d["current_assets"], d["current_liabilities"]),
          lambda v: band_score(v, 0.8, 2.0),
          lambda v: "Current assets comfortably cover short-term obligations." if v >= 2
          else "Adequate short-term coverage, but keep an eye on the cushion." if v >= 1.2
          else "Current liabilities are close to (or exceed) current assets — a liquidity squeeze risk."),
    Ratio("Liquidity", "Quick ratio", fmt_x,
          lambda d: div(d["current_assets"] - d["inventory"], d["current_liabilities"]),
          lambda v: band_score(v, 0.5, 1.2),
          lambda v: "Liabilities are covered without needing to sell inventory." if v >= 1
          else "Partial coverage without inventory — workable, not comfortable." if v >= 0.7
          else "Heavy reliance on inventory turning into cash to pay bills."),
    Ratio("Liquidity", "Cash ratio", fmt_x,
          lambda d: div(d["cash"], d["current_liabilities"]),
          lambda v: band_score(v, 0.1, 0.5),
          lambda v: "Strong immediate cash cushion." if v >= 0.5
          else "Reasonable cash on hand for near-term obligations." if v >= 0.2
          else "Thin cash buffer — timing of collections matters a lot."),

    Ratio("Profitability", "Gross margin", fmt_pct,
          lambda d: div(d["revenue"] - d["cogs"], d["revenue"]),
          lambda v: band_score(v, 0.10, 0.40),
          lambda v: "Excellent pricing power or cost control on direct costs." if v >= 0.4
          else "Healthy gross margin for most industries." if v >= 0.25
          else "Thin gross margin — little room for operating costs below the line."),
    Ratio("Profitability", "Operating margin", fmt_pct,
          lambda d: div(d["op_income"], d["revenue"]),
          lambda v: band_score(v, 0.02, 0.15),
          lambda v: "Core operations are strongly profitable." if v >= 0.15
          else "Solid operating profitability." if v >= 0.07
          else "Operations barely cover overhead — margin improvement is priority one."),
    Ratio("Profitability", "Net margin", fmt_pct,
          lambda d: div(d["net_income"], d["revenue"]),
          lambda v: band_score(v, 0.01, 0.10),
          lambda v: "Strong bottom-line conversion of revenue into profit." if v >= 0.10
          else "Respectable net profitability." if v >= 0.05
          else "Very little of each revenue dollar reaches the bottom line."),
    Ratio("Profitability", "Return on equity", fmt_pct,
          lambda d: div(d["net_income"], d["equity"]),
          lambda v: band_score(v, 0.05, 0.20),
          lambda v: "Shareholders are earning an excellent return." if v >= 0.20
          else "Reasonable return on the owners’ capital." if v >= 0.10
          else "Equity is working below typical hurdle rates."),
    Ratio("Profitability", "Return on assets", fmt_pct,
          lambda d: div(d["net_income"], d["total_assets"]),
          lambda v: band_score(v, 0.02, 0.10),
          lambda v: "Assets are generating profit very efficiently." if v >= 0.10
          else "Decent asset productivity." if v >= 0.05
          else "A large asset base is producing little profit."),

    Ratio("Leverage", "Debt-to-equity", fmt_x,
          lambda d: div(d["total_liabilities"], d["equity"]),
          lambda v: band_score(v, 2.5, 0.8),
          lambda v: "Conservative capital structure — more owner money than borrowed." if v <= 1
          else "Moderate leverage; manageable if earnings are steady." if v <= 2
          else "Heavily leveraged — small earnings dips get amplified."),
    Ratio("Leverage", "Debt ratio", fmt_pct,
          lambda d: div(d["total_liabilities"], d["total_assets"]),
          lambda v: band_score(v, 0.75, 0.35),
          lambda v: "Assets are mostly equity-funded." if v <= 0.4
          else "Balanced mix of debt and equity funding." if v <= 0.6
          else "Most of the asset base is financed with debt."),
    Ratio("Leverage", "Interest coverage", fmt_x,
          lambda d: div(d["op_income"], d["interest"]) if d["interest"] > 0 else INF,
          lambda v: 1.0 if v == INF else band_score(v, 1.5, 6),
          lambda v: "No interest expense — nothing to cover." if v == INF
          else "Operating profit covers interest many times over." if v >= 5
          else "Comfortable interest coverage." if v >= 2.5
          else "Earnings barely cover interest — refinancing or rate risk is serious."),

    Ratio("Efficiency", "Asset turnover", fmt_x,
          lambda d: div(d["revenue"], d["total_assets"]),
          lambda v: band_score(v, 0.5, 2.0),
          lambda v: "Every asset dollar generates $2+ of revenue — very efficient." if v >= 2
          else "Typical asset utilization." if v >= 1
          else "Assets are turning over slowly relative to sales."),
    Ratio("Efficiency", "Inventory turnover", fmt_x,
          lambda d: div(d["cogs"], d["inventory"]) if d["inventory"] > 0 else INF,
          lambda v: 1.0 if v == INF else band_score(v, 2, 8),
          lambda v: "No inventory held." if v == INF
          else "Inventory moves fast — low carrying cost and obsolescence risk." if v >= 6
          else "Reasonable inventory velocity." if v >= 4
          else "Stock sits a long time — cash is tied up on the shelf."),
    Ratio("Efficiency", "Days sales outstanding", fmt_days,
          lambda d: d["receivables"] / d["revenue"] * 365 if d["revenue"] > 0 else 0.0,
          lambda v: band_score(v, 75, 30),
          lambda v: "Customers pay quickly — collections are in great shape." if v <= 35
          else "Average collection period; standard net-30/net-45 behaviour." if v <= 55
          else "Receivables take a long time to collect — chase overdue accounts."),
]


def computable(v: float) -> bool:
    return math.isfinite(v) or v == INF


def display(r: Ratio, v: float) -> str:
    if v == INF:
        return "∞"
    return r.fmt(v) if computable(v) else "—"


# TODO: sector benchmarks — a grocer and a SaaS company shouldn't share bands
def analyze(d: dict[str, float]) -> dict:
    """Compute every ratio, score it 0-1, and roll scores up by category and overall."""
    d = {fid: float(d.get(fid, 0) or 0) for fid in FIELD_IDS}
    results = []
    for r in RATIOS:
        value = r.calc(d)
        ok = computable(value)
        results.append({
            "cat": r.cat, "name": r.name, "value": value, "display": display(r, value),
            "score": r.score(value) if ok else 0.0,
            "text": r.explain(value) if ok else "Not computable from the inputs given.",
        })
    by_cat = {}
    for cat in CATEGORIES:
        rs = [x for x in results if x["cat"] == cat]
        by_cat[cat] = {"results": rs, "score": sum(x["score"] for x in rs) / len(rs)}
    health = sum(by_cat[c]["score"] for c in CATEGORIES) / len(CATEGORIES)
    return {"results": results, "by_cat": by_cat, "health": health}


def grade(score: float) -> str:
    # bands are rough on purpose — an A should be hard to get
    if score >= 0.85:
        return "A"
    if score >= 0.7:
        return "B"
    if score >= 0.5:
        return "C"
    if score >= 0.3:
        return "D"
    return "F"


def status(score: float) -> str:
    return "good" if score >= 0.66 else "watch" if score >= 0.4 else "poor"


# ---- CLI --------------------------------------------------------------------

def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Financial ratio analysis with a 0-100 health score.")
    parser.add_argument("file", nargs="?", help="JSON file of figures (keys: " + ", ".join(FIELD_IDS) + ")")
    parser.add_argument("--sample", action="store_true", help="analyze the built-in sample company")
    args = parser.parse_args(argv)
    if not args.file and not args.sample:
        parser.error("give a JSON file of figures, or --sample")

    if args.sample:
        data = SAMPLE
    else:
        with open(args.file, encoding="utf-8") as f:
            data = json.load(f)

    a = analyze(data)
    health = a["health"]
    print(f"Financial health: {js_round(health * 100)}/100  (grade {grade(health)})")
    for cat in CATEGORIES:
        c = a["by_cat"][cat]
        print(f"\n{cat} — grade {grade(c['score'])}")
        for r in c["results"]:
            print(f"  {r['name']:<24} {r['display']:>10}  [{status(r['score']):<5}]  {r['text']}")


if __name__ == "__main__":
    main()
