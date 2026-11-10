"""LLM providers. Agents call `provider.complete(...)`; the active provider is chosen by STORMDESK_LLM.

fixture   (default) replays recorded responses: offline, free, deterministic
anthropic (later)   calls the Claude API; `record=True` saves answers as new fixtures
"""
