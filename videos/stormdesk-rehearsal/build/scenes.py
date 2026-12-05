"""Rehearsal video: the deck slides in order, with the five demo stops (slides 8 to 12) on real app captures.
Rects are in plate px (the capture scaled to 1920 wide); times: int = cue start, "2+0.5" = cue 2 start + 0.5 s."""

CODE, AI, HUMAN, BAD = "#60A5FA", "#34D399", "#F59E0B", "#F87171"


def ring(t, rect, label=None, c=AI, pos="b", **k):
    return dict(t=t, rect=rect, label=label, c=c, pos=pos, **k)


_GEO = None


def sg(name: str, grow: int = 0) -> tuple:
    """Rect of a stage element in plate px, from capture/stage_geo.json (copied from the presentation project)."""
    import json
    import pathlib
    global _GEO
    if _GEO is None:
        f = pathlib.Path(__file__).resolve().parents[1] / "capture" / "stage_geo.json"
        _GEO = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    if name not in _GEO:
        return (0, 0, 10, 10)
    k = 1920 / _GEO["__stage"][2]
    x, y, w, h = _GEO[name]
    return (round(x * k) - grow, round(y * k) - grow, round(w * k) + 2 * grow, round(h * k) + 2 * grow)


NUM = {s: i for i, s in enumerate(["cover", "domino", "button", "roles3", "hub", "scoped", "demo", "d1", "d2", "d3", "d4", "d5", "d6",
                                   "proof", "events", "real", "next", "close"], start=1)}
TOTAL = len(NUM)


def demo_note(sid, extra=""):
    return f"Slide {NUM[sid]} of {TOTAL} · live demo, stop {sid[1]} of 6" + extra


def slide(sid, **k):
    return ("scene", sid, dict(img=f"slide_{sid}", note=f"Slide {NUM[sid]} of {TOTAL}", **k))


ORDER = [
    slide("cover"), slide("domino"), slide("button"), slide("roles3"), slide("hub"), slide("scoped"), slide("demo"),
    ("scene", "d1", dict(img="airport_live", cursor=[("0+0.4", (1349, 181), True)],
                         call=[ring("1", (507, 669, 821, 411), "Real aircraft", CODE, "t", until="1+2.4"),
                               ring("1+2.4", (1352, 668, 461, 160), "FAA status, weather", CODE, "t"),
                               ring("2", (1640, 468, 173, 177), "Estimate", HUMAN, "l")],
                         note=demo_note("d1"), bar=True)),
    ("scene", "d2", dict(video="assets/video/stage_play.mp4", video_at=0.3,
                         cursor=[(0.25, (sg("__bar")[0] + 150, sg("__bar")[1] + 30), True)],
                         call=[ring("1+1.5", sg("__side", -10), "Newest message on top", AI, "l", pad=0),
                               ring("2", sg("Approval Gate (code) (code)", 30), "People answer to the gate", HUMAN, "r")],
                         note=demo_note("d2"), bar=True)),
    ("scene", "d3", dict(img="coo_decision_A", swap=[("1", "coo_decision_B")],
                         cam=[(0.0, (500, 600, 1320, 420)), ("2", (500, 120, 1320, 560))],
                         cursor=[("0+0.6", (538, 743), True), ("1", (684, 732), True)],
                         call=[ring("0+0.9", (527, 792, 1266, 74), "The gate refuses option A", BAD, "t", sfx="error", until="1"),
                               ring("1+0.4", (527, 913, 1266, 86), "B recorded, goes to the Approval Gate", AI, "t", until="2"),
                               ring("2+0.3", (508, 146, 420, 392), "A assumes 120 min", BAD, "b", until="3"),
                               ring("3+0.3", (950, 146, 420, 350), "B assumes 90 min", AI, "b")],
                         note=demo_note("d3"), bar=True)),
    ("scene", "d4", dict(img="coo_banner_1800", swap=[("1", "coo_inbox_1800_tall"), ("2", "coo_banner_1800")],
                         cam=[(0.0, "full"), ("1", (500, 330, 1320, 700)), ("2", (500, 461, 1100, 619))],
                         call=[ring("0+1.0", (507, 78, 1306, 96), "Waiting for you", HUMAN, sfx="note"),
                               ring("1+0.4", (507, 395, 1306, 282), "Thursday's first wave", HUMAN, "t", until="1+2.6"),
                               ring("1+2.6", (507, 770, 1306, 215), "Closure plan", HUMAN, "b"),
                               ring("2+0.4", (516, 804, 706, 200), "Written by Claude", AI, "t", until="3"), ring("3+0.2", (525, 930, 690, 38), "All 33 minors", AI, "t")],
                         note=demo_note("d4"), bar=True)),
    ("scene", "d5", dict(img="crew_mine", swap=[("3", "customer_service_mine")],
                         call=[ring("0+0.5", (420, 16, 330, 48), "Watch, Decide, Help: nothing else", CODE, "b", until="1+0.3"),
                               ring("1+0.3", (530, 266, 740, 50), "Only crews", HUMAN, "b"),
                               ring("2+0.2", (420, 16, 330, 48), "4 pages, not 9. No money", CODE, "b"),
                               ring("3+0.4", (530, 378, 680, 54), "Vulnerable passengers first", AI, "b", until="3+2.6"),
                               ring("3+2.6", (1386, 548, 428, 124), "0 without a seat", AI, "l")],
                         note=demo_note("d5"), bar=True)),
    ("scene", "d6", dict(img="sim_nov13_tall", cam=[(0.0, (505, 600, 1310, 480)), ("1", (505, 1420, 1310, 760))],
                         cursor=[("0+0.6", (678, 533), True)],
                         call=[ring("0+1.3", (507, 652, 323, 42), "Systems outage", CODE, "r"),
                               ring("1+0.3", (510, 1620, 420, 172), "Cancelled: 9 vs 10", CODE, "t"),
                               ring("2+0.3", (950, 1620, 420, 172), "Late: 9 vs 8", CODE, "t"),
                               ring("3+0.3", (950, 1810, 420, 176), "41 vs 0", AI, "r")],
                         note=demo_note("d6", " · one simulated day, synthetic flights"), bar=True)),
    slide("proof"), slide("events"), slide("real"), slide("next"), slide("close", hold=3.0),
]
