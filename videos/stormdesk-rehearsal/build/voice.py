"""SCRIPT.md -> one Kokoro wav per phrase -> one wav per scene, plus build/timing.json with each phrase's offset.

    python build/voice.py            (from the video folder; ffmpeg and ffprobe on PATH)
Phrases already rendered with the same text are reused.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PH = ROOT / "assets" / "voice" / "phrases"
SC = ROOT / "assets" / "voice"
VOICE, SPEED = "am_michael", 1.0
LEAD, GAP, TAIL = 0.35, 0.30, 0.70          # seconds before the first phrase, between phrases, after the last


def scenes() -> list[tuple[str, str, list[str]]]:
    out, chapter = [], ""
    for line in (ROOT / "SCRIPT.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            chapter = line[3:].split(". ", 1)[-1]
        m = re.match(r"- \*\*(\w+)\*\*(?: \([^)]*\))?: (.+)", line)
        if m:
            out.append((m.group(1), chapter, [p.strip() for p in m.group(2).split("|") if p.strip()]))
    return out


def dur(p: Path) -> float:
    with wave.open(str(p)) as w:
        return w.getnframes() / w.getframerate()


def main() -> None:
    PH.mkdir(parents=True, exist_ok=True)
    timing = []
    for sid, chapter, phrases in scenes():
        files, cues, t = [], [], LEAD
        for i, text in enumerate(phrases):
            h = hashlib.sha1(f"{VOICE}|{SPEED}|{text}".encode()).hexdigest()[:8]
            f = PH / f"{sid}_{i:02d}_{h}.wav"
            if not f.exists():
                r = subprocess.run(["npx", "hyperframes@0.9.77", "tts", text, "-v", VOICE, "-s", str(SPEED), "-o", str(f)],
                                   capture_output=True, text=True, shell=sys.platform == "win32")
                if not f.exists():
                    sys.exit(f"tts failed for {sid} {i}: {r.stderr[-400:]}")
            d = dur(f)
            cues.append({"i": i, "text": text, "start": round(t, 3), "end": round(t + d, 3)})
            files.append(f)
            t += d + GAP
        total = round(t - GAP + TAIL, 3)
        # concat: lead silence, phrase, gap, ..., tail silence
        parts, inputs = [], []
        for j, f in enumerate(files):
            inputs += ["-i", str(f)]
        filt = []
        for j in range(len(files)):
            pad = GAP if j < len(files) - 1 else TAIL
            filt.append(f"[{j}:a]aresample=24000,apad=pad_dur={pad}[a{j}]")
        filt.append(f"aevalsrc=0:d={LEAD}:s=24000[lead]")
        filt.append("[lead]" + "".join(f"[a{j}]" for j in range(len(files))) + f"concat=n={len(files) + 1}:v=0:a=1[out]")
        out = SC / f"{sid}.wav"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(filt), "-map", "[out]",
                        "-ac", "1", "-ar", "24000", str(out)], check=True)
        real = dur(out)
        timing.append({"id": sid, "chapter": chapter, "duration": round(max(real, total), 3), "cues": cues})
        print(f"{sid:12s} {real:6.2f}s  {len(phrases)} phrases", flush=True)
    (ROOT / "build" / "timing.json").write_text(json.dumps(timing, indent=1), encoding="utf-8")
    print("total", round(sum(s["duration"] for s in timing), 1), "s")


if __name__ == "__main__":
    main()
