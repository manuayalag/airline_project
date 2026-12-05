"""Build the HyperFrames project from build/scenes.py (what each scene shows) and build/timing.json (the voice clock).

    python build/build.py            (from the video folder, after build/voice.py)
Writes compositions/<scene>.html, index.html and assets/img/*.jpg (2x screens converted from assets/shots/*.png).
The generated HTML is plain HyperFrames: it can be edited by hand or in the desktop app afterwards, but a re-run of
this script overwrites it.
"""

from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import graphics as G  # noqa: E402
import scenes as S  # noqa: E402

W, H = 1920, 1080
CODE, AI, HUMAN, BAD, INK, MUTED, GROUND, PANEL, LINE = ("#60A5FA", "#34D399", "#F59E0B", "#F87171", "#EAF0F8", "#A9B6C9",
                                                         "#0B111E", "#121B2E", "#22304A")
SERIES = {"stormdesk": "#3987e5", "reactive": "#d95926"}
GSAP = '<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>'
FONTS = """@font-face{font-family:"Space Grotesk";font-weight:400;font-display:block;src:url("assets/fonts/space-grotesk-latin-400-normal.woff2") format("woff2");}
@font-face{font-family:"Space Grotesk";font-weight:700;font-display:block;src:url("assets/fonts/space-grotesk-latin-700-normal.woff2") format("woff2");}
@font-face{font-family:"Inter";font-weight:400;font-display:block;src:url("assets/fonts/inter-latin-400-normal.woff2") format("woff2");}
@font-face{font-family:"Inter";font-weight:600;font-display:block;src:url("assets/fonts/inter-latin-600-normal.woff2") format("woff2");}
@font-face{font-family:"Inter";font-weight:700;font-display:block;src:url("assets/fonts/inter-latin-700-normal.woff2") format("woff2");}"""
BASE = f"""#root{{position:absolute;inset:0;overflow:hidden;background:{GROUND};font-family:"Inter",sans-serif;color:{INK}}}
#root *{{box-sizing:border-box}}
.abs{{position:absolute}}
.disp{{font-family:"Space Grotesk",sans-serif;font-weight:700;letter-spacing:-.02em;line-height:1.04}}
.ring{{position:absolute;border:5px solid var(--c);border-radius:16px;opacity:0}}
.tag{{position:absolute;padding:10px 20px 12px;border-radius:12px;background:var(--c);color:{GROUND};font:700 36px/1.1 "Space Grotesk",sans-serif;white-space:nowrap;opacity:0}}
.who{{position:absolute;left:104px;top:72px;padding:14px 26px 16px;border-radius:14px;background:{HUMAN};color:{GROUND};font:700 44px/1 "Space Grotesk",sans-serif;opacity:0}}
.who small{{display:block;font:600 28px/1.2 "Inter",sans-serif;margin-top:8px}}
.w{{display:inline-block;opacity:0}}
.src{{position:absolute;left:104px;bottom:54px;font:400 28px/1.3 "Inter",sans-serif;color:{MUTED};opacity:0}}"""

SFX_FILES = {"click": "click.mp3", "soft": "click-soft.mp3", "whoosh": "whoosh.mp3", "whoosh2": "whoosh-short.mp3",
             "pop": "pop.mp3", "error": "error.mp3", "note": "notification.mp3", "riser": "riser.mp3",
             "impact": "impact-bass-1.mp3"}
SFX_LEN = {"click": .36, "soft": .36, "whoosh": .57, "whoosh2": .57, "pop": .72, "error": 1.6, "note": 2.45, "riser": 10.0,
           "impact": 2.1}
SFX_VOL = {"click": .45, "soft": .4, "whoosh": .32, "whoosh2": .3, "pop": .35, "error": .3, "note": .35, "riser": .3,
           "impact": .45}


# ---------------------------------------------------------------- time and helpers

class Clock:
    def __init__(self, t: dict):
        self.cues, self.dur = t["cues"], t["duration"]

    def __call__(self, v) -> float:
        """3 -> cue 3 start; '3e' -> cue 3 end; '3+0.5' -> cue 3 start + 0.5; 1.25 (float) -> seconds; 'end' -> duration."""
        if isinstance(v, float):
            return v
        if isinstance(v, int):
            return self.cues[v]["start"]
        m = re.fullmatch(r"(end|\d+)(e?)([+-][\d.]+)?", v)
        base = self.dur if m.group(1) == "end" else self.cues[int(m.group(1))]["end" if m.group(2) else "start"]
        return round(base + float(m.group(3) or 0), 3)


def words(text: str, pre: str, cls: str = "w") -> tuple[str, list[str]]:
    """Split a line into word spans; **word** marks the accent word (coloured by the caller's CSS .acc)."""
    out, ids = [], []
    for i, tok in enumerate(text.split(" ")):
        acc = tok.startswith("**")
        tok = tok.strip("*")
        wid = f"{pre}{i}"
        ids.append(wid)
        out.append(f'<span class="{cls}{" acc" if acc else ""}" id="{wid}">{html.escape(tok)}</span>')
    return " ".join(out), ids


def arr(ids) -> str:
    return "[" + ",".join(f'"#{i}"' for i in ids) + "]"


def word_in(ids, t, stagger=.07) -> str:
    return (f'tl.fromTo({arr(ids)},{{opacity:0,filter:"blur(8px)"}},{{opacity:1,filter:"blur(0px)",duration:.16,'
            f'stagger:{stagger},ease:"power2.out"}},{t:.3f});')


def fade_out(sel_ids, t, d=.22) -> str:
    return f'tl.to({arr(sel_ids)},{{opacity:0,filter:"blur(8px)",duration:{d},ease:"power3.in"}},{t:.3f});'


def scene_file(sid: str, css: str, body: str, js: list[str], bg: str | None = None) -> str:
    bgcss = f"#root{{background:{bg}}}" if bg else ""
    return f"""<template>
<style>
{FONTS}
{BASE}
{bgcss}
{css}
</style>
<div id="root" data-composition-id="{sid}" data-width="{W}" data-height="{H}">
{body}
</div>
{GSAP}
<script>
const tl=gsap.timeline({{paused:true}});
{chr(10).join(js)}
window.__timelines=window.__timelines||{{}};
window.__timelines["{sid}"]=tl;
</script>
</template>
"""


# ---------------------------------------------------------------- screens

IMG_DIR = ROOT / "assets" / "img"
_sizes: dict[str, tuple[int, int]] = {}


def img(name: str) -> tuple[str, int]:
    """Convert assets/shots/<name>.png to assets/img/<name>.jpg once; return (path, plate height at 1920 wide)."""
    if name not in _sizes:
        src = ROOT / "assets" / "shots" / f"{name}.png"
        dst = IMG_DIR / f"{name}.jpg"
        im = Image.open(src)
        if not dst.exists() or dst.stat().st_mtime < src.stat().st_mtime:
            IMG_DIR.mkdir(parents=True, exist_ok=True)
            im.convert("RGB").save(dst, quality=90, optimize=True)
        _sizes[name] = im.size
    w, h = _sizes[name]
    return f"assets/img/{name}.jpg", round(h * W / w)


def cam_state(rect, plate_h: int, s: float | None = None) -> tuple[float, float, float]:
    if rect == "full":
        return 1.0, 0.0, 0.0
    rx, ry, rw, rh = rect
    if s is None:
        s = min(W * .86 / rw, H * .80 / rh, 2.4)
    s = max(s, 1.0)
    x = W / 2 - s * (rx + rw / 2)
    y = H / 2 - s * (ry + rh / 2)
    x = min(0.0, max(W - s * W, x))
    y = min(0.0, max(H - s * plate_h, y))
    return round(s, 4), round(x, 1), round(y, 1)


def screen(sid: str, sp: dict, c: Clock) -> tuple[str, list]:
    if sp.get("video"):                                   # a real clip as the plate (frame-exact recording of the app)
        path, ph = sp["video"], sp.get("video_h", H)
    else:
        path, ph = img(sp["img"])
    ph_cam = max([ph] + [img(nm)[1] for _, nm in sp.get("swap", [])])
    sfx = list(sp.get("sfx", []))
    cams = []                                            # (start, dur, (s,x,y))
    for k in sp.get("cam", [("0", "full")]):
        t, rect = c(k[0]), k[1]
        opts = k[2] if len(k) > 2 else {}
        cams.append((t, opts.get("d", 1.1), cam_state(rect, ph_cam, opts.get("s"))))
    cams.sort(key=lambda x: x[0])
    body = [f'<div class="abs" id="{sid}-cam" data-hold style="left:0;top:0;width:{W}px;height:{ph}px;transform-origin:0 0">',
            (f'<video class="abs clip" id="{sid}-v" src="{path}" data-start="{c(sp.get("video_at", 0.0)):.3f}" '
             f'data-duration="{c.dur - c(sp.get("video_at", 0.0)):.3f}" data-track-index="0" muted playsinline '
             f'style="left:0;top:0;width:{W}px;height:{ph}px;object-fit:cover"></video>'
             if sp.get("video") else
             f'<img class="abs" id="{sid}-i0" src="{path}" style="left:0;top:0;width:{W}px;height:{ph}px">')]
    swaps = []
    for j, (t, nm) in enumerate(sp.get("swap", []), start=1):
        p2, ph2 = img(nm)
        body.append(f'<img class="abs" id="{sid}-i{j}" src="{p2}" style="left:0;top:0;width:{W}px;height:{ph2}px;opacity:0">')
        swaps.append((c(t), f"{sid}-i{j}"))
    body.append("</div>")
    js = []
    s0 = cams[0][2]
    js.append(f'tl.set("#{sid}-cam",{{scale:{s0[0]},x:{s0[1]},y:{s0[2]}}},0);')
    if sp.get("enter", True):
        js.append(f'tl.fromTo("#{sid}-cam",{{opacity:0,filter:"blur(10px)"}},{{opacity:1,filter:"blur(0px)",duration:.4,ease:"expo.out"}},0);')
    for t, d, (s, x, y) in cams[1:]:
        js.append(f'tl.to("#{sid}-cam",{{scale:{s},x:{x},y:{y},duration:{d},ease:"power2.inOut"}},{t:.3f});')
    base_id = f"{sid}-v" if sp.get("video") else f"{sid}-i0"
    for n, (t, wid) in enumerate(swaps):
        js.append(f'tl.fromTo("#{wid}",{{opacity:0,filter:"blur(6px)"}},{{opacity:1,filter:"blur(0px)",duration:.25,ease:"power2.out"}},{t:.3f});')
        for older in [base_id] + [w for _, w in swaps[:n]]:          # hide what is underneath, so a shorter image never shows the previous one below it
            js.append(f'tl.set("#{older}",{{opacity:0}},{t + .26:.3f});')

    def state_at(t):
        cur = cams[0]
        for cm in cams:
            if cm[0] <= t + 1e-6:
                cur = cm
        return cur

    call_starts = sorted(c(co["t"]) for co in sp.get("call", []))
    for n, co in enumerate(sp.get("call", [])):
        t = c(co["t"])
        st = state_at(t)
        t = max(t, st[0] + (st[1] if st is not cams[0] else 0))
        s, x, y = st[2]
        nxt = [cm[0] for cm in cams if cm[0] > t + 1e-6]
        later = [x for x in call_starts if x > c(co["t"]) + 1e-6]
        end = c(co["until"]) if "until" in co else min([c.dur - .35] + [x - .05 for x in nxt] + [x + .1 for x in later])
        pad = co.get("pad", 12)
        rx, ry, rw, rh = co["rect"]
        L, T, Wd, Ht = s * rx + x - pad, s * ry + y - pad, s * rw + 2 * pad, s * rh + 2 * pad
        col = co.get("c", AI)
        rid, gid = f"{sid}-r{n}", f"{sid}-t{n}"
        body.append(f'<div class="ring" id="{rid}" style="--c:{col};left:{L:.0f}px;top:{T:.0f}px;width:{Wd:.0f}px;height:{Ht:.0f}px"></div>')
        js.append(f'tl.fromTo("#{rid}",{{opacity:1,clipPath:"inset(0 100% 0 0 round 16px)"}},{{clipPath:"inset(0 0% 0 0 round 16px)",duration:.45,ease:"power3.out"}},{t:.3f});')
        js.append(f'tl.to("#{rid}",{{opacity:0,duration:.2,ease:"power3.in"}},{end - .2:.3f});')
        if co.get("label"):
            pos = co.get("pos", "b")
            if pos == "b" and T + Ht + 76 > H - 40:
                pos = "t"
            if pos == "t" and T - 76 < 40:
                pos = "b"
            if pos == "b":
                st_css = f"left:{max(60, L):.0f}px;top:{T + Ht + 12:.0f}px"
            elif pos == "t":
                st_css = f"left:{max(60, L):.0f}px;top:{T - 72:.0f}px"
            elif pos == "r":
                st_css = f"left:{L + Wd + 14:.0f}px;top:{T:.0f}px"
            else:
                st_css = f"right:{W - L + 14:.0f}px;top:{T:.0f}px"
            body.append(f'<div class="tag" id="{gid}" style="--c:{col};{st_css}">{html.escape(co["label"])}</div>')
            js.append(f'tl.fromTo("#{gid}",{{opacity:0,filter:"blur(6px)"}},{{opacity:1,filter:"blur(0px)",duration:.18,ease:"power2.out"}},{t + .12:.3f});')
            js.append(f'tl.to("#{gid}",{{opacity:0,duration:.18,ease:"power3.in"}},{end - .18:.3f});')
        if co.get("sfx"):
            sfx.append((t, co["sfx"]))
    # cursor: moves in screen space to a plate point, then clicks
    if sp.get("cursor"):
        body.append(f'<svg class="abs" id="{sid}-cur" width="44" height="52" viewBox="0 0 22 26" style="left:0;top:0;opacity:0">'
                    f'<path d="M2 2 L2 21 L7 16.5 L10.5 24 L14 22.5 L10.6 15.2 L17.5 15.2 Z" fill="#fff" stroke="#0B111E" stroke-width="1.6" stroke-linejoin="round"/></svg>')
        first = True
        for k in sp["cursor"]:
            t, (px, py) = c(k[0]), k[1]
            s, x, y = state_at(t)[2]
            sx, sy = s * px + x, s * py + y
            if first:
                js.append(f'tl.fromTo("#{sid}-cur",{{opacity:0,x:{sx + 260:.0f},y:{sy + 220:.0f}}},{{opacity:1,x:{sx:.0f},y:{sy:.0f},duration:.7,ease:"power3.out"}},{t - .75:.3f});')
                first = False
            else:
                js.append(f'tl.to("#{sid}-cur",{{x:{sx:.0f},y:{sy:.0f},duration:.6,ease:"power2.inOut"}},{t - .65:.3f});')
            if len(k) > 2 and k[2]:
                js.append(f'tl.to("#{sid}-cur",{{scale:.82,duration:.07,ease:"power2.out"}},{t:.3f});')
                js.append(f'tl.to("#{sid}-cur",{{scale:1,duration:.12,ease:"power2.out"}},{t + .07:.3f});')
                sfx.append((t, "click"))
        last_t = max(c(k[0]) for k in sp["cursor"])
        js.append(f'tl.to("#{sid}-cur",{{opacity:0,duration:.25}},{min(c.dur - .5, last_t + 1.2):.3f});')
    if sp.get("who"):
        who, sub = sp["who"] if isinstance(sp["who"], tuple) else (sp["who"], "")
        body.append(f'<div class="who" id="{sid}-who">{html.escape(who)}{f"<small>{html.escape(sub)}</small>" if sub else ""}</div>')
        js.append(f'tl.fromTo("#{sid}-who",{{opacity:0,x:-30}},{{opacity:1,x:0,duration:.55,ease:"expo.out"}},.25);')
        js.append(f'tl.to("#{sid}-who",{{opacity:0,x:-20,duration:.25,ease:"power3.in"}},{min(c.dur - .4, sp.get("who_until", 4.2)):.3f});')
    if sp.get("bar"):                                     # app capture shrunk a little so the note gets its own strip below it
        body = ['<div class="abs" style="left:0;top:0;width:1920px;height:1080px;overflow:hidden;border-radius:14px;'
                'transform:scale(.935);transform-origin:50% 0">'] + body + ["</div>"]
    if sp.get("note"):
        pos = ("left:auto;right:62px;bottom:14px;top:auto;padding:0;background:none" if sp.get("bar") else
               "left:auto;right:40px;top:24px;bottom:auto;padding:6px 14px;border-radius:8px;background:rgba(11,17,30,.82)")
        body.append(f'<div class="src" id="{sid}-src" style="{pos};font-size:28px">{html.escape(sp["note"])}</div>')
        js.append(f'tl.to("#{sid}-src",{{opacity:1,duration:.3}},.6);')
    js.append(f'tl.to("#{sid}-cam",{{opacity:0,filter:"blur(8px)",duration:.22,ease:"power3.in"}},{c.dur - .24:.3f});')
    return scene_file(sid, "", "\n".join(body), js), sfx


# ---------------------------------------------------------------- graphic scenes

def lines_scene(sid: str, sp: dict, c: Clock) -> tuple[str, list]:
    """Large lines landing one by one on their cues; optional coloured accent words."""
    body, js, sfx = [], [], list(sp.get("sfx", []))
    top = sp.get("top", 300)
    for n, (t, text, size, color) in enumerate(sp["lines"]):
        markup, ids = words(text, f"{sid}-l{n}w")
        body.append(f'<div class="abs disp {sid}-x" data-hold style="left:{sp.get("left", 150)}px;top:{top}px;font-size:{size}px;color:{color};'
                    f'width:{W - 2 * sp.get("left", 150)}px">{markup}</div>')
        top += int(size * 1.22) + sp.get("gap", 18)
        js.append(word_in(ids, c(t)))
    css = ".acc{color:var(--acc)}" + "".join(f"#{sid}-l{n}w0{{color:{col}}}" for n, col in sp.get("first_word_colors", {}).items())
    if sp.get("src"):
        body.append(f'<div class="src {sid}-x" id="{sid}-src">{html.escape(sp["src"])}</div>')
        js.append(f'tl.to("#{sid}-src",{{opacity:1,duration:.3}},{c(sp.get("src_t", "0")):.3f});')
    js.append(f'tl.to(".{sid}-x",{{opacity:0,filter:"blur(8px)",duration:.22,ease:"power3.in"}},{c.dur - .24:.3f});')
    return scene_file(sid, css, "\n".join(body), js), sfx


def chapter(sid: str, num: int, title: str, color: str) -> str:
    markup, ids = words(title, f"{sid}-w")
    body = (f'<div class="abs" id="{sid}-fl" style="inset:0;background:{color}"></div>'
            f'<div class="abs disp {sid}-x" id="{sid}-n" style="left:150px;top:330px;font-size:46px;color:{GROUND};opacity:0">Part {num}</div>'
            f'<div class="abs disp {sid}-x" style="left:150px;top:400px;width:1620px;font-size:150px;color:{GROUND}">{markup}</div>')
    js = [f'tl.fromTo("#{sid}-fl",{{clipPath:"inset(0 100% 0 0)"}},{{clipPath:"inset(0 0% 0 0)",duration:.45,ease:"power2.inOut"}},0);',
          f'tl.fromTo("#{sid}-n",{{opacity:0}},{{opacity:1,duration:.2}},.38);',
          word_in(ids, .45, .09),
          f'tl.to(".{sid}-x",{{opacity:0,filter:"blur(8px)",duration:.2,ease:"power3.in"}},2.32);',
          f'tl.to("#{sid}-fl",{{clipPath:"inset(0 0 0 100%)",duration:.42,ease:"power3.in"}},2.36);']
    return scene_file(sid, "", body, js, bg="transparent")


def custom(sid: str, sp: dict, c: Clock) -> tuple[str, list]:
    fn = getattr(G, "scene_" + sp["kind"])
    css, body, js, sfx = fn(sid, sp, c)
    if sp.get("exit", True):
        js.append(f'tl.to("#{sid}-all",{{opacity:0,filter:"blur(8px)",duration:.24,ease:"power3.in"}},{c.dur - .26:.3f});')
    body = f'<div class="abs" id="{sid}-all" data-hold style="inset:0">{body}</div>'
    return scene_file(sid, css, body, js, bg=sp.get("bg")), sfx


# ---------------------------------------------------------------- assembly

def main() -> None:
    timing = {t["id"]: t for t in json.loads((ROOT / "build" / "timing.json").read_text(encoding="utf-8"))}
    comp = ROOT / "compositions"
    comp.mkdir(exist_ok=True)
    for old in comp.glob("*.html"):
        old.unlink()
    G.C.update(dict(CODE=CODE, AI=AI, HUMAN=HUMAN, BAD=BAD, INK=INK, MUTED=MUTED, GROUND=GROUND, PANEL=PANEL, LINE=LINE, **{
        "STORMDESK": SERIES["stormdesk"], "REACTIVE": SERIES["reactive"]}))
    G.helpers.update(dict(words=words, arr=arr, word_in=word_in, fade_out=fade_out, img=img))
    hosts, audio, t, z = [], [], 0.0, 1
    sfx_all = []
    track_note = []
    for item in S.ORDER:
        if item[0] == "chapter":
            _, cid, num, title, color = item
            start = max(0.0, t - .45)
            (comp / f"{cid}.html").write_text(chapter(cid, num, title, color), encoding="utf-8")
            hosts.append((cid, start, 2.8, 2, 50))
            sfx_all.append((start + .02, "whoosh"))
            t = start + 2.35
            continue
        sid, sp = item[1], item[2]
        if sid not in timing:
            sys.exit(f"no voice timing for {sid}: run build/voice.py")
        c = Clock(timing[sid])
        voice_d = c.dur
        c.dur = round(c.dur + sp.get("hold", 0), 3)
        kind = sp.get("kind", "screen")
        if kind == "screen":
            doc, sfx = screen(sid, sp, c)
        elif kind == "lines":
            doc, sfx = lines_scene(sid, sp, c)
        else:
            doc, sfx = custom(sid, sp, c)
        (comp / f"{sid}.html").write_text(doc, encoding="utf-8")
        hosts.append((sid, t, c.dur, 1, 10))
        audio.append((sid, t, voice_d))
        for st_, name in sfx:
            sfx_all.append((t + c(st_) if not isinstance(st_, float) else t + st_, name))
        track_note.append(f"{t:7.2f}  {sid}")
        t += c.dur
    total = round(t + .2, 2)
    out = []
    for sid, st_, d, track, zi in hosts:
        out.append(f'<div id="{sid}" data-composition-id="{sid}" data-composition-src="compositions/{sid}.html" '
                   f'data-start="{st_:.3f}" data-duration="{d:.3f}" data-track-index="{track}" data-track-kind="graphics" '
                   f'data-width="{W}" data-height="{H}" style="position:absolute;inset:0;z-index:{zi}"></div>')
    for sid, st_, d in audio:
        out.append(f'<audio id="vo-{sid}" class="clip" src="assets/voice/{sid}.wav" data-start="{st_:.3f}" '
                   f'data-duration="{d:.3f}" data-track-index="3" data-volume="1"></audio>')
    for k, (st_, name) in enumerate(sorted(sfx_all)):
        out.append(f'<audio id="fx-{k:03d}" class="clip" src="assets/sfx/{SFX_FILES[name]}" data-start="{st_:.3f}" data-duration="{SFX_LEN[name]}" '
                   f'data-track-index="{4 + k % 2}" data-volume="{SFX_VOL[name]}"></audio>')
    index = f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1920, height=1080" />
    {GSAP}
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: 1920px; height: 1080px; overflow: hidden; background: {GROUND}; }}
      #root {{ position: relative; width: 100%; height: 100%; background: {GROUND}; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{total}" data-width="1920" data-height="1080">
      {chr(10).join("      " + o for o in out).strip()}
    </div>
    <script>
      const tl = gsap.timeline({{ paused: true }});
      window.__timelines = window.__timelines || {{}};
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
"""
    (ROOT / "index.html").write_text(index, encoding="utf-8")
    (ROOT / "build" / "scene_starts.txt").write_text("\n".join(track_note), encoding="utf-8")
    print(f"{len(hosts)} scenes, {len(sfx_all)} sound effects, {total:.1f} s")


if __name__ == "__main__":
    main()
