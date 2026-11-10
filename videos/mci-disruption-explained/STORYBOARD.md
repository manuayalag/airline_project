---
format: 1920x1080
duration: 202s
message: "A storm at MCI is an airline-system problem: every decision creates another constraint, time removes options, and agents need one reconciled truth."
arc: Hook, Case, Thesis, How ops work, Numbers, Walls, Data truth, Stakeholders, Extreme cases, Success, Agentic system, Close
audience: ID-701 grad students presenting an agentic AI ops system
mode: autonomous
music: none
---

## Video direction

One continuous briefing-style film on a warm cream canvas with a single cobalt accent (Blue Professional). Motion is calm and diagrammatic: lines draw, cards cascade on the spoken cue, numbers count up, then hold still. Red is used only inline for broken / blocked / negative signals. No stock imagery. Dense frames (7, 12) are followed by quieter ones; frames 3 and 13 are deliberate stillness beats.

## Frame 1 — Hook: the storm is coming

- scene: Storm rings expand toward an MCI dot; stat chips 67 flights / 9,000 passengers count up
- duration: 10.837s
- transition_in: cut
- status: animated
- voiceover: "Tuesday night. A storm is heading for Kansas City. Southwest has sixty seven flights and nine thousand passengers in its path. Here is everything you need to know."
- src: compositions/frames/01-hook.html
- type: hook
- persuasion: Shocking stat + stakes
- beat: dread
- blueprint: dataviz-countup
- focal: MCI dot with concentric storm rings
- roles: MCI dot + rings = foreground; stat chips = supporting

Scene 1 (0-3s): cobalt MCI dot draws in, storm rings expand from the left edge toward it. Scene 2 (3-8s): chips '67 flights' and '9,000 pax' count up on their spoken cue. Scene 3 (8s-end): tag 'EVERYTHING YOU NEED TO KNOW' settles; hold.

## Frame 2 — The case timeline

- scene: Horizontal timeline with 4 milestones: forecast 50 to 90 percent, 11:15 GDP, 12:20 Ground Stop, 18:00 catastrophic 12-36h
- duration: 16.512s
- transition_in: crossfade
- status: animated
- voiceover: "Here is the case. Forecast confidence climbs from fifty to ninety percent. At eleven fifteen, the FAA slows arrivals. At twelve twenty, it stops them completely. By six p.m., the airport may be down for up to thirty six hours."
- src: compositions/frames/02-timeline.html
- type: pain_point
- persuasion: Progressive disclosure
- beat: tension
- blueprint: spatial-pan-stations
- focal: horizontal timeline bar
- roles: timeline = foreground; milestone cards = supporting

Scene 1: axis draws, forecast gauge 50 to 90 percent. Scene 2: 11:15 GDP card. Scene 3: 12:20 GROUND STOP card turns red. Scene 4: 18:00 band widens to '12-36h'. Hold.

## Frame 3 — It is a system problem

- scene: 'Weather problem' struck through, replaced by 'Airline system problem'; ripple from one cancelled flight to aircraft, crew, passengers
- duration: 12.48s
- transition_in: blur-crossfade
- status: animated
- voiceover: "The COO says it best. This is no longer a weather problem. It is an airline system problem. Cancel one flight, and you strand an aircraft, a crew, and passengers three cities away."
- src: compositions/frames/03-thesis.html
- type: branding
- persuasion: Reframe / thesis
- beat: clarity
- blueprint: kinetic-type-beats
- focal: strike-through of 'weather problem' replaced by 'airline system problem'
- roles: type = foreground; ripple nodes = supporting

Scene 1: 'A weather problem' appears. Scene 2: struck through, 'An airline system problem' replaces it. Scene 3: a cancelled-flight dot sends ripples to three icons: aircraft, crew, passengers. Hold.

## Frame 4 — Planes fly chains

- scene: Three lanes (aircraft, crew, passengers) with the route chain MCI to MCO to BWI; cancelling leg 1 breaks the chain
- duration: 15.957s
- transition_in: push-slide LEFT
- status: animated
- voiceover: "Why? Because planes fly chains. Aircraft A zero one goes from Kansas City to Orlando, then Baltimore. Crews are scheduled separately from planes. Passengers connect across both. Fix one, and you can break the other two."
- src: compositions/frames/04-chains.html
- type: feature_showcase
- persuasion: Concretization by example
- beat: comprehension
- blueprint: grid-card-assemble
- focal: three-lane diagram
- roles: aircraft chain = foreground; crew lane + pax lane = supporting

Scene 1: aircraft lane draws MCI-MCO-BWI. Scene 2: crew lane appears below, offset. Scene 3: pax lane appears with connection arcs. Scene 4: leg 1 gets an X and downstream nodes turn red. Hold.

## Frame 5 — Who controls what

- scene: Southwest in the center; outer controllers FAA, Airport, TSA/CBP, Hotels/Fuel; lightning closes the ramp
- duration: 14.677s
- transition_in: crossfade
- status: animated
- voiceover: "And Southwest controls almost none of it. The FAA decides who may land. The airport closes the ramp when lightning is near. When that happens, nothing moves, even with legal crews and boarded passengers."
- src: compositions/frames/05-control.html
- type: feature_showcase
- persuasion: Systems thinking
- beat: unease
- blueprint: constellation-hub
- focal: hub diagram
- roles: Southwest hub = foreground; outer nodes = supporting; RAMP CLOSED badge = accent

Scene 1: Southwest hub only. Scene 2: outer nodes spring in as named. Scene 3: lightning icon then RAMP CLOSED badge, connectors turn dashed. Hold.

## Frame 6 — The numbers

- scene: Four metric cards counting up: 9,017 pax, 2,206 connecting, 69 minors, 291 wheelchair
- duration: 12.416s
- transition_in: push-slide LEFT
- status: animated
- voiceover: "Now the numbers. Nine thousand seventeen passengers. Two thousand two hundred of them connecting. Sixty nine unaccompanied minors. Two hundred ninety one needing wheelchair service."
- src: compositions/frames/06-numbers.html
- type: social_proof
- persuasion: Concrete numbers
- beat: weight
- blueprint: dataviz-countup
- focal: four metric cards
- roles: cards = foreground; fill bars = supporting

Scene 1: card 1 9,017 counts up. Scene 2: card 2 2,206. Scene 3: card 3 69. Scene 4: card 4 291. Hold.

## Frame 7 — The walls appear fast

- scene: Constraint rows: hotels 207 vs 1,335 needed; 7,096 pax uncovered; 13 high-risk crews; 12 maintenance-critical aircraft; reserves all at MCI
- duration: 20.117s
- transition_in: crossfade
- status: animated
- voiceover: "The walls appear fast. Hotels: two hundred seven rooms available, thirteen hundred needed. Over seven thousand passengers have no seat on a later flight. Thirteen crews are close to timing out. Twelve aircraft are near maintenance deadlines. Even the reserve crews are sitting in Kansas City."
- src: compositions/frames/07-walls.html
- type: feature_showcase
- persuasion: Escalation
- beat: urgency
- blueprint: dataviz-countup
- focal: hotel bar: 207 vs 1,335
- roles: bars = foreground; stat cards = supporting

Scene 1: hotel bars with 1,128 gap. Scene 2: 7,096 uncovered. Scene 3: 13 crews. Scene 4: 12 aircraft. Scene 5: reserves pinned to MCI. Hold.

## Frame 8 — Our files disagree

- scene: Three source tiles (docx, xlsx, slides) with conflicting totals 9,888 / 9,017 / 8,215; mismatch counters 37 and 53; merge into one truth tile
- duration: 14.165s
- transition_in: blur-crossfade
- status: animated
- voiceover: "One more warning. Our files disagree. Thirty seven aircraft types don't match. Fifty three priorities differ. Three different passenger totals. Before any AI can help, it needs one source of truth."
- src: compositions/frames/08-conflict.html
- type: pain_point
- persuasion: Surfacing a hidden problem
- beat: warning
- blueprint: grid-card-assemble
- focal: three conflicting tiles collapsing into one truth tile
- roles: tiles = foreground; mismatch counters = supporting

Scene 1: three tiles, different totals. Scene 2: counters 37/67 types, 53/67 priorities. Scene 3: tiles merge into one SINGLE SOURCE OF TRUTH tile. Hold.

## Frame 9 — Stakeholders

- scene: Two columns: INTERNAL (6 roles) and EXTERNAL (6 parties) plus a note that customers are served, not stakeholders
- duration: 17.941s
- transition_in: push-slide LEFT
- status: animated
- voiceover: "Who is involved? Inside Southwest: the COO, network control, dispatch, crew scheduling, maintenance, and station operations. Outside: the FAA, the airport, the weather service, customs, hotels, and other airlines. Customers are who we serve, not stakeholders."
- src: compositions/frames/09-stakeholders.html
- type: feature_showcase
- persuasion: Chunking / categorization
- beat: clarity
- blueprint: grid-card-assemble
- focal: two-column role cards
- roles: cards = foreground; note pill = supporting

Scene 1: INTERNAL header, role chips cascade as named. Scene 2: EXTERNAL header, chips cascade. Scene 3: customers note pill. Hold.

## Frame 10 — Extreme cases

- scene: A31 airborne: fuel ring 55 min; closest airport vs network-best airport; then MCI offline 36h and routes re-link around it
- duration: 22.379s
- transition_in: crossfade
- status: animated
- voiceover: "Extreme cases test everything. Flight A thirty one is airborne with one fifty eight passengers and fifty five minutes of fuel. Divert to the closest airport, or the one that best protects the network? Decide before the fuel runs out. And if the airport stays down thirty six hours, we must run the airline around Kansas City."
- src: compositions/frames/10-extreme.html
- type: feature_showcase
- persuasion: Worked example (A31)
- beat: tension
- blueprint: compose
- focal: fuel clock + two diversion options
- roles: A31 card + fuel ring = foreground; two option cards and network map = supporting

Scene 1: A31 card with 158 pax / 42 connecting / 3 wheelchair, fuel ring 55 min. Scene 2: two options CLOSEST vs BEST FOR NETWORK. Scene 3: ring drains, DECIDE BEFORE deadline. Scene 4: MCI node goes dark, routes re-link around it. Hold.

## Frame 11 — What success looks like

- scene: Five success checks: Safety 0 violations, Care 100%, Tomorrow ready, Cost lower, One message
- duration: 16.192s
- transition_in: push-slide LEFT
- status: animated
- voiceover: "Success looks like this. Zero safety or legality violations. Every child and wheelchair passenger cared for. Tomorrow's first wave ready, with planes and legal crews in place. Lower cost, and one clear message to everyone."
- src: compositions/frames/11-success.html
- type: benefit_highlight
- persuasion: Checklist
- beat: confidence
- blueprint: grid-card-assemble
- focal: checklist
- roles: check rows = foreground; target values = supporting

Scene 1: SAFETY row checks. Scene 2: CARE row. Scene 3: TOMORROW row. Scene 4: COST and ONE MESSAGE rows. Hold.

## Frame 12 — The agentic system, part one

- scene: Orchestrator hub with 6 agents; three decision-rights lanes: AI executes / AI recommends / Human decides
- duration: 21.717s
- transition_in: blur-crossfade
- status: animated
- voiceover: "So here is the first part of our agentic system. Weather, aircraft, crew, passenger, hotel, and communication agents, all coordinated by one orchestrator. AI executes only low risk, reversible actions. It recommends the rest. Humans stay accountable for safety, flight release, and diversions."
- src: compositions/frames/12-agents.html
- type: feature_showcase
- persuasion: Architecture reveal + decision rights
- beat: vision
- blueprint: constellation-hub
- focal: orchestrator hub with agents
- roles: hub = foreground; three lanes = supporting

Scene 1: orchestrator hub. Scene 2: six agent nodes spring around it as named. Scene 3: hub moves up, three lanes appear: EXECUTES, RECOMMENDS, HUMAN DECIDES, filled with examples. Hold.

## Frame 13 — Close

- scene: Three stacked lines: DATA FIRST, PEOPLE FIRST, KEEP OPTIONS OPEN; closing rings
- duration: 6.464s
- transition_in: crossfade
- status: animated
- voiceover: "Start with the data. Protect people first. Keep options open, because every hour removes one."
- src: compositions/frames/13-close.html
- type: cta
- persuasion: Memorable triplet
- beat: resolve
- blueprint: titlecard-reveal
- focal: the three lines
- roles: lines = foreground; closing rings = background

Scene 1: line 1. Scene 2: line 2. Scene 3: line 3 plus an hourglass tick. Final settle (final frame may fade).
