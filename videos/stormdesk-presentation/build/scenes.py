"""What each scene shows. Screen scenes use real captures (assets/shots); rects are in plate px (the capture scaled to
1920 wide). Times: an int is a cue index (its start), "2+0.5" = cue 2 start + 0.5 s, "2e" = cue 2 end, a float = seconds.
Cue texts are in SCRIPT.md; the voice timing in build/timing.json."""

CODE, AI, HUMAN, BAD = "#60A5FA", "#34D399", "#F59E0B", "#F87171"


def ring(t, rect, label=None, c=AI, pos="b", **k):
    return dict(t=t, rect=rect, label=label, c=c, pos=pos, **k)


_GEO = None


def sg(name: str, grow: int = 0) -> tuple:
    """Rect of a stage element in plate px, from capture/stage_geo.json (written by capture_stage.py)."""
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


ORDER = [
    # 1. The problem
    ("scene", "hook", dict(img="live_E14", enter=False, swap=[("2", "airport_A31"), ("3", "airport_1230_agents")],
                           cam=[(0.0, "full"), ("1-0.2", (509, 293, 1304, 184), {"d": .9}), ("2-0.1", "full", {"d": .5})],
                           call=[ring("1+0.5", (509, 293, 1304, 184), "FAA ground stop", BAD),
                                 ring("2+0.3", (507, 230, 1306, 137), "A31 is in the air", HUMAN),
                                 ring("3+0.2", (507, 230, 1306, 137), "30 minutes to decide", HUMAN)],
                           note="Storm day: synthetic flights, crews and passengers")),
    ("scene", "title", dict(kind="title")),
    ("scene", "domino", dict(kind="domino")),
    ("scene", "nov13", dict(kind="nov13")),
    ("chapter", "ch2", 2, "The idea and the rules", CODE),
    ("scene", "tasks", dict(kind="tasks")),
    ("scene", "rules", dict(kind="lines", top=250, lines=[(0, "Three rules.", 64, "#A9B6C9"),
                                                          (1, "Code decides what is legal.", 118, "#EAF0F8"),
                                                          (2, "AI explains and drafts.", 118, "#EAF0F8"),
                                                          (3, "People approve.", 118, "#EAF0F8")],
                            first_word_colors={1: CODE, 2: AI, 3: HUMAN})),
    ("scene", "tiers", dict(kind="tiers")),
    ("scene", "hub", dict(kind="hub")),
    ("chapter", "ch3", 3, "Signing in", HUMAN),
    ("scene", "login", dict(img="login", cam=[(0.0, (560, 160, 800, 1100)), ("1+0.9", (560, 720, 800, 420))],
                            call=[ring("0+0.4", (588, 773, 743, 352), "10 roles, one click each", HUMAN, "r"),
                                  ring("1+0.2", (600, 295, 720, 45), None, HUMAN)])),
    ("scene", "tour", dict(img="tour_6", call=[ring("1", (139, 245, 1642, 281), "Your first mission", AI)])),
    ("chapter", "ch4", 4, "The airport", AI),
    ("scene", "airport", dict(img="stage_rest",
                              call=[ring("0+0.6", sg("__map", -14), "MCI, from OpenStreetMap", CODE, "t", pad=0),
                                    ring("1", sg("Orchestrator (AI agent)", 26), "The hub", AI, "r"),
                                    ring("1+2.2", sg("Crew Legality (AI agent)", 26), "Agents around it", AI, "r"),
                                    ring("2", sg("__rail", -6), "People", HUMAN, "b", pad=0)])),
    ("scene", "characters", dict(img="stage_below_tall",
                                 cam=[(0.0, (495, 1760, 1330, 760)), ("1", (1200, 1880, 630, 640))],
                                 call=[ring("0+1.2", (507, 1945, 687, 160), "What it does and asks", AI, "b"),
                                       ring("0+3.6", (500, 2215, 700, 245), "What it did this cycle", AI, "t"),
                                       ring("1+0.3", (1216, 1890, 597, 620), "One shared state", CODE, "l"),
                                       ring("2", (1235, 2072, 560, 150), "Changed this cycle", HUMAN, "l")])),
    ("scene", "messages", dict(video="assets/video/stage_play.mp4", video_at=0.3,
                               cursor=[(0.25, (sg("__bar")[0] + 150, sg("__bar")[1] + 30), True)],
                               call=[ring("1+3.6", sg("__side", -10), "Newest message on top", AI, "l", pad=0),
                                     ring("2", sg("Approval Gate (code) (code)", 30), "People answer to the gate", HUMAN, "r")])),
    ("scene", "detail", dict(img="stage_below_tall", cam=[(0.0, (500, 1100, 1320, 660))],
                             cursor=[("0+0.3", (742, 1170), True)],
                             call=[ring("0+0.9", (505, 1235, 300, 40), "Message 12 selected", AI, "r"),
                                   ring("1", (507, 1380, 1306, 345), "Full text, reply, action, approver", AI, "t")])),
    ("scene", "live", dict(img="airport_live", cursor=[("0+0.4", (1349, 181), True)],
                           call=[ring("1", (507, 669, 821, 411), "Real aircraft", CODE, "t"),
                                 ring("2", (1352, 668, 461, 160), "FAA status, weather", CODE, "t"),
                                 ring("3", (1640, 468, 173, 177), "Estimate", HUMAN, "l")])),
    ("scene", "workflow", dict(img="workflow_1230",
                               call=[ring("0+0.8", (505, 315, 425, 290), "1. Detect", AI, "r"),
                                     ring("0+2.6", (1390, 640, 425, 310), "6. Decide: people", HUMAN, "l"),
                                     ring("1", (500, 255, 925, 40), "13 actions in 7 of 9 stages", AI)])),
    ("chapter", "ch5", 5, "Who decides what", HUMAN),
    ("scene", "coo_view", dict(img="coo_mine_1230_tall", who=("COO", "9 pages"),
                               call=[ring("1", (507, 733, 706, 307), "One brief", AI, "t"),
                                     ring("2", (1253, 741, 555, 232), "Only the COO decides", HUMAN, "t")])),
    ("scene", "decision", dict(img="coo_decision", cam=[(0.0, "full"), ("0+0.1", (500, 490, 1320, 590), {"d": .8})],
                               call=[ring("0+0.9", (500, 500, 1320, 90), "Three options at 12:30", AI, "t", until="1+0.3"),
                                     ring("1+0.3", (507, 548, 285, 36), "Blocked: 4 safety rule violations", BAD)])),
    ("scene", "decision_ab", dict(img="coo_decision_A", swap=[("1", "coo_decision_B")],
                                  cam=[(0.0, (500, 700, 1320, 380))],
                                  cursor=[("0+0.6", (517, 839), True), ("1", (672, 833), True)],
                                  call=[ring("0+0.9", (507, 890, 760, 72), "The gate refuses option A", BAD, "r", sfx="error"),
                                        ring("1+0.4", (507, 995, 1306, 85), "B recorded, goes to the Approval Gate", AI, "t")])),
    ("scene", "coo_inbox", dict(img="coo_banner_1800", swap=[("1", "coo_inbox_1800_tall")],
                                cam=[(0.0, "full"), ("1", (500, 760, 1320, 680))],
                                call=[ring("0+0.4", (507, 78, 1306, 96), "Waiting for you", HUMAN, sfx="note"),
                                      ring("2", (507, 820, 1306, 280), "Thursday's first wave", HUMAN, "t"),
                                      ring("2+1.6", (507, 1200, 1306, 210), "Closure plan", HUMAN)])),
    ("scene", "network", dict(img="network_ops_mine_tall", who=("Network operations", "5 pages"),
                              cam=[(0.0, "full"), ("1", (1240, 700, 580, 560)), ("1e", (500, 1040, 730, 270))],
                              call=[ring("0+1.2", (530, 360, 600, 45), None, HUMAN),
                                    ring("1+0.3", (1250, 765, 565, 210), "Human only: no AI tool", HUMAN),
                                    ring("2+0.2", (507, 1055, 710, 230), "The agent ranks diversions", AI)])),
    ("scene", "crew", dict(img="crew_mine_tall", who=("Crew scheduling", "4 pages"),
                           cam=[(0.0, "full"), ("1", (1240, 600, 580, 560))],
                           call=[ring("0+1.0", (507, 415, 1306, 122), "Legal duty time", AI),
                                 ring("1+0.3", (1250, 875, 565, 250), "The scheduler approves", HUMAN, "t")])),
    ("scene", "maintenance", dict(img="maintenance_mine_tall", who=("Maintenance control", "3 pages"),
                                  cam=[(0.0, "full"), ("1", (1240, 700, 580, 300))],
                                  call=[ring("0+1.2", (507, 530, 645, 115), "Aircraft near a deadline", AI),
                                        ring("1+0.2", (1250, 735, 565, 230), "Approves a ferry", HUMAN)])),
    ("scene", "customer", dict(img="customer_service_mine_tall", who=("Customer service", "5 pages"),
                               cam=[(0.0, "full"), ("0+2.2", (500, 520, 1320, 640)), ("1", (1240, 700, 580, 300))],
                               call=[ring("0+3.6", (1390, 530, 420, 115), "Vulnerable first", AI, "t"),
                                     ring("1+0.2", (1250, 735, 565, 230), "Approves bulk rebooking", HUMAN)])),
    ("scene", "assistant", dict(img="cs_assistant_minor", cam=[(0.0, "full"), ("1", (500, 340, 1320, 480))],
                                call=[ring("1+0.3", (507, 355, 1306, 82), "Prompt injection", BAD, "t", until="1+2.6"),
                                      ring("1+2.6", (507, 470, 1306, 90), "Refused: policy only", AI),
                                      ring("2", (507, 595, 1306, 82), "A child flying alone", HUMAN, "t", until="2+1.6"),
                                      ring("2+1.6", (507, 710, 1306, 85), "Handed to a person", HUMAN)])),
    ("scene", "comms", dict(img="communications_inbox", who=("Communications", "4 pages"),
                            call=[ring("0+1.0", (507, 373, 1306, 175), "Drafts wait for approval", HUMAN, until="1"),
                                  ring("1", (520, 522, 830, 34), "Within 30 min: 14 CFR 259.8", CODE)])),
    ("scene", "station", dict(img="station_mine", who=("Station and ramp", "5 pages"),
                              call=[ring("0+1.2", (507, 528, 1301, 139), "Ramp, gates, rooms", AI, until="1"),
                                    ring("1", (1253, 749, 555, 227), "Supplies for stranded people", HUMAN, "t")])),
    ("scene", "finance", dict(img="finance_legal_mine", who=("Finance and legal", "4 pages"),
                              call=[ring("0+1.0", (507, 493, 640, 134), "Money committed", AI, "r", until="1"),
                                    ring("1", (1253, 960, 560, 115), "Spending over the limit", HUMAN, "t", until="2"),
                                    ring("2", (1253, 693, 560, 240), "Gray-area case", HUMAN, "t")])),
    ("scene", "scoped", dict(kind="scoped")),
    ("chapter", "ch6", 6, "November 13", CODE),
    ("scene", "sim_intro", dict(img="sim_nov13_tall", cam=[(0.0, "full"), ("2", (505, 715, 1310, 310))],
                                cursor=[("1+0.4", (678, 533), True)],
                                call=[ring("1+1.2", (507, 652, 323, 42), "Systems outage", CODE, "r"),
                                      ring("2+0.3", (520, 735, 365, 85), "Starts 14:50", CODE),
                                      ring("2+2.4", (905, 800, 355, 80), "265 min", CODE),
                                      ring("2+4.2", (1280, 735, 530, 95), "No warning", HUMAN, "t")])),
    ("scene", "sim_result", dict(img="sim_nov13_tall", cam=[(0.0, (505, 1420, 1310, 760))],
                                 call=[ring("0+0.4", (510, 1575, 420, 170), "Cancelled: 9 vs 10", CODE, "t"),
                                       ring("1", (950, 1575, 420, 170), "Late: 9 vs 8", CODE, "t"),
                                       ring("2", (950, 1765, 420, 170), "41 vs 0", AI, "r"),
                                       ring("3", (510, 1952, 420, 170), "7 vs 0", AI, "r")],
                                 note="One simulated day, synthetic flights, risk dial 0.8")),
    ("scene", "sim_lesson", dict(kind="outage")),
    ("chapter", "ch7", 7, "The evidence and the limits", AI),
    ("scene", "proof", dict(kind="proof")),
    ("scene", "price", dict(kind="price")),
    ("scene", "labels", dict(img="mci_live", swap=[("1", "live_E14"), ("2", "mci_live")],
                             call=[ring("0+1.5", (507, 568, 832, 504), "Real", CODE, "r", until="0+3.6"),
                                   ring("0+2.4", (1648, 373, 160, 160), "Estimate", HUMAN, "l", until="1"),
                                   ring("1+0.2", (509, 730, 542, 350), "Synthetic", HUMAN, "r", until="2"),
                                   ring("2+0.3", (507, 373, 1301, 160), "Observes, never acts", CODE)])),
    ("scene", "next", dict(kind="next")),
    ("scene", "close", dict(kind="close", hold=3.0, exit=False)),
]
