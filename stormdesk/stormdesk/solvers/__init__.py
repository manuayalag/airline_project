"""Optimization solvers (OR-Tools). Each returns a plain dict so agents, the gate and the UI can read it.

- aircraft.plan_operations: which flights to operate or cancel AND which reserve covers each crew gap, in one model
  (integrated aircraft and crew recovery).
- passengers.reaccommodate: who goes on which flight, vulnerable passengers first (transportation LP).
- hotels.allocate: rooms by hotel, crew first, then vulnerable passengers, closest hotels first.
- first_wave.position: which aircraft cover tomorrow's first wave, positioning the closest ones.
"""
