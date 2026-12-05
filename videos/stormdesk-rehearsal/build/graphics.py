"""Hand-built graphic scenes (no app screen). Each returns (css, body, js, sfx). Numbers come from the deck,
EVALUATION.md, EVALUATION_SCENARIOS.md and the catalog; the sources are quoted on screen where a scene shows numbers."""

from __future__ import annotations

import html
import math

W, H = 1920, 1080
C: dict = {}
helpers: dict = {}


def _w(*a, **k):
    return helpers["words"](*a, **k)


def _in(*a, **k):
    return helpers["word_in"](*a, **k)


def esc(s):
    return html.escape(s)


def count_js(el_id: str, start: float, end_val: float, t: float, d: float = 1.3, fmt: str = "int", prefix="", suffix="") -> str:
    """Count-up driven by the timeline (seek-safe): textContent is a function of the tween's progress."""
    f = {"int": "Math.round(o.v).toLocaleString('en-US')", "1": "o.v.toFixed(1)"}[fmt]
    return (f'(function(){{const o={{v:{start}}};const el=document.getElementById("{el_id}");'
            f'tl.to(o,{{v:{end_val},duration:{d},ease:"power2.out",onUpdate:()=>{{el.textContent="{prefix}"+{f}+"{suffix}";}}}},{t:.3f});'
            f'tl.call(()=>{{}},[],{t:.3f});}})();')


# ---------------------------------------------------------------- title

def scene_title(sid, sp, c):
    letters = "".join(f'<span class="w" id="{sid}-L{i}">{ch}</span>' for i, ch in enumerate("STORMDESK"))
    sub, sub_ids = _w("A desk of AI agents that helps an airline operations center get through a thunderstorm.", f"{sid}-s")
    body = (f'<div class="abs disp" style="left:150px;top:300px;font-size:230px;color:{C["INK"]}">{letters}</div>'
            f'<div class="abs" id="{sid}-b1" style="left:156px;top:560px;width:520px;height:14px;background:{C["CODE"]}"></div>'
            f'<div class="abs" id="{sid}-b2" style="left:700px;top:560px;width:520px;height:14px;background:{C["AI"]}"></div>'
            f'<div class="abs" id="{sid}-b3" style="left:1244px;top:560px;width:520px;height:14px;background:{C["HUMAN"]}"></div>'
            f'<div class="abs" style="left:156px;top:640px;width:1500px;font:400 52px/1.3 Inter,sans-serif;color:{C["MUTED"]}">{sub}</div>')
    js = [f'tl.fromTo({helpers["arr"]([f"{sid}-L{i}" for i in range(9)])},{{opacity:.0,filter:"blur(10px)"}},'
          f'{{opacity:1,filter:"blur(0px)",duration:.22,stagger:.07,ease:"power2.out"}},{c(0):.3f});']
    for k in (1, 2, 3):
        js.append(f'tl.fromTo("#{sid}-b{k}",{{scaleX:0,transformOrigin:"0% 50%"}},{{scaleX:1,duration:.5,ease:"expo.out"}},{c(0) + .5 + k * .12:.3f});')
    js.append(_in(sub_ids, c(1), .06))
    return "", body, js, []


# ---------------------------------------------------------------- domino

DOMINO = [("Day 1 08:00", "First forecast"), ("Day 1 18:00", "Proactive plan"), ("Day 2 12:20", "Ground stop, A31 airborne"),
          ("Day 2 12:30", "The COO has 30 min"), ("Day 2 14:00", "Stop extended"), ("Day 2 18:00", "Thursday's first wave at risk")]


def scene_domino(sid, sp, c):
    head, head_ids = _w("A storm is a **chain**", f"{sid}-h")
    body = [f'<div class="abs disp" style="left:150px;top:110px;font-size:96px;--acc:{C["HUMAN"]}">{head}</div>',
            f'<div class="abs" id="{sid}-base" style="left:120px;top:690px;width:1680px;height:6px;border-radius:3px;background:{C["LINE"]}"></div>']
    xs = [160 + i * 270 for i in range(6)]
    for i, (when, what) in enumerate(DOMINO):
        body.append(f'<div class="abs" id="{sid}-d{i}" style="left:{xs[i]}px;top:450px;width:74px;height:240px;border-radius:12px;background:{C["INK"]}"></div>')
        body.append(f'<div class="abs" id="{sid}-k{i}" style="left:{xs[i] - 10}px;top:722px;width:250px;opacity:0">'
                    f'<div class="disp" id="{sid}-kt{i}" style="font-size:40px;color:{C["MUTED"]}">{esc(when)}</div>'
                    f'<div style="font:400 30px/1.25 Inter,sans-serif;color:{C["INK"]};margin-top:8px">{esc(what)}</div></div>')
    js = [_in(head_ids, c(0)), f'tl.fromTo("#{sid}-base",{{scaleX:0,transformOrigin:"0% 50%"}},{{scaleX:1,duration:.7,ease:"expo.out"}},{c(0):.3f});']
    js.append(f'tl.fromTo({helpers["arr"]([f"{sid}-d{i}" for i in range(6)])},{{opacity:0,scaleY:0,transformOrigin:"50% 100%"}},'
              f'{{opacity:1,scaleY:1,duration:.45,stagger:.08,ease:"expo.out"}},{c(0) + .3:.3f});')
    js.append(f'tl.fromTo({helpers["arr"]([f"{sid}-k{i}" for i in range(6)])},{{opacity:0}},{{opacity:1,duration:.3,stagger:.08}},{c(0) + .6:.3f});')
    tips = {0: c(1) + .3, 1: c(1) + 1.2, 2: c(2) + .2, 3: c(2) + .9, 4: c(3) + .2, 5: c(4) + .6}
    sfx = []
    for i, t in tips.items():
        js.append(f'tl.to("#{sid}-d{i}",{{rotation:74,transformOrigin:"100% 100%",backgroundColor:"{C["HUMAN"]}",duration:.42,ease:"power2.in"}},{t:.3f});')
        js.append(f'tl.to("#{sid}-kt{i}",{{color:"{C["HUMAN"]}",duration:.2}},{t + .3:.3f});')
        sfx.append((t + .38, "soft"))
    return "", "\n".join(body), js, sfx


# ---------------------------------------------------------------- 13 November

def scene_nov13(sid, sp, c):
    body = (f'<div class="abs disp" id="{sid}-e" style="left:150px;top:150px;font-size:56px;color:{C["HUMAN"]};opacity:0">13 November 2026 · FAA ground stop</div>'
            f'<div class="abs" id="{sid}-r1" style="left:150px;top:290px;opacity:0"><div class="disp" style="font-size:210px">4 h 25 min</div>'
            f'<div style="font:400 40px Inter,sans-serif;color:{C["MUTED"]};margin-top:10px">nationwide stop, a systems failure, no weather</div></div>'
            f'<div class="abs" id="{sid}-r2" style="left:150px;top:640px;opacity:0"><div class="disp" style="font-size:210px;color:{C["HUMAN"]}"><span id="{sid}-n">0</span>+</div>'
            f'<div style="font:400 40px Inter,sans-serif;color:{C["MUTED"]};margin-top:10px">flights disrupted</div></div>'
            f'<div class="src" id="{sid}-src">Sources: CNBC (13 Nov 2026); FlightAware via Wikipedia (15 Nov 2026). Sources differ on cancellations.</div>')
    js = [f'tl.fromTo("#{sid}-e",{{opacity:0,filter:"blur(8px)"}},{{opacity:1,filter:"blur(0px)",duration:.25}},{c(0):.3f});',
          f'tl.fromTo("#{sid}-r1",{{opacity:0,filter:"blur(10px)"}},{{opacity:1,filter:"blur(0px)",duration:.3,ease:"expo.out"}},{c(1) + .4:.3f});',
          f'tl.fromTo("#{sid}-r2",{{opacity:0,filter:"blur(10px)"}},{{opacity:1,filter:"blur(0px)",duration:.3,ease:"expo.out"}},{c(2):.3f});',
          count_js(f"{sid}-n", 0, 10000, c(2) + .1, 1.4),
          f'tl.to("#{sid}-src",{{opacity:1,duration:.3}},{c(1):.3f});']
    return "", body, js, [(c(2) + 1.5, "pop")]


# ---------------------------------------------------------------- tasks -> one button

TASKS = [("Crew scheduling", "Check every crew's legal duty time", 140, 160, -2), ("Crew scheduling", "Find a reserve crew for each gap", 1030, 120, 2),
         ("Dispatch", "Rank diversion airports", 620, 330, -1), ("Customer service", "Rebook passengers, minors first", 150, 560, 1.5),
         ("Station", "Book hotel rooms, crews first", 1100, 520, -2), ("Communications", "Draft the notices", 640, 760, 1)]


def scene_tasks(sid, sp, c):
    body, ids = [], []
    for i, (who, what, x, y, rot) in enumerate(TASKS):
        ids.append(f"{sid}-t{i}")
        body.append(f'<div class="abs" id="{sid}-t{i}" style="left:{x}px;top:{y}px;width:660px;padding:26px 32px;border-radius:18px;'
                    f'background:{C["PANEL"]};border:2px solid {C["LINE"]};opacity:0">'
                    f'<div style="font:600 28px Inter,sans-serif;letter-spacing:.08em;text-transform:uppercase;color:{C["HUMAN"]}">{esc(who)}</div>'
                    f'<div class="disp" style="font-size:44px;margin-top:10px">{esc(what)}</div></div>')
    body.append(f'<div class="abs disp" id="{sid}-btn" style="left:560px;top:450px;width:800px;height:180px;border-radius:90px;background:{C["AI"]};'
                f'color:{C["GROUND"]};font-size:80px;display:flex;align-items:center;justify-content:center;opacity:0">Prepare the plan</div>')
    js = []
    for i in range(6):
        t = c(1) + i * .55 if i < 3 else c(2) + (i - 3) * .6
        js.append(f'tl.fromTo("#{sid}-t{i}",{{opacity:0,filter:"blur(8px)",rotation:{TASKS[i][4]}}},{{opacity:1,filter:"blur(0px)",duration:.3,ease:"expo.out"}},{t:.3f});')
    tc = c(3) + .9
    for i, (_, _, x, y, _) in enumerate(TASKS):
        js.append(f'tl.to("#{sid}-t{i}",{{x:{960 - (x + 330)},y:{540 - (y + 70)},scale:.25,opacity:0,rotation:0,duration:.6,ease:"power3.in"}},{tc + i * .04:.3f});')
    js.append(f'tl.fromTo("#{sid}-btn",{{opacity:0,scale:.6}},{{opacity:1,scale:1,duration:.55,ease:"back.out(1.6)"}},{tc + .55:.3f});')
    return "", "\n".join(body), js, [(tc + .05, "whoosh2"), (tc + .6, "pop")]


# ---------------------------------------------------------------- 56 tasks by tier

def scene_tiers(sid, sp, c):
    cols, size, gap, left, top = 14, 96, 14, 197, 330
    tiers = ["T0"] * 19 + ["T1"] * 8 + ["T2"] * 23 + ["T3"] * 6
    body = [f'<div class="abs disp" id="{sid}-h" style="left:150px;top:130px;font-size:88px;opacity:0"><span style="color:{C["CODE"]}">56</span> tasks in the catalog</div>']
    for i, tier in enumerate(tiers):
        x, y = left + (i % cols) * (size + gap), top + (i // cols) * (size + gap)
        body.append(f'<div class="abs {sid}-{tier} {sid}-all" style="left:{x}px;top:{y}px;width:{size}px;height:{size}px;border-radius:14px;'
                    f'border:3px solid {C["LINE"]};background:{C["PANEL"]}"></div>')
    labels = [("19", "run on their own", C["CODE"]), ("8", "can be undone", C["CODE"]), ("23", "need a named person to approve", C["HUMAN"]),
              ("6", "only a person can do. The AI has no tool.", C["HUMAN"])]
    for k, (n, txt, col) in enumerate(labels):
        body.append(f'<div class="abs" id="{sid}-lb{k}" style="left:197px;top:{800}px;width:1600px;opacity:0">'
                    f'<span class="disp" style="font-size:110px;color:{col}">{n}</span>'
                    f'<span style="font:600 52px Inter,sans-serif;margin-left:28px">{esc(txt)}</span></div>')
    js = [f'tl.fromTo("#{sid}-h",{{opacity:0,filter:"blur(8px)"}},{{opacity:1,filter:"blur(0px)",duration:.25}},{c(0):.3f});',
          f'tl.fromTo(".{sid}-all",{{opacity:0,scale:.6}},{{opacity:1,scale:1,duration:.3,stagger:.012,ease:"expo.out"}},{c(0) + .2:.3f});']
    times = [c(1), c(1) + 1.9, c(2), c(3)]
    fills = [("T0", C["CODE"], C["CODE"]), ("T1", "rgba(96,165,250,.35)", C["CODE"]), ("T2", "rgba(245,158,11,.22)", C["HUMAN"]),
             ("T3", C["HUMAN"], C["HUMAN"])]
    for k, ((tier, bg, bd), t) in enumerate(zip(fills, times)):
        js.append(f'tl.to(".{sid}-{tier}",{{backgroundColor:"{bg}",borderColor:"{bd}",duration:.3,stagger:.02,ease:"power2.out"}},{t:.3f});')
        js.append(f'tl.fromTo("#{sid}-lb{k}",{{opacity:0,filter:"blur(8px)"}},{{opacity:1,filter:"blur(0px)",duration:.22}},{t:.3f});')
        if k < 3:
            js.append(f'tl.to("#{sid}-lb{k}",{{opacity:0,filter:"blur(8px)",duration:.15,ease:"power3.in"}},{times[k + 1] - .16:.3f});')
    return "", "\n".join(body), js, [(times[3], "pop")]


# ---------------------------------------------------------------- the hub

SPECS = ["Aircraft", "Crews", "Maintenance", "Customer service", "Finance", "Legal", "Communications", "Compliance", "Logistics"]


def scene_hub(sid, sp, c):
    hx, hy = 960, 500
    pts = []
    for i in range(9):
        a = math.radians(6 + i * (168 / 8))
        pts.append((hx - 800 * math.cos(a), hy + 130 + 330 * math.sin(a)))
    svg = [f'<svg class="abs" style="left:0;top:0" width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
    for i, (x, y) in enumerate(pts):
        svg.append(f'<line id="{sid}-sp{i}" x1="{x:.0f}" y1="{y:.0f}" x2="{hx}" y2="{hy}" stroke="{C["AI"]}" stroke-width="4" '
                   f'stroke-dasharray="900" stroke-dashoffset="900" pathLength="900"/>')
    a, b = pts[0], pts[1]
    svg.append(f'<line id="{sid}-bad" x1="{a[0]:.0f}" y1="{a[1]:.0f}" x2="{b[0]:.0f}" y2="{b[1]:.0f}" stroke="{C["BAD"]}" stroke-width="5" '
               f'stroke-dasharray="14 12" opacity="0"/>')
    svg.append(f'<line id="{sid}-up" x1="{hx}" y1="{hy - 110}" x2="{hx}" y2="210" stroke="{C["CODE"]}" stroke-width="5" opacity="0"/>')
    svg.append("</svg>")
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    body = ["".join(svg),
            f'<div class="abs disp" id="{sid}-x" style="left:{mx - 32:.0f}px;top:{my - 52:.0f}px;font-size:96px;color:{C["BAD"]};opacity:0">×</div>',
            f'<div class="abs disp" id="{sid}-ppl" style="left:660px;top:40px;width:600px;height:84px;border-radius:42px;background:{C["HUMAN"]};color:{C["GROUND"]};'
            f'font-size:40px;display:flex;align-items:center;justify-content:center;opacity:0">People approve</div>',
            f'<div class="abs disp" id="{sid}-gate" style="left:560px;top:160px;width:800px;height:70px;border-radius:14px;border:4px solid {C["CODE"]};'
            f'color:{C["CODE"]};font-size:36px;display:flex;align-items:center;justify-content:center;background:{C["GROUND"]};opacity:0">Approval Gate (code)</div>',
            f'<div class="abs disp" id="{sid}-hub" style="left:{hx - 150}px;top:{hy - 110}px;width:300px;height:220px;border-radius:110px;background:{C["AI"]};'
            f'color:{C["GROUND"]};font-size:46px;display:flex;align-items:center;justify-content:center;text-align:center;opacity:0">Orchestrator</div>']
    for i, (x, y) in enumerate(pts):
        body.append(f'<div class="abs disp {sid}-s" style="left:{x - 128:.0f}px;top:{y - 32:.0f}px;width:256px;height:64px;border-radius:32px;'
                    f'border:3px solid {C["AI"]};background:{C["GROUND"]};color:{C["INK"]};font-size:29px;display:flex;align-items:center;justify-content:center">{esc(SPECS[i])}</div>')
    body.append(f'<div class="abs" id="{sid}-k1" style="left:1290px;top:300px;opacity:0"><div class="disp" style="font-size:130px;color:{C["AI"]}">82%</div>'
                f'<div style="font:400 34px/1.3 Inter,sans-serif;color:{C["INK"]};width:520px">of 206 messages pass through it</div></div>')
    body.append(f'<div class="abs" id="{sid}-k2" style="left:150px;top:300px;opacity:0"><div class="disp" style="font-size:130px;color:{C["AI"]}">0</div>'
                f'<div style="font:400 34px/1.3 Inter,sans-serif;color:{C["INK"]};width:460px">from one specialist to another</div></div>')
    body.append(f'<div class="src" id="{sid}-src" style="bottom:20px">Measured on the stored storm run; tests pin these rules. Human answers in stored runs are simulated.</div>')
    js = [f'tl.fromTo(".{sid}-s",{{opacity:0,scale:.7}},{{opacity:1,scale:1,duration:.35,stagger:.06,ease:"expo.out"}},{c(0):.3f});',
          f'tl.to("#{sid}-bad",{{opacity:1,duration:.2}},{c(0) + 1.0:.3f});',
          f'tl.fromTo("#{sid}-x",{{opacity:0,scale:1.6}},{{opacity:1,scale:1,duration:.3,ease:"expo.out"}},{c(0) + 1.3:.3f});',
          f'tl.to(["#{sid}-bad","#{sid}-x"],{{opacity:0,duration:.25}},{c(1) - .1:.3f});',
          f'tl.fromTo("#{sid}-hub",{{opacity:0,scale:.5}},{{opacity:1,scale:1,duration:.5,ease:"back.out(1.5)"}},{c(1):.3f});']
    for i in range(9):
        js.append(f'tl.to("#{sid}-sp{i}",{{strokeDashoffset:0,duration:.5,ease:"power2.out"}},{c(1) + .4 + i * .05:.3f});')
    js += [f'tl.fromTo("#{sid}-gate",{{opacity:0,y:20}},{{opacity:1,y:0,duration:.4,ease:"expo.out"}},{c(1) + 1.4:.3f});',
           f'tl.to("#{sid}-up",{{opacity:1,duration:.3}},{c(1) + 1.4:.3f});',
           f'tl.fromTo("#{sid}-ppl",{{opacity:0,y:20}},{{opacity:1,y:0,duration:.4,ease:"expo.out"}},{c(1) + 1.8:.3f});',
           f'tl.fromTo("#{sid}-k1",{{opacity:0,filter:"blur(10px)"}},{{opacity:1,filter:"blur(0px)",duration:.3}},{c(2) + .3:.3f});',
           f'tl.fromTo("#{sid}-k2",{{opacity:0,filter:"blur(10px)"}},{{opacity:1,filter:"blur(0px)",duration:.3}},{c(3) + .3:.3f});',
           f'tl.to("#{sid}-src",{{opacity:1,duration:.3}},{c(2):.3f});']
    return "", "\n".join(body), js, [(c(0) + 1.3, "error"), (c(1) + .05, "pop")]


# ---------------------------------------------------------------- ten views (real menus side by side)

def scene_scoped(sid, sp, c):
    """Ten roles, one app: each role's real top menu (cropped from its capture), stacked, so the difference shows."""
    rows = [("crew_home", "Crew scheduling", "4 pages"), ("customer_service_home", "Customer service", "5 pages"),
            ("maintenance_home", "Maintenance control", "3 pages"), ("finance_legal_home", "Finance and legal", "4 pages"),
            ("coo_home", "COO", "9 pages")]
    k, x0, y0, rh, gap = 1.55, 700, 150, 120, 30           # crop of the bar: plate x 400-1000, y 0-78
    body, js = [f'<div class="abs disp" id="{sid}-h" style="left:150px;top:60px;font-size:64px;opacity:0">Same storm, one menu per role</div>'], []
    js.append(f'tl.fromTo("#{sid}-h",{{opacity:0,filter:"blur(8px)"}},{{opacity:1,filter:"blur(0px)",duration:.25}},{c(0):.3f});')
    for i, (nm, title, pages) in enumerate(rows):
        path, ph = helpers["img"](nm)
        y = y0 + i * (rh + gap) + 60
        body.append(f'<div class="abs" id="{sid}-n{i}" style="left:150px;top:{y + 18}px;width:520px;opacity:0">'
                    f'<div class="disp" style="font-size:44px;color:{C["HUMAN"]}">{esc(title)}</div>'
                    f'<div style="font:400 30px Inter,sans-serif;color:{C["MUTED"]};margin-top:4px">{pages}</div></div>')
        body.append(f'<div class="abs" id="{sid}-b{i}" style="left:{x0}px;top:{y}px;width:{round(600 * k)}px;height:{rh}px;overflow:hidden;'
                    f'border-radius:14px;border:2px solid {C["LINE"]};opacity:0">'
                    f'<img src="{path}" style="position:absolute;left:{-round(400 * k)}px;top:{-round(6 * k)}px;width:{round(1920 * k)}px;height:{round(ph * k)}px"></div>')
        js.append(f'tl.fromTo(["#{sid}-n{i}","#{sid}-b{i}"],{{opacity:0,filter:"blur(8px)"}},{{opacity:1,filter:"blur(0px)",duration:.3,ease:"expo.out"}},{c(0) + .4 + i * .22:.3f});')
    for j, (row, lbl, t) in enumerate([(0, "No money", c(1)), (1, "No crews", c(2))]):
        y = y0 + row * (rh + gap) + 60
        body.append(f'<div class="tag" id="{sid}-g{j}" style="--c:{C["HUMAN"]};left:{x0 + round(600 * k) + 24}px;top:{y + 34}px">{lbl}</div>')
        js.append(f'tl.fromTo("#{sid}-g{j}",{{opacity:0,filter:"blur(6px)"}},{{opacity:1,filter:"blur(0px)",duration:.18}},{t:.3f});')
    return "", "\n".join(body), js, []


# ---------------------------------------------------------------- outage lesson (chart)

def scene_outage(sid, sp, c):
    rows = [("Late cancellations per day", 6.3, 7.3, "1"), ("Vulnerable passengers without a seat", 47.4, 0, "1"),
            ("First-wave departures uncovered", 8.8, 0, "1")]
    head, head_ids = _w("Acting early needs a **warning**", f"{sid}-h")
    body = [f'<div class="abs" id="{sid}-e" style="left:150px;top:96px;font:600 34px Inter,sans-serif;color:{C["MUTED"]};opacity:0">50 simulated outage days, synthetic flights</div>',
            f'<div class="abs disp" style="left:150px;top:150px;font-size:92px;--acc:{C["HUMAN"]}">{head}</div>']
    y = 380
    barw = 1100
    js = [f'tl.to("#{sid}-e",{{opacity:1,duration:.3}},{c(0):.3f});', _in(head_ids, c(1))]
    for k, (label, rea, sd, _) in enumerate(rows):
        mx = max(rea, sd) or 1
        body.append(f'<div class="abs" id="{sid}-lab{k}" style="left:150px;top:{y}px;font:600 38px Inter,sans-serif;opacity:0">{esc(label)}</div>')
        for j, (name, v, col) in enumerate([("Reactive", rea, C["REACTIVE"]), ("STORMDESK", sd, C["STORMDESK"])]):
            yy = y + 62 + j * 62
            wpx = max(6, barw * v / mx)
            body.append(f'<div class="abs" id="{sid}-b{k}{j}" style="left:420px;top:{yy}px;width:{wpx:.0f}px;height:46px;border-radius:0 8px 8px 0;background:{col};transform-origin:0 50%"></div>')
            body.append(f'<div class="abs" id="{sid}-n{k}{j}" style="left:150px;top:{yy + 2}px;width:250px;font:600 32px Inter,sans-serif;color:{C["MUTED"]};opacity:0">{name}</div>')
            body.append(f'<div class="abs disp" id="{sid}-v{k}{j}" style="left:{420 + wpx + 18:.0f}px;top:{yy - 2}px;font-size:44px;opacity:0">{v:g}</div>')
        y += 210
    starts = [c(2), c(3), c(3) + 1.3]
    for k, t in enumerate(starts):
        js.append(f'tl.fromTo("#{sid}-lab{k}",{{opacity:0}},{{opacity:1,duration:.25}},{t:.3f});')
        for j in (0, 1):
            js.append(f'tl.fromTo("#{sid}-b{k}{j}",{{scaleX:0}},{{scaleX:1,duration:.7,ease:"expo.out"}},{t + .15 + j * .15:.3f});')
            js.append(f'tl.fromTo(["#{sid}-n{k}{j}","#{sid}-v{k}{j}"],{{opacity:0}},{{opacity:1,duration:.25}},{t + .4 + j * .15:.3f});')
    body.append(f'<div class="src" id="{sid}-src" style="bottom:30px">Source: EVALUATION_SCENARIOS.md (systems outage inspired by 13 Nov 2026).</div>')
    js.append(f'tl.to("#{sid}-src",{{opacity:1,duration:.3}},{c(2):.3f});')
    return "", "\n".join(body), js, []


# ---------------------------------------------------------------- the evidence

def scene_proof(sid, sp, c):
    rows = [("-35%", "late cancellations", "9.4 to 6.1 per day", C["AI"]),
            ("0", "minors and wheelchair passengers without a seat", "from 127 per day", C["AI"]),
            ("0", "first-wave departures uncovered", "from 8.5 per day", C["AI"]),
            ("-35%", "modelled cost per day", "$416,817 to $271,805", C["AI"])]
    body = [f'<div class="abs disp" id="{sid}-h" style="left:150px;top:96px;font-size:72px;opacity:0">50 simulated storms</div>']
    js = [f'tl.fromTo("#{sid}-h",{{opacity:0,filter:"blur(8px)"}},{{opacity:1,filter:"blur(0px)",duration:.25}},{c(0):.3f});']
    y = 250
    for k, (big, what, det, col) in enumerate(rows):
        body.append(f'<div class="abs" id="{sid}-r{k}" style="left:150px;top:{y}px;width:1640px;height:160px;border-top:2px solid {C["LINE"]};opacity:0">'
                    f'<div class="disp abs" style="left:0;top:18px;width:360px;font-size:120px;color:{col}">{esc(big)}</div>'
                    f'<div class="abs" style="left:400px;top:30px;font:600 46px Inter,sans-serif">{esc(what)}</div>'
                    f'<div class="abs" style="left:400px;top:94px;font:400 36px Inter,sans-serif;color:{C["MUTED"]}">{esc(det)}</div></div>')
        js.append(f'tl.fromTo("#{sid}-r{k}",{{opacity:0,filter:"blur(10px)"}},{{opacity:1,filter:"blur(0px)",duration:.3,ease:"expo.out"}},{c(k + 1):.3f});')
        y += 180
    body.append(f'<div class="src" id="{sid}-src" style="bottom:24px">Same storms for both policies. Synthetic flights, crews and passengers, one station. Source: EVALUATION.md.</div>')
    js.append(f'tl.to("#{sid}-src",{{opacity:1,duration:.3}},{c(0):.3f});')
    return "", "\n".join(body), js, [(c(1) - 1.2, "riser"), (c(1), "impact")]


def scene_price(sid, sp, c):
    body = (f'<div class="abs" id="{sid}-a" style="left:150px;top:170px;opacity:0"><div class="disp" style="font-size:230px;color:{C["HUMAN"]}">+20%</div>'
            f'<div style="font:600 52px Inter,sans-serif">cancellations, decided earlier</div>'
            f'<div style="font:400 40px Inter,sans-serif;color:{C["MUTED"]};margin-top:12px">25.8 to 30.9 per day</div></div>'
            f'<div class="abs disp" id="{sid}-b" style="left:150px;top:720px;font-size:64px;opacity:0">False alarms cost flights.</div>'
            f'<svg class="abs" id="{sid}-dial" style="left:1180px;top:250px;opacity:0" width="600" height="400" viewBox="0 0 600 400">'
            f'<path d="M60 330 A240 240 0 0 1 540 330" fill="none" stroke="{C["LINE"]}" stroke-width="26" stroke-linecap="round"/>'
            f'<path d="M60 330 A240 240 0 0 1 540 330" fill="none" stroke="{C["HUMAN"]}" stroke-width="26" stroke-linecap="round" pathLength="100" stroke-dasharray="100 200" stroke-dashoffset="70" id="{sid}-arc"/>'
            f'<g id="{sid}-needle"><line x1="300" y1="330" x2="300" y2="130" stroke="{C["INK"]}" stroke-width="10" stroke-linecap="round"/><circle cx="300" cy="330" r="22" fill="{C["INK"]}"/></g>'
            f'<text x="40" y="390" fill="{C["MUTED"]}" font-family="Inter" font-size="30">Cancel later</text>'
            f'<text x="560" y="390" fill="{C["MUTED"]}" font-family="Inter" font-size="30" text-anchor="end">Cancel sooner</text></svg>'
            f'<div class="abs disp" id="{sid}-dl" style="left:1290px;top:200px;font-size:44px;opacity:0">The COO&#39;s risk dial</div>'
            f'<div class="src" id="{sid}-src">Source: EVALUATION.md. The Simulator has the dial (λ).</div>')
    js = [f'tl.fromTo("#{sid}-a",{{opacity:0,filter:"blur(10px)"}},{{opacity:1,filter:"blur(0px)",duration:.3,ease:"expo.out"}},{c(0):.3f});',
          f'tl.fromTo("#{sid}-b",{{opacity:0,filter:"blur(8px)"}},{{opacity:1,filter:"blur(0px)",duration:.25}},{c(1):.3f});',
          f'tl.fromTo(["#{sid}-dial","#{sid}-dl"],{{opacity:0}},{{opacity:1,duration:.3}},{c(2):.3f});',
          f'tl.fromTo("#{sid}-needle",{{rotation:-60,svgOrigin:"300 330"}},{{rotation:20,svgOrigin:"300 330",duration:1.1,ease:"power2.inOut"}},{c(2) + .4:.3f});',
          f'tl.fromTo("#{sid}-arc",{{strokeDashoffset:84}},{{strokeDashoffset:40,duration:1.1,ease:"power2.inOut"}},{c(2) + .4:.3f});',
          f'tl.to("#{sid}-src",{{opacity:1,duration:.3}},{c(0):.3f});']
    return "", body, js, []


# ---------------------------------------------------------------- what comes next

def scene_next(sid, sp, c):
    stops = [("One station", "The smallest useful version: the AI suggests, a person approves."),
             ("Three users per role", "Watch what they actually do."),
             ("Plug into what exists", "Their sign-in, their systems, approvals for every region.")]
    xs = [300, 960, 1620]
    body = [f'<div class="abs disp" id="{sid}-h" style="left:150px;top:130px;font-size:88px;opacity:0">What comes next</div>',
            f'<div class="abs" style="left:300px;top:478px;width:1320px;height:8px;border-radius:4px;background:{C["LINE"]}"></div>',
            f'<div class="abs" id="{sid}-p" style="left:300px;top:478px;width:1320px;height:8px;border-radius:4px;background:{C["AI"]};transform-origin:0 50%"></div>']
    for k, (t1, t2) in enumerate(stops):
        body.append(f'<div class="abs" id="{sid}-d{k}" style="left:{xs[k] - 34}px;top:448px;width:68px;height:68px;border-radius:34px;border:6px solid {C["LINE"]};background:{C["GROUND"]}"></div>')
        body.append(f'<div class="abs" id="{sid}-t{k}" style="left:{xs[k] - 270}px;top:560px;width:540px;text-align:center;opacity:0">'
                    f'<div class="disp" style="font-size:54px">{k + 1}. {esc(t1)}</div>'
                    f'<div style="font:400 34px/1.35 Inter,sans-serif;color:{C["MUTED"]};margin-top:14px">{esc(t2)}</div></div>')
    js = [f'tl.fromTo("#{sid}-h",{{opacity:0,filter:"blur(8px)"}},{{opacity:1,filter:"blur(0px)",duration:.25}},0.2);',
          f'tl.set("#{sid}-p",{{scaleX:0}},0);']
    for k in range(3):
        t = c(k)
        if k:
            js.append(f'tl.to("#{sid}-p",{{scaleX:{k / 2},duration:.6,ease:"power2.inOut"}},{t - .2:.3f});')
        js.append(f'tl.to("#{sid}-d{k}",{{backgroundColor:"{C["AI"]}",borderColor:"{C["AI"]}",duration:.25}},{t + .3:.3f});')
        js.append(f'tl.fromTo("#{sid}-t{k}",{{opacity:0,filter:"blur(8px)"}},{{opacity:1,filter:"blur(0px)",duration:.25}},{t + .3:.3f});')
    return "", "\n".join(body), js, []


# ---------------------------------------------------------------- close

def scene_close(sid, sp, c):
    lines = [("Code decides.", C["CODE"]), ("AI explains.", C["AI"]), ("People approve.", C["HUMAN"])]
    body, js = [], []
    for k, (t, col) in enumerate(lines):
        body.append(f'<div class="abs disp" id="{sid}-l{k}" style="left:150px;top:{150 + k * 170}px;font-size:150px;color:{col};opacity:0">{t}</div>')
        js.append(f'tl.fromTo("#{sid}-l{k}",{{opacity:0,filter:"blur(10px)"}},{{opacity:1,filter:"blur(0px)",duration:.22,ease:"power2.out"}},{c(k):.3f});')
    sub, ids = _w("One button instead of many tasks.", f"{sid}-s")
    body.append(f'<div class="abs disp" style="left:150px;top:720px;font-size:72px">{sub}</div>')
    js.append(_in(ids, c(3), .08))
    body.append(f'<div class="abs" id="{sid}-sig" style="left:150px;top:880px;font:600 36px Inter,sans-serif;color:{C["MUTED"]};opacity:0">STORMDESK · Manu Ayala · ID701 Demo Day</div>')
    js.append(f'tl.to("#{sid}-sig",{{opacity:1,duration:.4}},{c("3e") + .3:.3f});')
    return "", "\n".join(body), js, []
