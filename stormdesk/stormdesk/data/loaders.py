"""Load the class files exactly as given (no corrections). Reconciliation happens in reconcile.py."""

from __future__ import annotations

import re
from pathlib import Path

import docx
import openpyxl
import pandas as pd

from stormdesk import config


def _path(key: str) -> Path:
    return config.RAW_DIR / config.RAW_FILES[key]


def _iata(text: str) -> str:
    """'Orlando MCO' -> 'MCO'; 'MCI' -> 'MCI'."""
    m = re.findall(r"\b([A-Z]{3})\b", text or "")
    return m[-1] if m else ""


def _parse_docx_times(raw_times: list[str]) -> list[str]:
    """Docx times omit AM/PM after the first one of each half-day ('5:45 AM', '6:05', ... '12:05 PM', '1:05').

    The meridiem carries forward until the next explicit marker. Returns 'HH:MM' 24-hour strings.
    """
    out, meridiem = [], "AM"
    for raw in raw_times:
        t = raw.strip().upper()
        m = re.match(r"(\d{1,2}):(\d{2})\s*(AM|PM)?", t)
        if not m:
            raise ValueError(f"Unparseable time: {raw!r}")
        h, mi, mer = int(m.group(1)), int(m.group(2)), m.group(3)
        if mer:
            meridiem = mer
        if meridiem == "PM" and h != 12:
            h += 12
        if meridiem == "AM" and h == 12:
            h = 0
        out.append(f"{h:02d}:{mi:02d}")
    return out


def load_schedule_docx() -> pd.DataFrame:
    """The daily operating schedule table (67 departures) from the Word document."""
    d = docx.Document(str(_path("schedule_docx")))
    table = d.tables[0]
    rows = [[c.text.strip() for c in r.cells] for r in table.rows]
    header, body = rows[0], rows[1:]
    times = _parse_docx_times([r[1] for r in body])
    recs = []
    for r, t in zip(body, times):
        ac = r[3].split()
        recs.append({
            "seq": int(r[0]),
            "dep_time": t,
            "dest": _iata(r[2]),
            "dest_name": r[2],
            "aircraft_type": " ".join(ac[:-1]).replace("MAX 8", "737 MAX 8") if ac[0] == "MAX" else " ".join(ac[:-1]),
            "aircraft_id": ac[-1],
            "booked": int(r[4]),
            "crew_id": r[5],
            "next_dest": _iata(r[6]),
            "priority": r[7] or None,
        })
    df = pd.DataFrame(recs)
    df.attrs["header"] = header
    df.attrs["doc_date_text"] = next((p.text for p in d.paragraphs if p.text.startswith("Date:")), "")
    return df


def _sheet(wb, name: str) -> pd.DataFrame:
    ws = wb[name]
    it = ws.iter_rows(values_only=True)
    header = [str(h).strip() for h in next(it)]
    data = [r for r in it if r and r[0] is not None]
    return pd.DataFrame(data, columns=header)


def load_dataset_xlsx() -> dict[str, pd.DataFrame]:
    """All tabs of the recovery dataset workbook, with original column names."""
    wb = openpyxl.load_workbook(_path("dataset_xlsx"), data_only=True)
    sheets = {
        "aircraft": _sheet(wb, "Aircraft"),
        "crew": _sheet(wb, "Crew"),
        "passengers": _sheet(wb, "Passenger Recovery"),
        "later_capacity": _sheet(wb, "Later Flight Capacity"),
        "reserves": _sheet(wb, "Reserve Crews"),
        "hotels": _sheet(wb, "Hotel Inventory"),
    }
    readme = [r for r in wb["READ ME"].iter_rows(values_only=True) if r and r[0]]
    sheets["readme"] = pd.DataFrame([(r[0], r[1]) for r in readme], columns=["key", "value"])
    return sheets


def load_tiers_xlsx() -> pd.DataFrame:
    """Network regions and frequency tiers. Returns (airport, region, tier)."""
    wb = openpyxl.load_workbook(_path("tiers_xlsx"), data_only=True)
    ws = wb.active
    rows = [[c for c in r if c is not None] for r in ws.iter_rows(values_only=True)]
    regions, tiers, current_tier = [], {}, None
    region_names = {"Central / Midwest", "Texas/Sout Central", "Mountain / Southwest", "West Coast",
                    "East/Northeast", "Southeast", "Mexico / Caribbean"}
    for r in rows:
        if not r:
            continue
        head = str(r[0]).strip()
        if head in region_names:
            for code in r[1:]:
                regions.append((str(code).strip().upper(), head))
        elif head.startswith("Tier"):
            current_tier = head.split()[0] + " " + head.split()[1]
        elif current_tier and len(r) > 1:
            for code in r[1:]:
                tiers[str(code).strip().upper()] = current_tier
    df = pd.DataFrame(regions, columns=["airport", "region"])
    df["tier_raw"] = df["airport"].map(tiers)
    df.attrs["tier_codes_raw"] = tiers
    return df


def load_transport_xlsx() -> dict[str, pd.DataFrame]:
    """Transportation options and hotel contracted rates by tier (parsed from the free-form sheet)."""
    wb = openpyxl.load_workbook(_path("transport_xlsx"), data_only=True)
    ws = wb["Sheet1"]
    cells = {c.coordinate: c.value for r in ws.iter_rows() for c in r if c.value is not None}
    transport = pd.DataFrame([
        {"option": "16-passenger van (fleet)", "units": cells.get("B3"), "capacity": 16, "rate_per_h_usd": None, "rate_per_trip_usd": None},
        {"option": "8-passenger van (fleet)", "units": cells.get("B4"), "capacity": 8, "rate_per_h_usd": None, "rate_per_trip_usd": None},
        {"option": "16-passenger van rental with driver", "units": None, "capacity": 16, "rate_per_h_usd": cells.get("C7"), "rate_per_trip_usd": None},
        {"option": "8-passenger van rental with driver", "units": None, "capacity": 8, "rate_per_h_usd": cells.get("C8"), "rate_per_trip_usd": None},
        {"option": "Uber XL (contracted, up to 10 miles)", "units": None, "capacity": 6, "rate_per_h_usd": None, "rate_per_trip_usd": cells.get("D9")},
    ])
    tiers = []
    for row, radius in ((15, 10), (16, 10), (17, 10), (21, 15), (22, 15), (23, 15)):
        label = cells[f"A{row}"]
        letters = re.findall(r"\b([A-Z])\b", label.split("-")[0].replace("Hotels", "").upper())
        tier = "Luxury" if "Luxury" in label else "Moderate" if "Moderate" in label else "Economy"
        for letter in letters:
            tiers.append({"hotel_letter": letter, "radius_mi": radius, "tier": tier, "contracted_rate_usd": cells[f"E{row}"]})
    return {"transport": transport, "hotel_tiers": pd.DataFrame(tiers)}


def load_all() -> dict[str, object]:
    return {
        "schedule": load_schedule_docx(),
        "dataset": load_dataset_xlsx(),
        "tiers": load_tiers_xlsx(),
        "transport": load_transport_xlsx(),
    }
