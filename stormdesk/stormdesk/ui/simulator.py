"""Simulator: design a storm, turn the COO's dials, and run the same day under a reactive NOC and under STORMDESK.

Uses the SimPy model in sim/storm_sim.py unchanged (synthetic passengers and crews, assumed storm distributions).
One storm runs both policies in about a second; "Many storms" draws random storms from the same assumptions.
"""

from __future__ import annotations

from dataclasses import asdict

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from stormdesk import config
from stormdesk.sim import storm_sim as S
from stormdesk.ui.theme import BAD, OK, SERIES, WARN, bz, chip, html, tile, tiles

METRICS = [   # field, label, lower is better
    ("cancelled", "Flights cancelled", True), ("late_cancels", "Late cancellations (passengers at the airport)", True),
    ("avoidable_cancels", "Cancelled although it could have flown", True), ("pax_without_seat_today", "Passengers without a seat today", True),
    ("vulnerable_without_seat", "Minors and wheelchair users without a seat", True), ("crews_without_room", "Crew members without a room", True),
    ("first_wave_uncovered", "Tomorrow's first wave uncovered", True), ("pax_delay_hours", "Passenger delay hours", True),
    ("illegal_departures", "Departures beyond crew legal limits", True), ("cost_usd", "Delay + crew-hotel cost, USD (cancellations not priced)", True),
]
POLICY = {"baseline": "Reactive NOC", "stormdesk": "STORMDESK"}


@st.cache_resource(show_spinner="Loading the schedule, crews and passengers…")
def _data() -> S.Data:
    return S.Data()


def _hm(m: int) -> str:
    return f"{m // 60:02d}:{m % 60:02d}"


@st.cache_data(show_spinner=False, max_entries=64)
def run_one(gs_start: int, gs_len: int, into_night: bool, gdp: int, signal: bool, confirm: bool, n_light: int, light_len: int,
            lam: float, closure: str, kind: str = "storm") -> tuple[dict, list[dict]]:
    gs_end = S.DAY_END + 600 if into_night else gs_start + gs_len
    if kind == "outage":                       # no warning, nationwide stop: no departures or arrivals while it lasts
        storm = S.Storm(0, (gs_start, min(gs_end, S.DAY_END)), gs_start, gs_end, 0, signal, [], confirm,
                        kind="outage", forecast=False, blocks_departures=True, overhead=False)
        outs = [asdict(S.Day(_data(), storm, p, lam, closure).run()) for p in ("baseline", "stormdesk")]
        return asdict(storm), outs
    window = (S._m("11:00"), S._m("19:00"))
    span = window[1] - window[0] - light_len
    closures = [(window[0] + int(span * (k + 1) / (n_light + 1)), window[0] + int(span * (k + 1) / (n_light + 1)) + light_len)
                for k in range(n_light)]
    storm = S.Storm(0, window, gs_start, gs_end, gdp, signal, closures, confirm)
    outs = [asdict(S.Day(_data(), storm, p, lam, closure).run()) for p in ("baseline", "stormdesk")]
    return asdict(storm), outs


@st.cache_data(show_spinner=False, max_entries=16)
def run_many(seeds: int, lam: float, closure: str) -> pd.DataFrame:
    return S.simulate(seeds=seeds, start=1000, risk_aversion=lam, data=_data(), closure=closure)


def run_snow(start: int, hours: int, deice: int, n_plow: int, plow_len: int, gdp: int, gs_start: int, gs_len: int,
             into_night: bool, signal: bool, confirm: bool, lam: float, closure: str) -> tuple[dict, list[dict]]:
    """Snow known the day before (SNOW_PARAMS, ASSUMPTION approved by Manu 2026-11-23): deicing on every departure inside
    the snow window, runway closures for plowing spread through it, an inbound delay program and a ground stop."""
    window = (start, start + hours * 60)
    span = window[1] - window[0] - plow_len
    closures = [(window[0] + int(span * (k + 1) / (n_plow + 1)), window[0] + int(span * (k + 1) / (n_plow + 1)) + plow_len)
                for k in range(n_plow)]
    gs_end = S.DAY_END + 600 if into_night else gs_start + gs_len
    storm = S.Storm(0, window, gs_start, gs_end, gdp, signal, closures, confirm, kind="snow", forecast=True,
                    blocks_departures=False, overhead=False, deice=deice)
    outs = [asdict(S.Day(_data(), storm, p, lam, closure).run()) for p in ("baseline", "stormdesk")]
    return asdict(storm), outs


def _timeline(storm: dict) -> None:
    outage = storm.get("kind") == "outage"
    snow = storm.get("kind") == "snow"
    rows = [] if outage else [dict(what="Snow window" if snow else "Storm window", start=storm["window"][0],
                                   end=storm["window"][1], c="Storm")]
    rows.append(dict(what="Nationwide ground stop" if outage else "Ground stop", start=storm["gs_start"],
                     end=min(storm["gs_end"], S.DAY_END), c="FAA"))
    for k, (a, b) in enumerate(storm["closures"]):
        rows.append(dict(what="Runway closed (plowing)" if snow else "Ramp closed (lightning)", start=a, end=b, c="Lightning"))
    df = pd.DataFrame(rows)
    fig = go.Figure()
    colors = {"Storm": "rgba(96,165,250,.55)", "FAA": WARN, "Lightning": BAD}
    for r in df.itertuples():
        fig.add_trace(go.Bar(x=[r.end - r.start], y=[r.what], base=[r.start], orientation="h", marker_color=colors[r.c], showlegend=False,
                             hovertemplate=f"{r.what}: {_hm(r.start)} to {_hm(r.end)}<extra></extra>", marker_line_width=0))
    if storm["signal"]:
        t = storm["gs_start"] + S.STORM_PARAMS["signal_lead_min"]
        fig.add_vline(x=t, line_dash="dot", line_color="#EAF0F8", annotation_text="'extension likely'", annotation_font_color="#EAF0F8")
    ticks = list(range((4 if snow else 6) * 60, 24 * 60 + 1, 120))
    fig.update_layout(height=230, barmode="overlay",
                      title="The outage you designed" if outage else "The snow you designed" if snow else "The storm you designed",
                      xaxis=dict(range=[(3 if snow else 5) * 60, 24 * 60], tickvals=ticks, ticktext=[_hm(t) for t in ticks]),
                      yaxis=dict(categoryorder="array", categoryarray=[c for c in ["Ramp closed (lightning)", "Runway closed (plowing)",
                                                                                   "Nationwide ground stop", "Ground stop", "Snow window",
                                                                                   "Storm window"] if c in set(df.what)]))
    st.plotly_chart(fig, width="stretch")


def _compare(outs: list[dict]) -> None:
    base, sd = outs
    cards = []
    for k, (f, name, low) in enumerate(METRICS):
        b, s = base[f], sd[f]
        better = (s < b) if low else (s > b)
        worse = (s > b) if low else (s < b)
        tone, word = (OK, "better") if better else (BAD, "worse") if worse else ("#7E8BA0", "same")
        fmt = (lambda v: f"{v:,.0f}")
        cards.append(bz(f"<div class='kicker'>{name}</div>"
                        f"<div style='display:flex;flex-wrap:wrap;gap:6px 18px;align-items:baseline;margin-top:6px'>"
                        f"<div><div class='mono' style='font-size:1.5rem;font-weight:700;color:{SERIES['reactive']}'>{fmt(b)}</div><div class='card-d'>Reactive</div></div>"
                        f"<div><div class='mono' style='font-size:1.5rem;font-weight:700;color:{SERIES['stormdesk']}'>{fmt(s)}</div><div class='card-d'>STORMDESK</div></div>"
                        f"<div style='margin-left:auto'>{chip(word, tone)}</div></div>", "rise-s", f"--i:{k}"))
    html("<div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:10px'>" + "".join(cards) + "</div>")
    df = pd.DataFrame([{"policy": POLICY[o["policy"]], "when": w, "n": o[f]} for o in outs
                       for w, f in (("Decided 2 h or more ahead", "cancelled_early"), ("Decided under 2 h (passengers at the airport)", "late_cancels"))])
    fig = px.bar(df, x="n", y="policy", color="when", orientation="h", height=220, barmode="stack",
                 color_discrete_map={"Decided 2 h or more ahead": "#199e70", "Decided under 2 h (passengers at the airport)": "#c98500"},
                 labels={"n": "Cancellations", "policy": "", "when": ""}, title="When each policy cancels")
    fig.update_layout(legend=dict(orientation="h", y=-0.35))
    st.plotly_chart(fig, width="stretch")
    stages = sd.get("avoidable_by_stage") or {}
    if stages:
        st.caption("STORMDESK cancellations that could have flown, by decision: "
                   + ", ".join(f"{k} {v}" for k, v in stages.items()) + ". This is the price of acting early.")


def _many(seeds: int, lam: float, closure: str) -> None:
    with st.status(f"Simulating {seeds} storms under both policies…", expanded=False) as s:
        df = run_many(seeds, lam, closure)
        s.update(label=f"{seeds} storms simulated", state="complete")
    df["Policy"] = df.policy.map(POLICY)
    summ = df.groupby("Policy")[[m[0] for m in METRICS]].mean().T
    summ.index = [dict((m[0], m[1]) for m in METRICS)[i] for i in summ.index]
    summ["Change"] = (summ["STORMDESK"] - summ["Reactive NOC"]) / summ["Reactive NOC"].replace(0, float("nan"))
    st.dataframe(summ[["Reactive NOC", "STORMDESK", "Change"]], width="stretch",
                 column_config={"Reactive NOC": st.column_config.NumberColumn(format="%.1f"), "STORMDESK": st.column_config.NumberColumn(format="%.1f"),
                                "Change": st.column_config.NumberColumn(format="percent")})
    a, b = st.columns(2)
    for col, f, title in ((a, "cost_usd", "Delay + hotel cost per storm day (USD)"), (b, "late_cancels", "Late cancellations per storm day")):
        fig = px.box(df, x="Policy", y=f, color="Policy", points="all", height=320, title=title,
                     color_discrete_map={"Reactive NOC": SERIES["reactive"], "STORMDESK": SERIES["stormdesk"]}, labels={f: "", "Policy": ""})
        fig.update_layout(showlegend=False)
        col.plotly_chart(fig, width="stretch")


CASE_VALUES = {"sim_kind": "Thunderstorm", "sim_gs": S._m("12:20"), "sim_night": True, "sim_len": 180, "sim_gdp": 47, "sim_light": 2, "sim_llen": 30,
               "sim_signal": True, "sim_confirm": True}
# 13 Nov 2026: nationwide stop from 14:54 Central for about 265 min, no weather (CNBC, Wikipedia). It ended on its own,
# so no "extension likely" update.
NOV13_VALUES = {"sim_kind": "Systems outage", "sim_out_gs": S._m("14:50"), "sim_out_night": False, "sim_out_len": 265,
                "sim_signal": False, "sim_confirm": False}
OUTAGE_DEFAULTS = {"sim_out_gs": S._m("14:50"), "sim_out_night": False, "sim_out_len": 265}
# Snow: the middle of each approved SNOW_PARAMS range (ASSUMPTION, no source; approved by Manu 2026-11-23)
SNOW_DEFAULTS = {"sim_snow_start": S._m("05:00"), "sim_snow_hours": 8, "sim_snow_deice": 25, "sim_snow_plow": 3, "sim_snow_plen": 45,
                 "sim_snow_gdp": 90, "sim_snow_gs": S._m("09:00"), "sim_snow_night": False, "sim_snow_len": 120,
                 "sim_snow_signal": False, "sim_snow_confirm": False}


def _preset(values: dict) -> None:
    st.session_state.update(values)


def render() -> None:
    st.title("Storm simulator")
    html(bz("<div class='big' style='font-size:1.45rem'>Design a storm and see both control centers handle the same day.</div>"
            "<div class='lead'>Same flights, crews and passengers for both. Reactive NOC decides as things happen; STORMDESK plans "
            "ahead with the solvers. Synthetic data and assumed storm behaviour: this compares policies, it does not forecast.</div>",
            "lv-banner rise"))
    mode = st.segmented_control("Mode", ["One storm", "Many storms"], default="One storm", key="sim_mode", label_visibility="collapsed")
    lam_default = float(config.PLAYBOOK.risk_aversion)
    if mode == "Many storms":
        c1, c2, c3 = st.columns(3)
        seeds = c1.select_slider("Storms", options=[10, 20, 30, 50], value=20)
        lam = c2.slider("Risk dial λ", 0.0, 1.6, lam_default, 0.2, help="Higher: cancel risky flights sooner.")
        closure = c3.segmented_control("Closure plan", ["staged", "full"], default="staged",
                                       help="Staged cancels the next 3 h first and waits for confirmation.") or "staged"
        _many(seeds, lam, closure)
        return
    for k, v in {**CASE_VALUES, **OUTAGE_DEFAULTS, **SNOW_DEFAULTS}.items():
        st.session_state.setdefault(k, v)
    b1, b2, b3 = st.columns([1.2, 1, 2.2], vertical_alignment="center")
    b1.button("Nov 13 ground stop", icon=":material/history:", on_click=_preset, args=(NOV13_VALUES,), width="stretch",
              help="Loads a scenario inspired by the real nationwide FAA ground stop of 13 November 2026")
    b2.button("Back to the case", on_click=_preset, args=(CASE_VALUES,), width="stretch")
    on_nov13 = all(st.session_state.get(k) == v for k, v in NOV13_VALUES.items())
    if on_nov13:
        b3.caption("Systems outage inspired by the 13 Nov 2026 nationwide FAA ground stop (communications failure, from 14:54 "
                   "Central for about 4 h 25 min; CNBC, Wikipedia). Not a reconstruction: synthetic flights, and nothing is known "
                   "about Southwest at MCI that day.")
    kind = st.segmented_control("Event", ["Thunderstorm", "Systems outage", "Snow"], key="sim_kind",
                                help="Thunderstorm: forecast the day before. Systems outage: no warning, a nationwide stop. "
                                     "Snow: forecast the day before, deicing and plowing all morning.") or "Thunderstorm"
    if kind == "Snow":
        with st.container(border=True):
            c1, c2, c3, c4 = st.columns(4)
            start = c1.select_slider("Snow starts", options=list(range(S._m("04:00"), S._m("06:00") + 1, 15)), key="sim_snow_start",
                                     format_func=_hm, help="Assumed 05:00, plus or minus one hour.")
            hours = c1.slider("Snow lasts (h)", 4, 12, key="sim_snow_hours")
            deice = c2.slider("Deicing per departure (min)", 15, 40, step=5, key="sim_snow_deice",
                              help="Added to every departure inside the snow window. Assumed 15-40 min.")
            gdp = c2.slider("FAA inbound delay (min)", 45, 150, step=15, key="sim_snow_gdp")
            n_plow = c3.slider("Runway closures for plowing", 0, 4, key="sim_snow_plow")
            plen = c3.slider("Each lasts (min)", 30, 60, step=5, key="sim_snow_plen")
            gs = c4.select_slider("Ground stop starts", options=list(range(S._m("07:00"), S._m("11:00") + 1, 15)), key="sim_snow_gs",
                                  format_func=_hm)
            into_night = c4.toggle("Stop lasts into the night", key="sim_snow_night")
            gs_len = _length(c4, into_night, "sim_snow_len", 120, 15, "Assumed 60-180 min.")
            d1, d2, d3, d4 = st.columns(4)
            signal = d1.toggle("'Extension likely' update arrives", key="sim_snow_signal")
            confirm = d2.toggle("A second update confirms it", key="sim_snow_confirm")
            lam = d3.slider("Risk dial λ", 0.0, 1.6, lam_default, 0.2, help="Higher: cancel risky flights sooner.")
            closure = d4.segmented_control("Closure plan", ["staged", "full"], default="staged") or "staged"
        st.caption("Snow parameters are assumptions (approved for the demo, no source yet). Change anything and the day re-runs.")
        storm, outs = run_snow(start, hours, deice, n_plow, plen, gdp, gs, gs_len, into_night, signal, confirm, lam, closure)
        _timeline(storm)
        _result(outs)
        return
    if kind == "Systems outage":
        with st.container(border=True):
            c1, c2, c3 = st.columns([1, 1, 1.4])
            gs_start = c1.select_slider("Stop starts", options=list(range(S._m("13:00"), S._m("17:00") + 1, 10)), key="sim_out_gs",
                                        format_func=_hm, help="13 Nov 2026: 14:54 Central.")
            into_night = c2.toggle("Stop lasts into the night", key="sim_out_night")
            gs_len = _length(c2, into_night, "sim_out_len", 265, 5, "13 Nov 2026: about 265 min.")
            c3.caption("No forecast the day before, so STORMDESK cannot plan ahead or call reserves in the morning. No lightning "
                       "and no inbound delay program. While the stop lasts nothing departs or arrives.")
            d1, d2, d3, d4 = st.columns(4)
            signal = d1.toggle("'Extension likely' update arrives", key="sim_signal")
            confirm = d2.toggle("A second update confirms it", key="sim_confirm")
            lam = d3.slider("Risk dial λ", 0.0, 1.6, lam_default, 0.2, help="Higher: cancel risky flights sooner.")
            closure = d4.segmented_control("Closure plan", ["staged", "full"], default="staged") or "staged"
        st.caption(f"Nationwide stop at {_hm(gs_start)}. Change anything and the day re-runs.")
        storm, outs = run_one(gs_start, gs_len, into_night, 0, signal, confirm, 0, 30, lam, closure, "outage")
        _timeline(storm)
        _result(outs)
        return
    with st.container(border=True):
        c1, c2, c3, c4 = st.columns(4)
        gs_start = c1.select_slider("Ground stop starts", options=list(range(S._m("11:00"), S._m("14:00") + 1, 10)), key="sim_gs",
                                    format_func=_hm, help="12:20 in the case.")
        into_night = c2.toggle("Stop lasts into the night", key="sim_night")
        gs_len = _length(c2, into_night, "sim_len", 270, 30, None)
        gdp = c3.slider("FAA inbound delay before the stop (min)", 30, 120, step=1, key="sim_gdp", help="Keynote: average 47, potential 90-120.")
        n_light = c4.slider("Lightning closures of the ramp", 0, 4, key="sim_light")
        light_len = c4.slider("Each lasts (min)", 20, 45, step=5, key="sim_llen")
        d1, d2, d3, d4 = st.columns(4)
        signal = d1.toggle("'Extension likely' update arrives", key="sim_signal")
        confirm = d2.toggle("A second update confirms it", key="sim_confirm")
        lam = d3.slider("Risk dial λ", 0.0, 1.6, lam_default, 0.2, help="Higher: cancel risky flights sooner.")
        closure = d4.segmented_control("Closure plan", ["staged", "full"], default="staged") or "staged"
    st.caption(f"Ground stop at {_hm(gs_start)}. " + ("False alarm: the update says the stop will extend but it ends. "
               if signal and not into_night else "") + "Change anything and the day re-runs.")
    storm, outs = run_one(gs_start, gs_len, into_night, gdp, signal, confirm, n_light, light_len, lam, closure)
    _timeline(storm)
    _result(outs)


def _length(col, into_night: bool, key: str, default: int, step: int, help_text):
    """Stop length: hidden (not greyed out) when the stop lasts into the night; the value is kept for when it comes back."""
    if into_night:
        st.session_state[key] = st.session_state.get(key, default)       # re-assign so Streamlit keeps the hidden value
        col.caption("It lasts into the night, so no length applies.")
        return st.session_state[key]
    return col.slider("Otherwise it lasts (min)", 60, 420, step=step, key=key, help=help_text)


def _result(outs: list[dict]) -> None:
    base, sd = outs
    html(tiles([tile(int(base["cancelled"]), "Reactive: cancelled", 0), tile(int(sd["cancelled"]), "STORMDESK: cancelled", 1),
                tile(int(sd["late_cancels"]) - int(base["late_cancels"]), "Change in late cancellations", 2,
                     tone="ok" if sd["late_cancels"] < base["late_cancels"] else ""),
                tile(("+" if base["cost_usd"] >= sd["cost_usd"] else "-") + f"${abs(base['cost_usd'] - sd['cost_usd']):,.0f}",
                     "Delay + hotel saving (cancellations not priced)", 3, tone="ok" if sd["cost_usd"] < base["cost_usd"] else "bad")]))
    _compare(outs)
