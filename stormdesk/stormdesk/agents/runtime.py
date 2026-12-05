"""Agent runtime: each agent turns the facts its code produced into a note for humans; the Orchestrator turns
the notes into the COO brief.

Code already decided what is legal and feasible (solvers, kernel, gate). The LLM's job here is to interpret,
prioritize and explain, in the shared output contract below. Every note is checked for faithfulness: any number
in the text must exist in the facts the agent was given. An unfaithful or missing LLM answer is replaced by a
template note built from the same facts (degraded mode), so the system never depends on the API being up.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass

from stormdesk.llm.provider import BudgetExceeded, FixtureMissing, LLMRequest, get_provider
from stormdesk.workflow import catalog as C

NOTE_SCHEMA = {
    "type": "object",
    "properties": {
        "headline": {"type": "string", "description": "One sentence, under 20 words, with the key number"},
        "explanation": {"type": "string", "description": "2-4 plain sentences: what the agent found and why it matters"},
        "risks": {"type": "array", "items": {"type": "string"}, "description": "0-3 risks a human should know"},
        "asks": {"type": "array", "items": {"type": "string"}, "description": "Decisions this agent needs from a named person"},
        "confidence": {"type": "string", "enum": ["high", "medium", "low"]},
    },
    "required": ["headline", "explanation", "risks", "asks", "confidence"],
    "additionalProperties": False,
}

BRIEF_SCHEMA = {
    "type": "object",
    "properties": {
        "sitrep": {"type": "string", "description": "5 short lines max: situation, level, what changed"},
        "recommendation": {"type": "string", "description": "What the COO should do now, one or two sentences"},
        "decisions_needed": {"type": "array", "items": {"type": "string"}},
        "watch_items": {"type": "array", "items": {"type": "string"}},
        "conflicts": {"type": "array", "items": {"type": "string"},
                      "description": "Where agents disagree and which rule settles it"},
    },
    "required": ["sitrep", "recommendation", "decisions_needed", "watch_items", "conflicts"],
    "additionalProperties": False,
}

AGENTS = {a.key: a for a in C.AGENTS}
ROLE_TITLES = {r.key: r.title for r in C.ROLES}
LEVEL_NAMES = {l.key: f"Level {l.number} · {l.name}" for l in C.LEVELS}

PREAMBLE = (
    "You are part of STORMDESK, the operations decision-support system for Southwest Airlines during a severe "
    "thunderstorm at Kansas City (MCI). Code has already computed every number, checked every safety rule and "
    "chosen feasible plans; you never change a number, never approve anything, and never soften a safety block. "
    "Your job is to explain your department's findings to the people who must act, in plain English, using only "
    "the facts given. Every number you write must appear in the facts. If a fact is missing, say so instead of "
    "guessing. Humans decide; flight release, airworthiness, fatigue and airport closure are human-only calls."
)


def system_prompt(agent_key: str) -> str:
    a = AGENTS[agent_key]
    role = f"You are the {a.name} agent" + (f" (a sub-agent of {AGENTS[a.parent].name})" if a.parent else "") + f". Mission: {a.mission}."
    return PREAMBLE + "\n\n" + role


@dataclass
class Note:
    event_id: str
    agent: str
    headline: str
    explanation: str
    risks: list
    asks: list
    confidence: str
    source: str            # llm | fixture | template
    faithful: bool
    cost_usd: float = 0.0


_NUM = re.compile(r"(?<![A-Za-z])\d[\d,]*(?:\.\d+)?")


def numbers_in(text: str) -> set[str]:
    return {n.replace(",", "").rstrip(".") for n in _NUM.findall(text)}


def faithful(note: dict, facts: dict) -> bool:
    """Every number in the note's text must appear in the facts (IDs like F31 or A02 count as facts too)."""
    allowed = numbers_in(json.dumps(facts, default=str))
    allowed |= {str(int(float(x))) for x in allowed if re.fullmatch(r"\d+\.\d+", x)}
    text = []                       # every text field: agent notes and COO briefs use different keys
    for key, value in note.items():
        if key not in ("confidence", "source", "faithful") and not key.startswith("_"):
            text += [str(v) for v in (value if isinstance(value, list) else [value])]
    text = " ".join(text)
    return numbers_in(text) <= allowed


def facts_for(steps: list[dict], snapshot: dict) -> dict:
    return {
        "event": steps[0]["event"], "time": steps[0]["time"], "level": snapshot.get("level"),
        "steps": [{"task": f"{s['task_id']} {s['task']}", "tier": s["tier"], "result": s["decision"] or s["status"],
                   "detail": s["detail"], "numbers": s["numbers"]} for s in steps],
        "picture": {k: snapshot.get(k) for k in ("departures_remaining", "pax_remaining", "ramp_open", "approvals_so_far")},
    }


def template_note(event_id: str, agent: str, steps: list[dict]) -> Note:
    """Degraded mode: a note built only from the code's own words."""
    first = steps[0]
    head = first["detail"].split(". ")[0].rstrip(".") + "."
    rest = " ".join(s["detail"] for s in steps)
    asks = [f"{s['task']} (approver: {ROLE_TITLES.get(s['approver'], s['approver'])})" for s in steps if s["tier"] == "T2"]
    asks += [f"Human-only decision: {s['task']} (decided by: {ROLE_TITLES.get(s['approver'], s['approver'])})"
             for s in steps if s["tier"] == "T3"]
    risks = [s["detail"] for s in steps if s["task_id"] in ("CP-04", "MX-02", "SC-01") and s is not first][:2]
    return Note(event_id, agent, head[:200], rest[:900], risks, asks, "high", "template", True)


def template_brief(event_id: str, notes: list[Note], snapshot: dict) -> dict:
    lines = [LEVEL_NAMES.get(snapshot.get("level"), str(snapshot.get("level"))),
             *[f"{AGENTS[n.agent].name}: {n.headline}" for n in notes[:4]]]
    asks = [a for n in notes for a in n.asks]
    human_only = [a for a in asks if a.startswith("Human-only")]
    rec = (human_only[0] if human_only else f"Approve: {asks[0]}") if asks else "No decision needed this cycle; keep monitoring."
    return {"sitrep": "\n".join(lines), "recommendation": rec,
            "decisions_needed": asks, "watch_items": [r for n in notes for r in n.risks][:4], "conflicts": [],
            "source": "template", "faithful": True}


class AgentRuntime:
    def __init__(self, mode: str | None = None):
        self.provider = get_provider(mode)
        self.calls: list[dict] = []
        self.fallbacks = 0

    def _ask(self, req: LLMRequest, facts: dict) -> tuple[dict | None, str, bool]:
        try:
            out = self.provider.complete(req)
        except (FixtureMissing, BudgetExceeded):
            return None, "template", True
        except Exception as e:                       # API down, no credit, network: degraded mode
            self.last_error = f"{type(e).__name__}: {str(e)[:160]}"
            return None, "template", True
        meta = out.pop("_meta", {})
        if meta.get("cost_usd") is not None:
            self.calls.append({**meta, "step_n": None})
        if out.get("_refused") or out.get("_invalid_json"):
            return None, "template", True
        ok = faithful(out, facts)
        if self.calls and meta.get("cost_usd") is not None:
            self.calls[-1]["faithful"] = int(ok)
        return (out if ok else None), meta.get("mode", "fixture"), ok

    def note(self, event_id: str, agent: str, steps: list[dict], snapshot: dict, state_version: int) -> Note:
        facts = facts_for(steps, snapshot)
        effort = "medium" if agent in ("aircraft_route", "customer_service") else "low"
        req = LLMRequest(agent, event_id, state_version, system_prompt(agent),
                         "Facts for this cycle (JSON):\n" + json.dumps(facts, default=str, ensure_ascii=False)
                         + "\n\nWrite your note for the Orchestrator and the human approvers.",
                         NOTE_SCHEMA, effort, 8000, "note")
        out, source, ok = self._ask(req, facts)
        if out is None:
            self.fallbacks += 1
            n = template_note(event_id, agent, steps)
            n.faithful = ok
            return n
        return Note(event_id, agent, out["headline"], out["explanation"], out["risks"], out["asks"], out["confidence"],
                    "llm" if source != "fixture" else "fixture", ok)

    def brief(self, event_id: str, notes: list[Note], snapshot: dict, state_version: int) -> dict:
        facts = {"level": snapshot.get("level"), "event": snapshot.get("event"), "time": snapshot.get("time"),
                 "notes": [{"agent": AGENTS[n.agent].name, "headline": n.headline, "explanation": n.explanation,
                            "risks": n.risks, "asks": n.asks} for n in notes],
                 "picture": {k: snapshot.get(k) for k in ("departures_remaining", "pax_remaining", "ramp_open",
                                                          "approvals_so_far", "cost_ledger_usd")},
                 "options": [{k: o[k] for k in ("option", "cancelled", "pax_on_cancelled", "pcs", "pcs_status")}
                             for o in snapshot.get("options", [])]}
        req = LLMRequest("orchestrator", event_id, state_version, system_prompt("orchestrator"),
                         "Agent notes and the current picture (JSON):\n" + json.dumps(facts, default=str, ensure_ascii=False)
                         + "\n\nWrite the COO brief. Lexicographic order for any trade-off: safety and legality, vulnerable "
                           "passengers, tomorrow's first wave, passengers, cost.", BRIEF_SCHEMA, "high", 12000, "brief")
        out, source, ok = self._ask(req, facts)
        if out is None:
            return template_brief(event_id, notes, snapshot)
        out.update({"source": "llm" if source != "fixture" else "fixture", "faithful": ok})
        return out


def explain_run(case, mode: str | None = None) -> tuple[list[Note], dict, AgentRuntime]:
    """Notes for every (event, agent) pair and one COO brief per event."""
    from dataclasses import asdict
    rt = AgentRuntime(mode)
    steps = [asdict(s) for s in case.steps]
    snaps = {s["event_id"]: s for s in case.snapshots}
    notes, briefs = [], {}
    for ev in dict.fromkeys(s["event_id"] for s in steps):
        ev_steps = [s for s in steps if s["event_id"] == ev and s["agent"] != "orchestrator"]
        by_agent: dict[str, list] = {}
        for s in ev_steps:
            by_agent.setdefault(s["agent"], []).append(s)
        ev_notes = [rt.note(ev, a, ss, snaps.get(ev, {}), snaps.get(ev, {}).get("state_version", 0))
                    for a, ss in by_agent.items()]
        notes += ev_notes
        briefs[ev] = rt.brief(ev, ev_notes, snaps.get(ev, {}), snaps.get(ev, {}).get("state_version", 0))
    return notes, briefs, rt
