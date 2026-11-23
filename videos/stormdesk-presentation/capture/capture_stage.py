"""Record the "Agents at work" stage for the video: a still at rest, a frame-exact clip of messages travelling, the page
under the map (selected message + Inside the minds), and the position of every station so callouts land on them.

    python ../videos/stormdesk-presentation/capture/capture_stage.py --port 8501      (from stormdesk/, app running)
Frames use the stage's own drawing hook (window.__stormStage.frame), so motion is exact at 30 fps, not a screen recording.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path

from playwright.sync_api import sync_playwright

import capture_app as A
from stormdesk.ui.ux_test import wait_idle

ROOT = Path(__file__).resolve().parents[1]
FR = ROOT / "capture" / "frames"
FPS, PER_MSG = 30, 1.5
SEQ = [1, 2, 3, 12, 13, 15, 16, 17]        # event, ask, report, then two rounds of person asked -> person answers the gate


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8501)
    a = ap.parse_args()
    shutil.rmtree(FR, ignore_errors=True)
    FR.mkdir(parents=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = A.admin_ctx(b, a.port)
        pg = ctx.pages[0]
        pg.set_viewport_size({"width": 1440, "height": 900})
        A.go(pg, a.port, "airport", "Day 2 12:30 · COO decision")
        pg.wait_for_timeout(2500)
        stage = pg.locator(".stage").first
        stage.scroll_into_view_if_needed()
        # 16:9 stage for the film
        stage.evaluate("(s) => { s.style.height = Math.round(s.clientWidth * 9 / 16) + 'px' }")
        pg.wait_for_timeout(800)
        stage.screenshot(path=str(A.OUT / "stage_rest.png"))
        box = stage.bounding_box()
        geo = stage.evaluate("""(el) => {
            const s = el.getBoundingClientRect(), out = {}
            el.querySelectorAll('svg.map g.st').forEach(g => {
              const t = g.querySelector('title').textContent, r = g.getBoundingClientRect()
              out[t] = [r.left - s.left, r.top - s.top, r.width, r.height] })
            const rail = el.querySelector('svg.map rect').getBoundingClientRect()
            const side = el.querySelector('.side').getBoundingClientRect()
            const bar = el.querySelector('.bar').getBoundingClientRect()
            const map = el.querySelector('svg.map').getBoundingClientRect()
            out.__rail = [rail.left - s.left, rail.top - s.top, rail.width, rail.height]
            out.__side = [side.left - s.left, side.top - s.top, side.width, side.height]
            out.__bar = [bar.left - s.left, bar.top - s.top, bar.width, bar.height]
            out.__map = [map.left - s.left, map.top - s.top, map.width, map.height]
            out.__stage = [0, 0, s.width, s.height]
            return out }""")
        (ROOT / "capture" / "stage_geo.json").write_text(json.dumps(geo, indent=1), encoding="utf-8")
        k = 0
        for i in SEQ:
            for f in range(int(PER_MSG * FPS)):
                pg.evaluate(f"() => window.__stormStage.frame({i}, {f / FPS})")
                stage.screenshot(path=str(FR / f"f_{k:05d}.png"))
                k += 1
        print("frames", k)
        # the page under the map, after stepping to message 12 with the real Next button (selects it in Python too)
        pg.evaluate("() => window.__stormStage.frame(11, 3)")
        pg.locator("button.next").first.click()
        wait_idle(pg)
        pg.wait_for_timeout(2500)
        pg.evaluate("() => window.scrollTo(0, 0)")
        A.shot(pg, "stage_below_tall", "Airport, Agents at work: message 12 selected, its detail and Inside the minds", tall=True)
        print("stage box", box)
        b.close()
    out = ROOT / "assets" / "video"
    out.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(FR / "f_%05d.png"),
                    "-vf", "scale=1920:-2:flags=lanczos", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-g", "15",
                    str(out / "stage_play.mp4")], check=True)
    print("clip", out / "stage_play.mp4")


if __name__ == "__main__":
    main()
