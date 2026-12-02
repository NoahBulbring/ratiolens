"""Browser UI for RatioLens. Runs in the page via PyScript (Python compiled to WebAssembly).
All analysis happens in the browser — nothing is uploaded."""
import math

from pyodide.ffi import create_proxy
from pyscript import document

from ratiolens import CATEGORIES, FIELD_IDS, INPUT_FIELDS, SAMPLE, analyze, grade, js_round, status

_proxies = []  # keep event-handler proxies alive for the life of the page


def el(id_):
    return document.getElementById(id_)


def on(target, event, fn):
    proxy = create_proxy(fn)
    _proxies.append(proxy)
    target.addEventListener(event, proxy)


def build_inputs():
    wrap = el("inputs")
    for group, fields in INPUT_FIELDS:
        h = document.createElement("h3")
        h.className = "group-title"
        h.textContent = group
        wrap.appendChild(h)
        for fid, label in fields:
            div = document.createElement("div")
            div.className = "field"
            div.innerHTML = (
                f'<label for="{fid}">{label}</label>'
                f'<div class="money"><span>$</span><input type="number" id="{fid}" value="0" step="1000" /></div>'
            )
            wrap.appendChild(div)
    on(wrap, "input", render)


def read_inputs() -> dict:
    d = {}
    for fid in FIELD_IDS:
        try:
            d[fid] = float(el(fid).value)
        except ValueError:
            d[fid] = 0.0
    return d


def set_inputs(values: dict):
    for fid in FIELD_IDS:
        el(fid).value = str(values.get(fid, 0))
    render()


def draw_gauge(score: float):
    circumference = 2 * math.pi * 52
    el("gauge-arc").style.strokeDasharray = f"{circumference * score} {circumference}"
    el("gauge-num").textContent = str(js_round(score * 100))
    el("gauge-grade").textContent = grade(score)


def ratio_card(r: dict) -> str:
    return f"""
        <div class="ratio-card {status(r['score'])}">
          <div class="ratio-top">
            <span class="ratio-name">{r['name']}</span>
            <span class="ratio-value">{r['display']}</span>
          </div>
          <div class="meter"><div style="width:{js_round(r['score'] * 100)}%"></div></div>
          <p class="ratio-text">{r['text']}</p>
        </div>"""


def render(_event=None):
    d = read_inputs()
    # nothing entered yet, keep the dashboard hidden
    has_data = d["revenue"] > 0 or d["total_assets"] > 0
    el("empty-note").hidden = has_data
    el("dashboard").hidden = not has_data
    if not has_data:
        return

    a = analyze(d)
    draw_gauge(a["health"])

    el("cat-scores").innerHTML = "".join(
        f"""<div class="cat-chip {status(s)}">
          <span class="cat-name">{c}</span><span class="cat-grade">{grade(s)}</span>
          <div class="cat-bar"><div style="width:{js_round(s * 100)}%"></div></div>
        </div>"""
        for c in CATEGORIES
        for s in [a["by_cat"][c]["score"]]
    )
    el("ratio-groups").innerHTML = "".join(
        f'<h2 class="sub">{c}</h2><div class="ratio-grid">'
        + "".join(ratio_card(r) for r in a["by_cat"][c]["results"])
        + "</div>"
        for c in CATEGORIES
    )


build_inputs()
on(el("sample"), "click", lambda _e: set_inputs(SAMPLE))
# TODO: let users save a company and come back to it
on(el("reset"), "click", lambda _e: set_inputs({}))
render()
for btn in ("sample", "reset"):
    el(btn).disabled = False
el("empty-note").textContent = "Enter figures on the left — or load the sample company — to see the dashboard."
