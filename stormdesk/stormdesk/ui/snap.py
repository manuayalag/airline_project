"""Screenshot every page of a running STORMDESK app (for review, the demo video and the docs).

    streamlit run stormdesk/ui/app.py --server.port 8599   (in another terminal)
    python -m stormdesk.ui.snap --port 8599 --out reports/screens [--moment 11]
Uses Playwright with any local Chromium (set CHROME_PATH to a chrome / chrome-headless-shell executable).
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

PAGES = {"control": "", "agents": "agents", "decision": "decision", "inbox": "inbox", "insights": "insights", "audit": "audit"}


def shoot(port: int, out: Path, width: int = 1500, height: int = 1100, pages=None) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    exe = os.environ.get("CHROME_PATH")
    done = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=exe, args=["--no-sandbox"]) if exe else p.chromium.launch()
        page = browser.new_page(viewport={"width": width, "height": height})
        for name, path in (pages or PAGES).items():
            page.goto(f"http://localhost:{port}/{path}", wait_until="networkidle", timeout=90000)
            page.wait_for_selector("h1", timeout=90000)
            page.wait_for_timeout(1500)
            page.wait_for_function("!document.querySelector('[data-testid=\"stStatusWidget\"]')", timeout=180000)
            page.wait_for_timeout(3500)                      # charts and the agent graph finish drawing
            f = out / f"{name}.png"
            page.screenshot(path=str(f), full_page=True)
            done.append(f)
        browser.close()
    return done


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8599)
    ap.add_argument("--out", default="reports/screens")
    a = ap.parse_args()
    for f in shoot(a.port, Path(a.out)):
        print(f)
