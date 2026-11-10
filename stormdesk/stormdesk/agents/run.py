"""Run the whole system on the storm: case (code agents + gate) -> agent notes and COO briefs (LLM or degraded) -> store.

    python -m stormdesk.agents.run                 # recorded answers, degraded mode where none exist
    STORMDESK_LLM=record python -m stormdesk.agents.run   # live Claude, saving every answer as a fixture
"""

from __future__ import annotations

import os
import sys

from stormdesk.agents.runtime import explain_run
from stormdesk.core import store
from stormdesk.scenario.case import Case, write_reports


def main(mode: str | None = None) -> str:
    mode = mode or os.environ.get("STORMDESK_LLM", "fixture")
    case = Case().run()
    write_reports(case)
    notes, briefs, rt = explain_run(case, mode)
    by_source = {}
    for n in notes:
        by_source[n.source] = by_source.get(n.source, 0) + 1
    run_id = store.save_run(case, mode=mode, label=f"agents: {by_source}", llm_calls=rt.calls, notes=notes, briefs=briefs)
    spent = sum(c["cost_usd"] for c in rt.calls)
    print(f"run {run_id}: {len(notes)} agent notes {by_source}, {len(briefs)} briefs, LLM cost {spent:.3f} USD")
    if getattr(rt, "last_error", None):
        print(f"degraded mode used; last LLM error: {rt.last_error}")
    return run_id


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
