"""Data adapters. Agents never know which adapter is active; they only see tools and state.

Now:   ClassFilesAdapter (SQLite built from the class files) + ScenarioTimelineAdapter (keynote replay)
Later: NASStatusAdapter, NWSAlertsAdapter, AviationWeatherAdapter (free, no key) and FlightAware (paid)
"""
