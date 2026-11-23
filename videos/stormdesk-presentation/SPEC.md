# SPEC: STORMDESK, the presentation as a film

GOAL:    a classmate or a Southwest expert who watches it can say what STORMDESK is, what each person sees and decides,
         and what the evidence and its price are; Manu can rehearse Demo Day from it.
OUTPUT:  HyperFrames, 1920 x 1080, 30 fps, MP4. Narrated (Kokoro am_michael, local). No music (no catalog sign-in).
TIME:    set by the narration (build/timing.json), about 6.5 min. The voice is the clock: every cue lands on its phrase.
LOOK:    the medium is the product itself: real STORMDESK screens, captured at 2x from the running app.
         Ground between screens: the app's own night blue #0E1624 with ink #EAF0F7, muted #B4C0D0, line #2A3A52.
         Three role colours and nothing else as accent, each with one meaning:
           code / rules  #60A5FA    AI / agents  #34D399    people / approvals  #F59E0B
         Chapter cards are full-frame floods of the colour of who acts in that chapter, ink #0E1624 on them.
         Display: Space Grotesk 700, 96-150 px, tracking -2%. Body: Inter 400/600, 34-44 px. Minimum text 28 px.
         Callouts: a 5 px rounded ring (radius 14 px) in the role colour around the real UI element, and one tag
         (Space Grotesk 600, 34 px, ink #0E1624 on the role colour, radius 10 px) attached to the ring's edge.
         Shadows only under the screen plate when it is pushed in: 0 30px 80px rgba(0,0,0,.55).
OBJECTS: the app screens (sign-in, Live Demo, Airport 3D, Decision Room, Inbox, My view per role, Simulator,
         Evaluation, MCI Live); the storm-day clock (Day 1 08:00 to Day 2 18:00); the 56-task catalog as 56 tiles;
         the hub (Orchestrator in the centre, nine specialists around it, people behind the Approval Gate).
MOTION:  camera push-ins on screens: power2.inOut, 1.1-1.6 s, scale 1.0 -> 1.35-2.2 onto the element the voice names.
         Arrivals expo.out 0.5-0.7 s; exits power3.in, 40% shorter. Rings draw in 0.45 s (clip-path), tags land
         0.12 s after their ring. Words stagger 80 ms. Tall pages scroll like a person reading (power1.inOut).
         Message stepping: the real frames swap in place with a 0.25 s blur swap.
SHOTS:   one scene per SCRIPT.md line (build/scenes.py). Seams: colour flood into each chapter card; blur swap
         between screens of one chapter; a push-through on the Decision Room option.
BANNED:  glow, neon, particles, purple or blue gradients, glass cards; three cards in a row; a title over a dimmed
         screenshot; everything fading and sliding up; titles that drift after landing; corner labels and HUD
         decoration; the logo docked in a corner; breathing or floating loops; em-dashes in visible text;
         any number not in the app, EVALUATION.md, EVALUATION_SCENARIOS.md, the catalog or the deck.
QA:      every scene's first and last frame; each callout lands on the element it names (snapshot per scene);
         synthetic data is labelled where a scene shows numbers; the live scene says "estimate"; the end card holds 3 s.
