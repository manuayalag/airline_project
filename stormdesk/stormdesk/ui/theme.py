"""STORMDESK visual system: one dark operations theme for every page.

Tokens follow three rules (from the dataviz and better-ui skills):
- One accent (emerald) for interface; status colours (ok / warn / bad / info) only for state, always with a label.
- Chart series use the validated categorical order: STORMDESK = slot 1 (blue), reactive NOC = slot 2 (orange).
- Motion explains a change (entry of a new event, a number moving, a flight flipping) and is off under
  prefers-reduced-motion. Entrances: 300 ms ease-out, 100 ms stagger, 4 px blur, 12 px rise. Press: scale .96.
"""

from __future__ import annotations

from html import escape

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

INK, DIM, MUTED, LINE = "#EAF0F8", "#A9B6C9", "#7E8BA0", "rgba(255,255,255,.09)"
SURFACE, PANEL = "#070B14", "#0F1626"
ACCENT = "#34D399"
OK, WARN, BAD, INFO = "#34D399", "#F59E0B", "#F87171", "#60A5FA"
SERIES = {"stormdesk": "#3987e5", "reactive": "#d95926", "third": "#199e70"}   # dataviz dark slots 1-3
LEVEL_COLORS = {"watch": "#60A5FA", "gdp": "#EAB308", "ground_stop": "#F59E0B", "closure_risk": "#F87171", "recovery": "#34D399"}

CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;700&display=swap');
@property --n {syntax:'<integer>'; initial-value:0; inherits:false}
:root {--ease:cubic-bezier(0.2,0,0,1); --line:rgba(255,255,255,.09); --ink:#EAF0F8; --dim:#A9B6C9; --ok:#34D399; --warn:#F59E0B; --bad:#F87171; --info:#60A5FA}
html, body, [data-testid="stApp"] {font-family:'Plus Jakarta Sans',system-ui,sans-serif}
[data-testid="stApp"] {background:#070B14 !important}   /* flat ground: no decorative glows (UI review 2026-11-22) */
[data-testid="stHeader"] {background:transparent !important}
[data-testid="stSidebar"] {background:#0B111E !important;border-right:1px solid var(--line)}
.block-container {padding-top:1.6rem}
[data-testid="stMain"] h1 {font-size:2rem !important;font-weight:800;letter-spacing:-.02em}
[data-testid="stMain"] h2 {font-size:1.35rem !important;font-weight:700;letter-spacing:-.01em;padding-top:.6rem}
[data-testid="stMain"] h3 {font-size:1.1rem !important;font-weight:700}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {color:var(--dim) !important;opacity:1 !important}
[data-testid="stMain"] button {transition:scale 150ms ease-out, background-color 150ms ease-out}
[data-testid="stMain"] button:not(:disabled):active {scale:.96}
[data-testid="stBaseButton-primary"] p, [data-testid="stBaseButton-primary"] span {color:#0B111E !important;font-weight:700}
code, .mono {font-family:'JetBrains Mono',Consolas,monospace}

@keyframes rise {from {opacity:0;filter:blur(4px);transform:translateY(12px)} to {opacity:1;filter:blur(0);transform:none}}
@keyframes cnt {from {--n:var(--from)} to {--n:var(--to)}}
@keyframes flip {0% {transform:rotateX(90deg);opacity:.2} 60% {transform:rotateX(-12deg);opacity:1} 100% {transform:none}}
@keyframes flash {0% {background:rgba(245,158,11,.38)} 100% {background:transparent}}
@keyframes ring {0% {transform:scale(1);opacity:.55} 100% {transform:scale(1.07);opacity:0}}
@keyframes bolt {0%,90%,100% {opacity:0} 91% {opacity:.5} 92% {opacity:.05} 93.5% {opacity:.38} 96% {opacity:0}}
@keyframes dash {to {background-position:-24px 0}}
@keyframes grow {from {transform:scaleX(0)} to {transform:scaleX(1)}}
.rise {animation:rise 300ms ease-out both;animation-delay:calc(var(--i,0) * 100ms)}
.rise-s {animation:rise 300ms ease-out both;animation-delay:calc(200ms + var(--i,0) * 45ms)}

.bz {background:rgba(255,255,255,.035);border:1px solid var(--line);border-radius:22px;padding:6px;box-shadow:0 18px 40px -22px rgba(0,0,0,.65)}
.bz > .in {border-radius:16px;background:linear-gradient(180deg,rgba(255,255,255,.055),rgba(255,255,255,.02));
  box-shadow:inset 0 1px 0 rgba(255,255,255,.10);padding:14px 16px;position:relative;overflow:hidden}
.chip {display:inline-flex;align-items:center;gap:6px;padding:3px 11px;border-radius:999px;font-weight:700;font-size:.74rem;letter-spacing:.06em;
  color:#0B111E;background:var(--c)}
.chip.ghost {background:transparent;color:var(--ink);box-shadow:inset 0 0 0 1px var(--c)}
.kicker {font-size:.78rem;color:var(--dim);font-weight:600;letter-spacing:.04em}
.lead {font-size:1.05rem;line-height:1.5;color:#D5DEEA;max-width:76ch}
.big {font-size:1.85rem;font-weight:800;letter-spacing:-.02em;line-height:1.12;margin:8px 0;color:var(--ink)}

.tiles {display:grid;grid-template-columns:repeat(var(--cols,5),1fr);gap:10px;margin-bottom:16px}
.tile .in {padding:12px 14px}
.tile .n {font-size:2.05rem;font-weight:800;line-height:1.05;color:var(--ink);font-variant-numeric:tabular-nums;letter-spacing:-.02em}
.tile .n.txt {font-size:1.35rem;line-height:1.2;padding-top:6px}
.tile .l {font-size:.8rem;color:var(--dim);margin-top:2px}
.tile.ok .n {color:var(--ok)} .tile.bad .n {color:var(--bad)} .tile.warn .n {color:var(--warn)}
.cnt {--n:var(--to);animation:cnt 900ms var(--ease) both;counter-reset:v var(--n)}
.cnt::after {content:counter(v)}

.sec {font-size:1.02rem;font-weight:700;margin:6px 0 8px 2px;color:var(--ink)}
.card-n {font-weight:700;color:var(--ink);font-size:.95rem;display:flex;align-items:center;gap:8px}
.card-d {font-size:.87rem;color:#C9D4E3;margin-top:5px;line-height:1.42}
.foot {color:var(--dim);font-size:.8rem;margin-top:10px}
.bar {height:8px;border-radius:4px;background:var(--c);transform-origin:left;animation:grow 700ms var(--ease) both}
.ask {border-left:4px solid var(--c,#F59E0B)}

/* Live Demo */
.lv-banner {margin:2px 0 14px 0}
.lv-banner.storm .in::before {content:'';position:absolute;inset:0;background:radial-gradient(600px 220px at 70% 0,rgba(255,255,255,.9),transparent 70%);
  opacity:0;animation:bolt 7s linear infinite;pointer-events:none}
.lv-banner .t {display:flex;flex-wrap:wrap;gap:10px;align-items:center}
.lv-pipe {display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin:0 0 16px 0}
.lv-node {border:1px solid var(--line);border-radius:999px;padding:6px 14px;font-size:.82rem;color:var(--ink);background:rgba(255,255,255,.04)}
.lv-node b {font-size:1rem;margin-right:6px}
.lv-node.on {border-color:rgba(52,211,153,.55);background:rgba(52,211,153,.10)}
.lv-node.ask {border-color:rgba(245,158,11,.6);background:rgba(245,158,11,.10)}
.lv-link {width:26px;height:2px;border-radius:2px;background:repeating-linear-gradient(90deg,var(--dim) 0 6px,transparent 6px 12px);
  background-size:24px 2px;animation:dash 1s linear infinite;opacity:.7}
.lv-board {max-height:600px;overflow-y:auto;font-family:'JetBrains Mono',Consolas,monospace;padding:4px 6px}
.lv-row {display:grid;grid-template-columns:54px 52px 50px 1fr;gap:6px;align-items:center;padding:5px 6px;border-radius:8px;color:#F6D98A;font-size:.9rem}
.lv-row + .lv-row {border-top:1px solid rgba(255,255,255,.05)}
.lv-row.h {color:#8EA0BA;font-size:.72rem;position:sticky;top:0;background:#0F1626;z-index:2}
.lv-row.chg {animation:flash 1.6s ease-out both}
.lv-st {font-weight:700;font-size:.76rem;padding:2px 9px;border-radius:6px;justify-self:start;letter-spacing:.04em}
.lv-row.chg .lv-st {animation:flip 500ms var(--ease) both}
.st-departed {background:rgba(52,211,153,.18);color:#6EE7B7;box-shadow:inset 0 0 0 1px rgba(52,211,153,.4)}
.st-cancelled {background:rgba(248,113,113,.18);color:#FCA5A5;box-shadow:inset 0 0 0 1px rgba(248,113,113,.45)}
.st-swap {background:rgba(96,165,250,.18);color:#93C5FD;box-shadow:inset 0 0 0 1px rgba(96,165,250,.45)}
.st-sched {background:rgba(246,217,138,.14);color:#F6D98A;box-shadow:inset 0 0 0 1px rgba(246,217,138,.35)}
.st-held {background:rgba(245,158,11,.18);color:#FCD34D;box-shadow:inset 0 0 0 1px rgba(245,158,11,.45)}
.grid2 {display:grid;grid-template-columns:1fr 1fr;gap:10px}
.agent {position:relative}
.agent .in {min-height:96px;padding:11px 13px}
.agent.idle {opacity:.72} .agent.idle .card-d {color:var(--dim)}
.agent.on::after {content:'';position:absolute;inset:-1px;border-radius:22px;border:1.5px solid var(--ok);animation:ring 1.8s ease-out infinite;pointer-events:none}
.agent.on .in {background:linear-gradient(180deg,rgba(52,211,153,.13),rgba(52,211,153,.03))}
.live {width:9px;height:9px;border-radius:50%;background:var(--dim);flex:none}
.on .live {background:var(--ok)}
.human .in {border-left:5px solid var(--c)}

/* legacy pages */
.lvl {display:inline-block;padding:5px 11px;border-radius:999px;margin:0 6px 6px 0;font-weight:700;font-size:.8rem;color:var(--ink);
      background:transparent;box-shadow:inset 0 0 0 1.5px var(--c)}
.lvl.on {color:#0B111E;background:var(--c)}
.note {border-left:4px solid #34D399;padding:8px 12px;margin:6px 0;background:rgba(52,211,153,.07);border-radius:8px}
.note.t {border-left-color:#7E8BA0;background:rgba(255,255,255,.04)}
.small {color:var(--dim);font-size:.85rem}
.delta {border:1px solid var(--line);border-left:4px solid var(--info);background:rgba(255,255,255,.04);padding:8px 12px;border-radius:8px;margin:4px 0 10px 0}

@media (max-width:900px) {.tiles {grid-template-columns:repeat(2,1fr)} .grid2 {grid-template-columns:1fr}}
@media (prefers-reduced-motion:reduce) {
  .rise,.rise-s,.cnt,.lv-row.chg,.lv-row.chg .lv-st,.bar {animation:none !important}
  .agent.on::after,.lv-banner.storm .in::before,.lv-link {animation:none !important}
}
</style>"""


# On phones Streamlit folds the top navigation into a sidebar list whose <ul> holds <div> section headers, which breaks
# list semantics (axe: list, listitem). Mark those wrappers as presentational; the links inside stay real links.
NAV_A11Y = """<script>
(() => {
  const fix = () => document.querySelectorAll('[data-testid="stSidebarNavItems"]').forEach((ul) => {
    if (ul.getAttribute('role') === 'none') return
    ul.setAttribute('role', 'none')
    ul.querySelectorAll('li').forEach((li) => li.setAttribute('role', 'none'))
  })
  fix()
  if (!window.__navA11y) { window.__navA11y = new MutationObserver(fix); window.__navA11y.observe(document.body, { childList: true, subtree: true }) }
})()
</script>"""


def inject() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
    st.html(NAV_A11Y, unsafe_allow_javascript=True)


def bz(inner: str, cls: str = "", style: str = "") -> str:
    """Double-bezel card: outer tray + inner glass (inner radius 16 = outer 22 - padding 6)."""
    return f"<div class='bz {cls}' style='{style}'><div class='in'>{inner}</div></div>"


def chip(text: str, color: str, ghost: bool = False) -> str:
    return f"<span class='chip {'ghost' if ghost else ''}' style='--c:{color}'>{escape(text)}</span>"


def tile(value, label: str, i: int = 0, prev=None, tone: str = "") -> str:
    """Stat tile. Integers count up from `prev` (CSS @property); other values render as text."""
    if isinstance(value, int) and not isinstance(value, bool):
        n = f"<div class='n cnt' style='--from:{prev if prev is not None else value};--to:{value}' role='img' aria-label='{value}'></div>"
    else:
        n = f"<div class='n txt'>{escape(str(value))}</div>"
    return bz(f"{n}<div class='l'>{escape(label)}</div>", f"tile rise {tone}", f"--i:{i}")


def tiles(items: list[str], cols: int | None = None) -> str:
    return f"<div class='tiles' style='--cols:{cols or len(items)}'>" + "".join(items) + "</div>"


def html(s: str) -> None:
    st.markdown(s, unsafe_allow_html=True)


def _template() -> go.layout.Template:
    t = go.layout.Template()
    t.layout = go.Layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                         font=dict(family="Plus Jakarta Sans, system-ui, sans-serif", color=DIM, size=13),
                         colorway=[SERIES["stormdesk"], SERIES["reactive"], SERIES["third"], "#c98500", "#d55181"],
                         xaxis=dict(gridcolor="rgba(255,255,255,.06)", zerolinecolor="rgba(255,255,255,.12)", linecolor=LINE),
                         yaxis=dict(gridcolor="rgba(255,255,255,.06)", zerolinecolor="rgba(255,255,255,.12)", linecolor=LINE),
                         hoverlabel=dict(bgcolor=PANEL, bordercolor="rgba(255,255,255,.18)", font=dict(color=INK)),
                         legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color=INK)),
                         margin=dict(l=10, r=10, t=36, b=10), title=dict(font=dict(color=INK, size=15)))
    return t


pio.templates["stormdesk"] = _template()
pio.templates.default = "plotly_dark+stormdesk"
