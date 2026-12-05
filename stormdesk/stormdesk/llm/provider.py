"""LLM providers: recorded (default), live Claude, and record (live + save).

- FixtureProvider replays recorded JSON answers from fixtures/llm/<agent>/<key>.json (free, deterministic, offline).
- AnthropicProvider calls Claude (claude-opus-5-5) with structured output, prompt caching on the system prompt,
  server-side refusal fallback, a per-process spending guard and cost accounting from `usage`.
- Mode: STORMDESK_LLM = fixture | anthropic | record  (record = live, and every answer is saved as a fixture).
The API key is read from the environment or stormdesk/.env and is never printed or stored elsewhere.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Protocol

from stormdesk import config

FIXTURES_DIR = config.REPO_ROOT / "fixtures" / "llm"
ENV_FILE = config.REPO_ROOT / ".env"
DEFAULT_MODEL = "claude-opus-5-5"

# USD per million tokens (Claude API reference for this project, cached 2026-10-06).
PRICES = {
    "claude-opus-5-5": {"input": 4.00, "output": 20.00, "cache_read": 0.20, "cache_write": 5.00},
    "claude-sonnet-5-5": {"input": 2.00, "output": 10.00, "cache_read": 0.10, "cache_write": 2.50},
    "claude-haiku-5-5": {"input": 0.10, "output": 0.50, "cache_read": 0.01, "cache_write": 0.125},
}


def load_env() -> None:
    """Read stormdesk/.env into os.environ without overriding values already set."""
    if not ENV_FILE.exists():
        return
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


@dataclass
class LLMRequest:
    agent: str                 # orchestrator | customer_service | aircraft_route | ...
    scenario_step: str         # e.g. "E14"
    state_version: int
    system_prompt: str
    user_content: str
    schema: dict | None = None # JSON schema for structured output
    effort: str = "low"        # low | medium | high | xhigh | max
    max_tokens: int = 8000
    purpose: str = "explain"

    def key(self) -> str:
        """Fixtures are keyed by agent + step + state version + a hash of the inputs."""
        h = hashlib.sha256((self.system_prompt + "\n" + self.user_content + json.dumps(self.schema, sort_keys=True))
                           .encode("utf-8")).hexdigest()[:12]
        return f"{self.agent}__{self.scenario_step}__v{self.state_version}__{h}"


class LLMProvider(Protocol):
    def complete(self, req: LLMRequest) -> dict: ...


class FixtureMissing(KeyError):
    pass


class BudgetExceeded(RuntimeError):
    pass


@dataclass
class Budget:
    """Per-process spending guard. Live calls stop when the cap is reached."""
    cap_usd: float
    spent_usd: float = 0.0
    calls: list = field(default_factory=list)

    @classmethod
    def from_env(cls) -> "Budget":
        load_env()
        return cls(float(os.environ.get("STORMDESK_LLM_BUDGET_USD", "10")))

    def check(self) -> None:
        if self.spent_usd >= self.cap_usd:
            raise BudgetExceeded(f"LLM budget of {self.cap_usd:.2f} USD reached ({self.spent_usd:.2f} spent)")

    def add(self, record: dict) -> None:
        self.spent_usd += record["cost_usd"]
        self.calls.append(record)


class FixtureProvider:
    """Replays recorded JSON responses. Falls back to the latest fixture for the same agent and step when the
    inputs differ slightly, and marks the answer as a fallback."""

    mode = "fixture"

    def __init__(self, root: Path | None = None):
        self.root = root or FIXTURES_DIR
        self.budget = Budget(0.0)

    def complete(self, req: LLMRequest) -> dict:
        exact = self.root / req.agent / f"{req.key()}.json"
        if exact.exists():
            out = json.loads(exact.read_text(encoding="utf-8"))
            out.setdefault("_meta", {})["mode"] = "fixture"
            return out
        candidates = sorted((self.root / req.agent).glob(f"{req.agent}__{req.scenario_step}__*.json"))
        if candidates:
            out = json.loads(candidates[-1].read_text(encoding="utf-8"))
            out.setdefault("_meta", {}).update({"fixture_fallback": candidates[-1].name, "mode": "fixture"})
            return out
        raise FixtureMissing(f"No fixture for {req.agent} at {req.scenario_step}. Record one with STORMDESK_LLM=record.")

    def save(self, req: LLMRequest, response: dict) -> Path:
        path = self.root / req.agent / f"{req.key()}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(response, indent=2, ensure_ascii=False), encoding="utf-8")
        return path


class AnthropicProvider:
    """Live Claude. Structured output via output_config.format; refusals retried server-side (fallbacks "default");
    the stable system prompt is cached; cost is computed from usage and checked against the budget."""

    mode = "anthropic"

    def __init__(self, model: str = DEFAULT_MODEL, record: bool = False, budget: Budget | None = None):
        import anthropic
        load_env()
        if not os.environ.get("ANTHROPIC_API_KEY"):
            raise RuntimeError("ANTHROPIC_API_KEY is not set (stormdesk/.env)")
        self.anthropic = anthropic
        self.client = anthropic.Anthropic(max_retries=2, timeout=180)
        self.model = model
        self.record = record
        self.fixtures = FixtureProvider()
        self.budget = budget or Budget.from_env()

    def complete(self, req: LLMRequest) -> dict:
        self.budget.check()
        kwargs = dict(
            model=self.model,
            max_tokens=req.max_tokens,
            system=[{"type": "text", "text": req.system_prompt, "cache_control": {"type": "ephemeral"}}],
            messages=[{"role": "user", "content": req.user_content}],
            output_config={"effort": req.effort},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
        if req.schema:
            kwargs["output_config"]["format"] = {"type": "json_schema", "schema": req.schema}
        t0 = time.time()
        resp = self.client.beta.messages.create(**kwargs)
        latency_ms = int((time.time() - t0) * 1000)
        record = self._cost(req, resp, latency_ms)
        self.budget.add(record)
        if resp.stop_reason == "refusal":
            out = {"_refused": True, "_meta": record}
        else:
            text = next((b.text for b in resp.content if b.type == "text"), "")
            try:
                out = json.loads(text) if req.schema else {"text": text}
            except json.JSONDecodeError:
                out = {"_invalid_json": text[:500]}
            out["_meta"] = record
        if self.record and "_refused" not in out and "_invalid_json" not in out:
            self.fixtures.save(req, out)
        return out

    def _cost(self, req: LLMRequest, resp, latency_ms: int) -> dict:
        u = resp.usage
        p = PRICES.get(resp.model, PRICES[DEFAULT_MODEL])
        inp = getattr(u, "input_tokens", 0) or 0
        out = getattr(u, "output_tokens", 0) or 0
        cr = getattr(u, "cache_read_input_tokens", 0) or 0
        cw = getattr(u, "cache_creation_input_tokens", 0) or 0
        cost = (inp * p["input"] + out * p["output"] + cr * p["cache_read"] + cw * p["cache_write"]) / 1e6
        return {"at": datetime.now(timezone.utc).isoformat(), "agent": req.agent, "purpose": req.purpose,
                "model": resp.model, "mode": "record" if self.record else "anthropic", "input_tokens": inp,
                "output_tokens": out, "cache_read_tokens": cr, "cache_write_tokens": cw, "cost_usd": round(cost, 6),
                "latency_ms": latency_ms, "fixture_key": req.key(), "stop_reason": resp.stop_reason}


def get_provider(mode: str | None = None) -> LLMProvider:
    load_env()
    mode = mode or os.environ.get("STORMDESK_LLM", "fixture")
    if mode == "fixture":
        return FixtureProvider()
    if mode in ("anthropic", "record"):
        return AnthropicProvider(record=(mode == "record"))
    raise ValueError(f"Unknown STORMDESK_LLM mode: {mode}")
