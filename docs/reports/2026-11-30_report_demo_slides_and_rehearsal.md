# Report 2026-11-30: live demo inside the deck, rehearsal video, honest wording on vulnerable passengers

## What changed
- **Deck** (https://claude.ai/artifact/VKpM5nKPLs5i27NapdjvnX, version 14): now 17 slides. Five new slides (8 to 12), one per demo stop. Each has a real app capture, what is real, estimated or synthetic, the click path, and speaker notes with CLICK, SAY and a fallback. Slide 9 plays the 12-second recording of the agents at work. Slide 7 notes now describe Plan A (live app) and Plan B (slides 8 to 12).
- **Wording**: the evidence slide (13) and demo stop 5 now say "In the simulation" / "in the model" before "no minors or wheelchair passengers without a seat". There is a new IF ASKED answer on where the 127 comes from.
- **Rehearsal video** (`videos/stormdesk-rehearsal/`, not committed): numbering is now "Slide N of 17". On the demo stops the app capture is scaled to 93.5% so the slide label sits in its own strip and no longer covers app text. The voice lines are updated to match the deck.
- `docs/PRESENTER_NOTES.md`: 17 sections, matching the deck.

## Evidence
- Source of the vulnerable-passenger counts (checked today):
  - The 69 unaccompanied minors and 291 wheelchair passengers come from the class file `Southwest_MCI_Disruption_Recovery_Dataset.xlsx`, sheet "Passenger Recovery", which has 67 flights and 9,017 booked.
  - The individual passengers are synthetic (`data/synth.py`), generated to keep those totals.
  - The 127 to 0 is a simulator output (`sim/storm_sim.py`, 50 seeds, EVALUATION.md). The zero follows from the vulnerable-first passenger solver.
- Deck slides were rendered locally before publishing and checked visually.
- Video: the HyperFrames check passed and snapshots at 131, 146, 175 and 192 s show the label clear of the app. Duration after build: 283.7 s.

## Limits
- The demo captures were taken earlier. The live airport numbers in slide 8 are from that moment, not from Demo Day.
- The 127 to 0 is not a forecast of Southwest results. The deck and the notes now say so out loud, not only in the footer.

## Open decisions
- The length of the Demo Day slot is unknown. The deck runs about 10 minutes live. A 5-minute cut is in `docs/SCENARIOS_PLAN.md`.
- The 07:00 reserve timing bug is still open.
