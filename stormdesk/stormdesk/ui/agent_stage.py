"""Agents at work: a 2D plan of MCI (OpenStreetMap geometry) with every agent as a station over the area it serves and
the cycle's messages travelling between them as packets. Playback runs in the browser (a Streamlit custom component v2),
so stepping or playing never reruns the page.

Design rules kept from the 3D map (tests pin them): hub and spoke, only the Orchestrator asks people, people answer to
the Approval Gate. Shape and colour carry the same meaning everywhere in the app and the film:
  AI agent = circle, green · person = rounded square, amber · code service = diamond, blue · human-only = red.
Positions are SCHEMATIC (above the area each agent serves) and labelled so; the messages are real data from the run.
"""

from __future__ import annotations

import hashlib
import json
import math

import streamlit as st

from stormdesk.ui import agent_map, airport

W, H = 1200, 800
CODE, AI, HUMAN, BAD, MUTE = "#60A5FA", "#34D399", "#F59E0B", "#F87171", "#A9B6C9"
TYPE_INFO = {"Event": ("new event", CODE), "Delegation": ("asks", AI), "Report": ("reports", AI), "Proposal": ("proposes", AI),
             "ApprovalRequest": ("asks for approval", HUMAN), "Decision": ("decides", HUMAN), "Notice": ("sends a notice", MUTE),
             "HumanOnly": ("human only", BAD)}


# ---------------------------------------------------------------- geometry (cached: the airport never moves)

SVC_SHORT = {"event_monitor": "Event monitor", "gate": "Approval Gate", "audiences": "Staff and vendors"}
HUB = (600, 470)                      # the Orchestrator sits on the terminal, in the middle of the map
RING = (455, 228)                     # ellipse the specialists stand on (rx, ry)


@st.cache_data(show_spinner=False)
def _plan() -> dict:
    """The airport drawn big and centred on the terminal; everything is projected around the hub."""
    g = airport.geo()
    term = g["terminal"][0]["polygon"]
    apron = max((a for a in g["aprons"] if a["name"] == "Passenger apron"), key=lambda a: len(a["polygon"]))
    pts = term + apron["polygon"]
    lon0 = sum(p[0] for p in term) / len(term)
    lat0 = sum(p[1] for p in term) / len(term)
    kx = 111320 * math.cos(math.radians(lat0))
    span = max(max(abs((p[0] - lon0) * kx) for p in pts), max(abs((p[1] - lat0) * 110540) for p in pts) * 1.6)
    s = 470 / span                                     # apron and terminal fill most of the frame

    def P(lon, lat):
        return [round(HUB[0] + (lon - lon0) * kx * s, 1), round(HUB[1] - (lat - lat0) * 110540 * s, 1)]

    def path(points):
        return "M" + " L".join(f"{x},{y}" for x, y in (P(*p) for p in points))

    base = {
        "aprons": [{"d": path(a["polygon"]) + " Z", "pax": a["name"] == "Passenger apron"} for a in g["aprons"]],
        "taxi": [{"d": path(t["path"]), "w": round(max(3.0, 20 * s), 1)} for t in g["taxiways"]],
        "runways": [{"d": path(r["path"]), "w": round(max(10.0, r["width_m"] * s), 1), "ref": r["ref"]} for r in g["runways"]],
        "terminal": path(term) + " Z",
        "bridges": [path(b["path"]) for b in g["jet_bridges"]],
        "gates": [{"p": P(x["lon"], x["lat"]), "ref": x["ref"]} for x in g["gates"]],
    }
    return {"base": base, "origin": (lon0, lat0, kx)}


# Specialists grouped the way the airline is organised (IMPLEMENTATION_PLAN 3: seven core agents, three on call, one
# passenger chat). Groups sit clockwise from the top right; a gap at the top keeps the gate line clear.
GROUPS = [("Operations", ["aircraft_route", "scheduling", "crew_legality", "maintenance"]),
          ("Passengers", ["customer_service", "passenger_assistant", "communications"]),
          ("Control", ["compliance", "finance", "legal", "logistics"])]
ON_CALL = {"finance", "legal", "logistics", "passenger_assistant"}       # finance, legal, logistics on call; the chat is the front door
TOP_GAP, GROUP_GAP = 40, 18                                            # degrees


def _ring_point(deg: float, scale: float = 1.0) -> list[float]:
    a = math.radians(deg)                                               # 0 = top, clockwise
    return [round(HUB[0] + RING[0] * scale * math.sin(a), 1), round(HUB[1] - RING[1] * scale * math.cos(a), 1)]


def _layout(agents: list[str]) -> tuple[dict, list[dict]]:
    """Angle for every specialist (group by group, evenly spaced) and one arc plus label per group."""
    known = {k for _, ks in GROUPS for k in ks}
    groups = [(g, [k for k in ks if k in agents]) for g, ks in GROUPS]
    extra = [k for k in agents if k not in known]                        # an agent added later joins Control
    groups[-1] = (groups[-1][0], groups[-1][1] + sorted(extra))
    groups = [(g, ks) for g, ks in groups if ks]
    n = sum(len(ks) for _, ks in groups)
    step = (360 - TOP_GAP - GROUP_GAP * (len(groups) - 1)) / max(n, 1)
    ang, deg, arcs = {}, TOP_GAP / 2, []
    for g, ks in groups:
        a0 = deg
        for k in ks:
            ang[k] = deg + step / 2
            deg += step
        a1 = deg
        pts = [_ring_point(a0 + (a1 - a0) * i / 24, 1.0) for i in range(25)]
        mid = (a0 + a1) / 2
        lx, ly = _ring_point(mid, 1.38 if abs(math.cos(math.radians(mid))) > 0.8 else 1.24)   # clear of the labels below
        arcs.append({"name": g, "d": "M" + " L".join(f"{x},{y}" for x, y in pts), "label": [min(W - 80, max(80, lx)), ly]})
        deg += GROUP_GAP
    return ang, arcs


def _stations(plan, keys: set[str]) -> list[dict]:
    """The Orchestrator in the middle; specialists on a ring around it, grouped by department; code services at fixed
    places; people on a rail at the top (only the Orchestrator asks them, and they answer to the Approval Gate)."""
    agents = [k for k in keys if agent_map.kind(k) == "agent" and k != "orchestrator"]
    ang, _ = _layout(agents)
    out = [{"k": "orchestrator", "kind": "agent", "name": agent_map.name("orchestrator"), "short": "Orchestrator", "p": list(HUB)}]
    for k in agents:
        out.append({"k": k, "kind": "agent", "name": agent_map.name(k), "short": agent_map.short(k), "p": _ring_point(ang[k]),
                    "oncall": k in ON_CALL})
    svc = {"gate": [HUB[0], 196], "event_monitor": [100, 214], "audiences": [W - 100, 214]}   # corners, outside the ring
    for k in sorted(keys):
        if agent_map.kind(k) == "service":
            out.append({"k": k, "kind": "service", "name": agent_map.name(k), "short": SVC_SHORT.get(k, agent_map.short(k)), "p": svc.get(k, [96, 700])})
    people = sorted(k for k in keys if agent_map.kind(k) == "human")
    m = len(people)
    two = m > 6
    for i, k in enumerate(people):                         # people rail: like a bridge call, two staggered rows if crowded
        x = W / 2 if m == 1 else 175 + i * (W - 350) / (m - 1)      # labels are about 260 units wide: keep them inside
        y = (44 if i % 2 == 0 else 108) if two else 64
        out.append({"k": k, "kind": "human", "name": agent_map.name(k), "short": agent_map.short(k), "p": [round(x, 1), y]})
    return out


def payload(msgs, keys: set[str], event_id: str, role: str, ramp_open: bool) -> dict:
    plan = _plan()
    node_keys = set(keys) | set(msgs.sender) | set(msgs.receiver) | {"orchestrator"}
    stations = _stations(plan, node_keys)
    m = []
    for r in msgs.itertuples():
        verb, color = TYPE_INFO.get(r.type, ("sends", MUTE))
        m.append({"n": int(r.n), "from": r.sender, "to": r.receiver, "type": r.type, "verb": verb, "color": color,
                  "fromName": agent_map.name(r.sender), "toName": agent_map.name(r.receiver), "text": str(r.summary)[:260]})
    _, arcs = _layout([s["k"] for s in stations if s["kind"] == "agent" and s["k"] != "orchestrator"])
    body = {"base": plan["base"], "stations": stations, "msgs": m, "rampOpen": bool(ramp_open), "groups": arcs}
    sig = hashlib.sha1(json.dumps([event_id, role, [x["n"] for x in m], ramp_open]).encode()).hexdigest()[:12]
    return {**body, "sig": sig}


# ---------------------------------------------------------------- the component (inline CCv2: HTML + CSS + JS, no libraries)

_HTML = """<div class="stage" role="group" aria-label="Agents at work: messages of this cycle travelling between agents, the Approval Gate and people">
  <div class="mapcol">
    <svg class="map" viewBox="0 0 1200 800" preserveAspectRatio="xMidYMid meet" role="img"
         aria-label="Plan of Kansas City International with the Orchestrator in the middle and the agents around it"></svg>
    <div class="bar">
      <button class="b prev" type="button" aria-label="Previous message">&#9664;</button>
      <button class="b play" type="button" aria-label="Play">Play</button>
      <button class="b next" type="button" aria-label="Next message">&#9654;</button>
      <input class="scrub" type="range" min="0" value="0" aria-label="Message">
      <span class="count"></span>
      <button class="b speed" type="button" aria-label="Playback speed">1x</button>
    </div>
  </div>
  <aside class="side">
    <div class="sh">This cycle's conversation</div>
    <div class="feed" aria-live="polite"></div>
    <div class="ramp"></div>
    <div class="legend"><span><i class="lg ai"></i>AI agent</span><span><i class="lg hu"></i>Person</span><span><i class="lg co"></i>Code</span><span><i class="lg ai dash"></i>On call</span></div>
    <div class="note">Top band: people, who approve or decide. Positions are schematic, around the hub; messages are real data from the run.</div>
  </aside>
</div>"""

_CSS = """
:host{display:block}
.stage{display:grid;grid-template-columns:minmax(0,1fr) 300px;height:600px;border-radius:16px;overflow:hidden;background:#0A101C;
  border:1px solid #1C2840;font-family:'Plus Jakarta Sans',system-ui,sans-serif;color:#EAF0F8}
.mapcol{position:relative;min-width:0}
.map{position:absolute;left:0;top:0;width:100%;height:calc(100% - 60px)}
.bar{position:absolute;left:12px;bottom:10px;right:12px;display:flex;align-items:center;gap:8px}
.side{background:#0D1424;border-left:1px solid #1C2840;padding:14px;display:flex;flex-direction:column;gap:10px;min-height:0}
.sh{font-weight:700;font-size:14px;color:#EAF0F8}
.feed{display:flex;flex-direction:column;gap:8px;flex:1;min-height:0;overflow:hidden}
.card{background:#111A2D;border:1px solid #22304A;border-radius:12px;padding:12px 13px;transition:opacity 240ms ease}
.card.old{padding:9px 12px;background:transparent}
.card.old .h{color:#A9B6C9}
.card .t{display:inline-block;font-size:12px;font-weight:700;letter-spacing:.03em;color:#0A101C;border-radius:999px;padding:2px 9px}
.card .h{font-weight:700;font-size:14px;margin-top:7px;line-height:1.32}
.card .x{font-size:13.5px;color:#C9D4E3;margin-top:6px;line-height:1.45;overflow-wrap:anywhere;display:-webkit-box;-webkit-line-clamp:6;-webkit-box-orient:vertical;overflow:hidden}
.card.old .x{display:none}
.ramp{font-size:13px;font-weight:700;color:#FCA5A5;border:1px solid #5A2A33;background:rgba(248,113,113,.08);border-radius:10px;padding:8px 10px}
.ramp:empty{display:none}
.legend{display:flex;gap:14px;flex-wrap:wrap;font-size:13px;color:#A9B6C9}
.note{font-size:12.5px;color:#8C9AB0;line-height:1.4}
.lg{display:inline-block;width:11px;height:11px;margin-right:6px;vertical-align:-1px;border:2px solid}
.lg.ai{border-radius:50%;border-color:#34D399}.lg.dash{border-style:dashed}.lg.hu{border-radius:3px;border-color:#F59E0B}.lg.co{transform:rotate(45deg) scale(.85);border-color:#60A5FA}
.b{font:600 13px 'Plus Jakarta Sans',system-ui,sans-serif;color:#EAF0F8;background:#131C2E;border:1px solid #2A3A56;border-radius:10px;
  min-width:40px;height:36px;padding:0 12px;cursor:pointer;touch-action:manipulation;-webkit-tap-highlight-color:transparent;
  transition:transform 150ms ease-out, background-color 150ms ease-out}
.b:active{transform:scale(.96)}
@media (hover: hover) and (pointer: fine){.b:hover{background:#1A2640}.b.play:hover{background:#4ADBA6}}
.b:focus-visible,.scrub:focus-visible{outline:2px solid #34D399;outline-offset:2px}
.b.play{background:#34D399;color:#0A101C;border-color:#34D399;min-width:88px;font-weight:700}
.scrub{flex:1;accent-color:#34D399;height:20px;min-width:60px;touch-action:manipulation}
.count{font:600 13px 'JetBrains Mono',ui-monospace,monospace;font-variant-numeric:tabular-nums;color:#A9B6C9;min-width:64px;text-align:right}
svg text{font-family:'Plus Jakarta Sans',system-ui,sans-serif}
.st .ring{transition:stroke-width 200ms ease}
.st{transition:opacity 240ms ease}
.st.dim > :not(text){opacity:.42}
.st.dim text{fill:#A9B6C9}
.st.talk .ring{stroke-width:5.5}
.st .pulse{opacity:0;transform-box:fill-box;transform-origin:center}
.st.hit .pulse{animation:hit 620ms cubic-bezier(.23,1,.32,1)}
@keyframes hit{0%{opacity:.9;transform:scale(1)}100%{opacity:0;transform:scale(2.2)}}
.say{opacity:0;transition:opacity 160ms ease}
.say.on{opacity:1}
@media (prefers-reduced-motion: reduce){.st.hit .pulse{animation:none}.card,.say,.st{transition:none}}
@media (max-width: 900px){.stage{grid-template-columns:1fr;height:auto}.mapcol{height:430px}.side{border-left:0;border-top:1px solid #1C2840}}
"""

_JS = """
export default function (component) {
  const { data, parentElement, setStateValue } = component
  if (!data) return
  const host = parentElement.querySelector('.stage')
  const svg = parentElement.querySelector('.map')
  const feed = parentElement.querySelector('.feed')
  const q = (s) => parentElement.querySelector(s)
  const reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches
  let S = parentElement.__stage
  if (S && S.sig === data.sig) return            // same cycle: keep playback state across reruns
  if (S) { clearTimeout(S.timer); cancelAnimationFrame(S.raf) }
  S = parentElement.__stage = { sig: data.sig, idx: 0, playing: false, speed: 1, timer: 0, raf: 0 }
  const NS = 'http://www.w3.org/2000/svg'
  const el = (tag, attrs, parent) => { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); if (parent) parent.appendChild(e); return e }
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]))
  svg.innerHTML = ''
  const B = data.base
  const gBase = el('g', {}, svg)
  B.aprons.forEach((a) => el('path', { d: a.d, fill: a.pax ? (data.rampOpen ? '#132036' : '#2A1820') : '#101827', stroke: a.pax ? (data.rampOpen ? '#1F3150' : '#5A2A33') : '#172238', 'stroke-width': 1.5 }, gBase))
  B.taxi.forEach((t) => el('path', { d: t.d, fill: 'none', stroke: '#1B2740', 'stroke-width': t.w, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, gBase))
  B.runways.forEach((r) => {
    el('path', { d: r.d, fill: 'none', stroke: '#2B3852', 'stroke-width': r.w, 'stroke-linecap': 'butt' }, gBase)
    el('path', { d: r.d, fill: 'none', stroke: '#6B7A96', 'stroke-width': 2, 'stroke-dasharray': '18 16' }, gBase)
  })
  B.bridges.forEach((d) => el('path', { d, fill: 'none', stroke: '#3A4B6B', 'stroke-width': 3, 'stroke-linecap': 'round' }, gBase))
  el('path', { d: B.terminal, fill: '#18233A', stroke: '#3A4D70', 'stroke-width': 2 }, gBase)
  B.gates.forEach((g) => el('circle', { cx: g.p[0], cy: g.p[1], r: 4, fill: '#4A5B7C' }, gBase))
  q('.ramp').textContent = data.rampOpen ? '' : 'Ramp closed: lightning within 3 miles of the airport.'
  // people rail: a band at the top, as tall as its rows
  const railH = Math.max(64, ...data.stations.filter((s) => s.kind === 'human').map((s) => s.p[1])) + 46
  el('rect', { x: 0, y: 0, width: 1200, height: railH, fill: 'rgba(245,158,11,0.06)' }, gBase)
  el('line', { x1: 0, y1: railH, x2: 1200, y2: railH, stroke: '#4A3A1C', 'stroke-width': 1.5 }, gBase)
  ;(data.groups || []).forEach((gr) => {
    el('path', { d: gr.d, fill: 'none', stroke: '#22304A', 'stroke-width': 10, 'stroke-linecap': 'round', opacity: 0.9 }, gBase)
    const t = el('text', { x: gr.label[0], y: gr.label[1], 'text-anchor': 'middle', 'font-size': 19, 'font-weight': 700,
      fill: '#8C9AB0', 'letter-spacing': '.06em', stroke: '#0A101C', 'stroke-width': 5, 'paint-order': 'stroke' }, gBase)
    t.textContent = gr.name
  })
  const gPaths = el('g', {}, svg)
  const gSt = el('g', {}, svg)
  const gTop = el('g', {}, svg)
  const pos = {}, nodes = {}
  const COL = { agent: '#34D399', human: '#F59E0B', service: '#60A5FA' }
  data.stations.forEach((s) => {
    const [x, y] = s.p; pos[s.k] = s.p
    const g = el('g', { class: 'st dim', transform: `translate(${x},${y})` }, gSt)
    const c = COL[s.kind]
    let shape
    if (s.kind === 'agent') { shape = el('circle', { r: 24, fill: '#0E1726', stroke: c, 'stroke-width': 3, class: 'ring', ...(s.oncall ? { 'stroke-dasharray': '6 5' } : {}) }, g); el('circle', { r: 24, fill: 'none', stroke: c, 'stroke-width': 3, class: 'pulse' }, g); el('circle', { r: 7, fill: c }, g) }
    else if (s.kind === 'human') { shape = el('rect', { x: -21, y: -21, width: 42, height: 42, rx: 10, fill: '#1A1408', stroke: c, 'stroke-width': 3, class: 'ring' }, g); el('rect', { x: -21, y: -21, width: 42, height: 42, rx: 10, fill: 'none', stroke: c, 'stroke-width': 3, class: 'pulse' }, g); el('rect', { x: -6, y: -6, width: 12, height: 12, rx: 3, fill: c }, g) }
    else { shape = el('rect', { x: -17, y: -17, width: 34, height: 34, rx: 4, transform: 'rotate(45)', fill: '#0B1424', stroke: c, 'stroke-width': 3, class: 'ring' }, g); el('rect', { x: -17, y: -17, width: 34, height: 34, rx: 4, transform: 'rotate(45)', fill: 'none', stroke: c, 'stroke-width': 3, class: 'pulse' }, g) }
    const big = s.k === 'orchestrator'
    if (big) { shape.setAttribute('r', 34); g.querySelector('.pulse').setAttribute('r', 34) }
    const label = el('text', { y: s.kind === 'human' ? 48 : (big ? 62 : 50), 'text-anchor': 'middle', 'font-size': big ? 27 : 21, 'font-weight': big ? 800 : 600, fill: '#EAF0F8', stroke: '#0A101C', 'stroke-width': 5, 'paint-order': 'stroke' }, g)
    label.textContent = s.short
    const t = el('title', {}, g); t.textContent = s.name + (s.kind === 'agent' ? ' (AI agent)' : s.kind === 'human' ? ' (person)' : ' (code)')
    nodes[s.k] = g
  })
  // one path per message, hidden until revealed
  const P = data.msgs.map((m, i) => {
    const a = pos[m.from] || [600, 470], b = pos[m.to] || [600, 470]
    const dx = b[0] - a[0], dy = b[1] - a[1], d = Math.hypot(dx, dy) || 1
    const side = (m.from < m.to) ? 1 : -1
    const cx = (a[0] + b[0]) / 2 - dy / d * d * 0.16 * side, cy = (a[1] + b[1]) / 2 + dx / d * d * 0.16 * side
    const p = el('path', { d: `M${a[0]},${a[1]} Q${cx},${cy} ${b[0]},${b[1]}`, fill: 'none', stroke: m.color, 'stroke-width': 3, 'stroke-linecap': 'round', opacity: 0 }, gPaths)
    return p
  })
  const packet = el('circle', { r: 11, fill: '#EAF0F8', stroke: '#0A101C', 'stroke-width': 3, opacity: 0 }, gTop)
  const say = el('g', { class: 'say' }, gTop)
  const sayBg = el('rect', { rx: 9, height: 38, fill: '#0A101C', stroke: '#2A3A56' }, say)
  const sayTx = el('text', { 'font-size': 20, 'font-weight': 700, fill: '#EAF0F8', y: 20 }, say)

  const play = q('.play'), scrub = q('.scrub'), count = q('.count'), speed = q('.speed')
  const N = data.msgs.length
  scrub.max = String(N)
  const card = (m, old) => `<div class="card${old ? ' old' : ''}"><span class="t" style="background:${m.color}">${esc(m.type === 'ApprovalRequest' ? 'Approval request' : m.type === 'HumanOnly' ? 'Human only' : m.type)}</span>` +
    `<div class="h">${esc(m.fromName)} ${esc(m.verb)} · ${esc(m.toName)}</div><div class="x">${esc(m.text)}</div></div>`
  function render(i) {
    S.idx = i
    P.forEach((p, k) => { p.setAttribute('opacity', k < i - 1 ? 0.2 : k === i - 1 ? 1 : 0); p.setAttribute('stroke-width', k === i - 1 ? 4.5 : 2.5); p.style.strokeDasharray = ''; p.style.strokeDashoffset = '' })
    const cur = i > 0 ? data.msgs[i - 1] : null
    const involved = new Set()
    data.msgs.slice(0, i).forEach((m) => { involved.add(m.from); involved.add(m.to) })
    Object.entries(nodes).forEach(([k, g]) => { g.classList.toggle('dim', !involved.has(k) && k !== 'orchestrator'); g.classList.remove('talk') })
    if (cur && nodes[cur.from]) nodes[cur.from].classList.add('talk')
    const recent = data.msgs.slice(Math.max(0, i - 3), i).reverse()
    feed.innerHTML = recent.length ? recent.map((m, k) => card(m, k > 0)).join('') : '<div class="card"><div class="h">Press Play to watch the agents work</div><div class="x">Each message travels from the sender to the receiver. Requests to people pass through the Approval Gate.</div></div>'
    scrub.value = String(i); count.textContent = `${i} / ${N}`
    play.textContent = S.playing ? 'Pause' : (i >= N && N ? 'Replay' : 'Play'); play.setAttribute('aria-label', play.textContent)
    say.classList.remove('on'); packet.setAttribute('opacity', 0)
  }
  function animate(i, done) {
    render(i)
    const m = data.msgs[i - 1], p = P[i - 1]
    if (!m || reduce) { done && done(); return }
    const L = p.getTotalLength(), D = 950 / S.speed, t0 = performance.now()
    p.style.strokeDasharray = `${L}`; p.style.strokeDashoffset = `${L}`
    const a = pos[m.from] || [600, 470]
    sayTx.textContent = m.verb
    const w = sayTx.getComputedTextLength ? sayTx.getComputedTextLength() + 24 : 140
    sayBg.setAttribute('width', w); sayBg.setAttribute('x', a[0] - w / 2); sayBg.setAttribute('y', a[1] - 84); sayTx.setAttribute('x', a[0] - w / 2 + 12); sayTx.setAttribute('y', a[1] - 58)
    sayBg.setAttribute('stroke', m.color); say.classList.add('on')
    packet.setAttribute('fill', m.color); packet.setAttribute('opacity', 1)
    const step = (now) => {
      const t = Math.min(1, (now - t0) / D), e = 1 - Math.pow(1 - t, 3)
      p.style.strokeDashoffset = `${L * (1 - e)}`
      const pt = p.getPointAtLength(L * e); packet.setAttribute('cx', pt.x); packet.setAttribute('cy', pt.y)
      if (t < 1) { S.raf = requestAnimationFrame(step); return }
      packet.setAttribute('opacity', 0)
      const r = nodes[m.to]; if (r) { r.classList.remove('dim'); r.classList.remove('hit'); void r.getBBox(); r.classList.add('hit') }
      done && done()
    }
    S.raf = requestAnimationFrame(step)
  }
  function tick() {
    if (!S.playing) return
    if (S.idx >= N) { S.playing = false; render(S.idx); setStateValue('idx', S.idx); return }
    animate(S.idx + 1, () => { S.timer = setTimeout(tick, 1250 / S.speed) })
  }
  function stop(i) { S.playing = false; clearTimeout(S.timer); cancelAnimationFrame(S.raf); render(i); setStateValue('idx', i) }
  play.onclick = () => {
    if (S.playing) { stop(S.idx); return }
    if (S.idx >= N) render(0)
    S.playing = true; play.textContent = 'Pause'; tick()
  }
  q('.next').onclick = () => { clearTimeout(S.timer); cancelAnimationFrame(S.raf); S.playing = false; const i = Math.min(N, S.idx + 1); animate(i, () => render(i)); setStateValue('idx', i) }
  q('.prev').onclick = () => stop(Math.max(0, S.idx - 1))
  scrub.oninput = () => stop(Number(scrub.value))
  speed.onclick = () => { S.speed = S.speed === 1 ? 2 : S.speed === 2 ? 0.5 : 1; speed.textContent = (S.speed === 0.5 ? '0.5' : S.speed) + 'x' }
  host.onkeydown = (e) => { if (e.target === scrub) return; if (e.key === 'ArrowRight') q('.next').click(); if (e.key === 'ArrowLeft') q('.prev').click() }
  // frame-exact drawing for recordings (the presentation video): message i at t seconds after it was sent
  window.__stormStage = { count: N, frame: (i, t) => {
    S.playing = false; clearTimeout(S.timer); cancelAnimationFrame(S.raf)
    render(i)
    const m = data.msgs[i - 1], p = P[i - 1]
    if (!m) return
    const L = p.getTotalLength(), D = 0.95, u = Math.min(1, t / D), e = 1 - Math.pow(1 - u, 3)
    Object.values(nodes).forEach((g) => { g.classList.remove('hit'); const pu = g.querySelector('.pulse'); if (pu) { pu.style.opacity = ''; pu.style.transform = '' } })
    if (u < 1) {
      p.style.strokeDasharray = `${L}`; p.style.strokeDashoffset = `${L * (1 - e)}`
      const pt = p.getPointAtLength(L * e); packet.setAttribute('cx', pt.x); packet.setAttribute('cy', pt.y)
      packet.setAttribute('fill', m.color); packet.setAttribute('opacity', 1)
      const a = pos[m.from] || [600, 470]
      sayTx.textContent = m.verb
      const w = sayTx.getComputedTextLength() + 24
      sayBg.setAttribute('width', w); sayBg.setAttribute('x', a[0] - w / 2); sayBg.setAttribute('y', a[1] - 84)
      sayTx.setAttribute('x', a[0] - w / 2 + 12); sayTx.setAttribute('y', a[1] - 58); sayBg.setAttribute('stroke', m.color)
      say.style.transition = 'none'; say.classList.add('on')
    } else {
      const r = nodes[m.to], pu = r && r.querySelector('.pulse'), v = Math.min(1, (t - D) / 0.62)
      if (r) r.classList.remove('dim')
      if (pu) { pu.style.animation = 'none'; pu.style.opacity = String(0.9 * (1 - v)); pu.style.transform = `scale(${1 + 1.2 * (1 - Math.pow(1 - v, 3))})` }
    }
  } }
  const start = Math.max(0, Math.min(N, data.start == null ? N : data.start))
  render(start)
  if (data.autoplay && !reduce && N) { render(0); S.playing = true; play.textContent = 'Pause'; tick() }
}
"""

_STAGE = st.components.v2.component("stormdesk_agent_stage", html=_HTML, css=_CSS, js=_JS)


def stage(msgs, keys: set[str], event_id: str, role: str, ramp_open: bool, *, key: str = "agent_stage",
          autoplay: bool = False) -> int:
    """Mount the stage; return how many messages the viewer has revealed (for the detail panel under it)."""
    data = payload(msgs, keys, event_id, role, ramp_open)
    saved = (st.session_state.get(key) or {}).get("idx")
    if st.session_state.get(key + "_sig") != data["sig"]:
        st.session_state[key + "_sig"] = data["sig"]
        saved = None
    data["start"] = saved if saved is not None else len(data["msgs"])
    data["autoplay"] = autoplay and saved is None
    res = _STAGE(data=data, key=key, on_idx_change=lambda: None)
    idx = getattr(res, "idx", None)
    return int(idx) if idx is not None else int(data["start"])
