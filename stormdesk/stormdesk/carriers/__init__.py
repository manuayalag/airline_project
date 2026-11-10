"""Carrier packs: everything that is specific to one airline lives in `carriers/<key>/pack.py`.

The core (rules, solvers, agents, workflow, UI) reads the active pack and never hard-codes an airline.
Select the pack with the STORMDESK_CARRIER environment variable (default: southwest).
"""

from __future__ import annotations

import importlib
import os
from functools import lru_cache

from stormdesk.carriers.base import CarrierPack

DEFAULT_CARRIER = "southwest"


@lru_cache(maxsize=None)
def load_pack(key: str | None = None) -> CarrierPack:
    key = key or os.environ.get("STORMDESK_CARRIER", DEFAULT_CARRIER)
    module = importlib.import_module(f"stormdesk.carriers.{key}.pack")
    pack = module.PACK
    problems = pack.validate()
    if problems:
        raise ValueError(f"Carrier pack '{key}' is invalid: " + "; ".join(problems))
    return pack


def available_packs() -> list[str]:
    here = os.path.dirname(__file__)
    return sorted(d for d in os.listdir(here) if os.path.isfile(os.path.join(here, d, "pack.py")))
