# What to say tomorrow: Part 1 of the Agentic AI Operations System
*Southwest @ MCI severe-weather case · ~3 minutes spoken · English to say, Spanish underneath so you understand every line*

---

## 1. Opening (15 sec)

**Say:**
"Our first step was research, not design. Before building agents, we studied the problem: what we need to know, who is involved, how big the problem is, and what success means. Here is what we found."

*Español: Nuestro primer paso fue investigar, no diseñar. Antes de crear agentes, estudiamos el problema: qué necesitamos saber, quién participa, qué tan grande es y qué significa tener éxito.*

---

## 2. The core finding (20 sec)

**Say:**
"The COO said it best: this is not a weather problem, it is an airline system problem. Every decision (cancel, hold, divert, reposition) solves one constraint and creates another somewhere else. And time is the hidden variable: every hour we wait removes options."

*Español: No es un problema de clima, es un problema de sistema. Cada decisión resuelve una restricción y crea otra. Y cada hora que esperamos elimina opciones.*

---

## 3. What we found (the six findings, ~90 sec)

**1. Variables.** "We grouped them into 12 domains: weather, FAA, airport, aircraft, crew, reserves, passengers, later-flight capacity, hotels and transport, network, cost, and communications. The ones that change by the minute are the ones an agent must monitor: lightning distance, FAA status, duty hours remaining, hotel rooms, and open seats."
*Variables: 12 dominios. Las que cambian cada minuto son las que un agente debe vigilar.*

**2. Stakeholders.** "Internal: the COO, network control, dispatch, crew scheduling, maintenance, station operations, and communications. External: the FAA, the airport, the weather service, customs, hotels, and other airlines. Customers are the people we serve, not stakeholders. The key point: Southwest controls almost none of the external ones, so the airport can close the ramp for lightning even when our crews are legal and passengers are boarded."
*Partes interesadas: internas y externas. El cliente es a quien servimos, no un stakeholder. Southwest casi no controla a los externos.*

**3. Scope.** "We scoped it to Southwest flights touching MCI and their downstream rotations, from 16 hours before the storm to the recovery. The decisions in scope are hold, delay, cancel, divert, consolidate, and reposition. Out of scope: FAA decisions and airport infrastructure. We respond to them."
*Alcance: vuelos de Southwest que tocan MCI y sus rotaciones; decisiones de retener, demorar, cancelar, desviar, consolidar y reposicionar. Fuera de alcance: decisiones de la FAA y del aeropuerto.*

**4. What the data shows.** "9,017 passengers, 2,206 connecting, 69 unaccompanied minors, 291 wheelchair requests. Then the walls: 207 hotel rooms available against 1,335 needed, a shortfall of 1,128. 7,096 passengers have no seat on a later flight. 13 crews are high legality risk. 12 aircraft are near maintenance deadlines. And all 12 reserve crews are sitting at MCI, the station that is about to close."
*Los datos: pasajeros, conexiones, menores, sillas de ruedas. Y las "paredes": hoteles (faltan 1,128), 7,096 sin asiento, 13 tripulaciones en riesgo, 12 aviones con mantenimiento crítico, reservas atrapadas en MCI.*

**5. Extreme cases.** "We tested the design against hard cases. Flight A31 is airborne with 158 passengers and 55 minutes of fuel: divert to the closest airport, or to the one that best protects the network? Others: a 36-hour closure where we run the airline around Kansas City, hotels sold out, unaccompanied minors overnight, hail damage, and crews timing out."
*Casos extremos: el vuelo A31 (¿desviar al más cercano o al mejor para la red?), cierre de 36 horas, hoteles agotados, menores solos, granizo, tripulaciones sin horas.*

**6. Success.** "Zero safety or legality violations. Every minor and wheelchair passenger cared for. Tomorrow's first wave ready with aircraft and legal crews in place. Lower cost than a reactive response. One clear message to everyone."
*Éxito: cero violaciones, cuidado de menores y pasajeros con silla de ruedas, mañana listo, menor costo, un solo mensaje.*

---

## 4. A warning about the data (20 sec)

**Say:**
"One finding changes our design. The files disagree. 37 of 67 aircraft types don't match between the schedule and the dataset, 53 priorities differ, and there are three different passenger totals. So the first component of our system is not an agent, it is a data layer that reconciles everything into one source of truth."

*Español: Los archivos se contradicen (37 tipos de avión, 53 prioridades, tres totales de pasajeros). Por eso el primer componente no es un agente sino una capa de datos que crea una única fuente de verdad.*

---

## 5. What this means for the agentic system (45 sec)

**Say:**
"So for Part 1 of the system, we propose three things.
First, a reconciled data layer.
Second, an orchestrator coordinating six agents: weather and ATC, aircraft, crew, passengers, hotels and ground transport, and communications.
Third, clear decision rights. AI executes only low-risk, reversible actions, like alerts, hotel holds, and rebooking onto open seats. AI recommends, and humans approve, for cancellations, crew moves, and diversion options. Humans stay accountable for safety, flight release, and the final diversion decision."

*Español: Para la Parte 1 proponemos: (1) capa de datos reconciliada, (2) un orquestador con seis agentes, (3) derechos de decisión claros: la IA ejecuta solo acciones de bajo riesgo y reversibles; recomienda lo demás; los humanos son responsables de seguridad, liberación de vuelos y desvíos.*

---

## 6. Closing (10 sec)

**Say:**
"Start with the data, protect people first, and keep options open, because every hour removes one. Our next step is to design each agent in detail and test it on this scenario."

*Español: Empezar por los datos, proteger primero a las personas, mantener opciones abiertas. Próximo paso: diseñar cada agente en detalle y probarlo con este escenario.*

---

## Be careful about these (so you don't get caught)

- **The user of the system is the COO and the operations team, not the airport.** The airport is an external stakeholder we depend on. If asked "does the system help the airport?", answer: it helps Southwest coordinate with the airport, and could share information with it, but the airport's own decisions stay with the airport.
- **The numbers come from a classroom simulation.** The data is synthetic, not real Southwest data. Say so once if asked.
- **Say "about" for the slide numbers.** The slides say about 7,400 or 8,215 passengers while the dataset says 9,017. That inconsistency is itself a finding, so use it as proof of the data problem rather than hiding it.
- **Don't claim the AI releases flights.** Legally the dispatcher and captain share that responsibility.
- **Vendors:** don't cite specific software products as fact unless you verify them first. Safe to say: existing tools solve pieces (crew, aircraft, passengers) and crew recovery is the hardest; the gap is orchestration across them.

## Questions you may get (short answers)

| Question | Answer |
|---|---|
| Why not just cancel everything early? | Cancelling strands aircraft and crews downstream and creates refund costs; we recommend selective, round-trip cancellations of low-priority flights to strong stations, and keep decisions reversible while uncertainty is high. |
| What can AI safely do alone? | Monitoring, alerts, reconciliation, drafting messages, hotel holds within budget, and rebooking onto already-open seats. Anything with safety, legal, or major cost consequences needs a human. |
| What went wrong at Southwest in 2022? | About 16,700 cancellations; crew-scheduling software was overwhelmed and recovery became manual; the DOT fined $140M. Lesson: our system must scale under load and have a manual fallback. |
| How do you know the AI is right? | Every recommendation explains why, lists consequences, shows when the option expires, and is logged for audit; we measure how often humans accept or override. |
| What is still missing? | The inbound arrival schedule, crew pairings, tomorrow's schedule, and cost figures. We would ask for them or state assumptions. |
