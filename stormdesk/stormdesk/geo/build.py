"""Build the compact airport geometry the 3D map uses, from sourced open data.

    python -m stormdesk.geo.build [--airports PATH_TO_OURAIRPORTS_airports.csv]

Inputs
- data/geo/raw/mci_osm.json: OpenStreetMap features around MCI (Overpass API, `aeroway=*` ways and gate nodes),
  © OpenStreetMap contributors, ODbL 1.0. Re-download with `--download`.
- OurAirports airports.csv (public domain), only needed to refresh data/geo/airports.json.

Output: data/geo/mci.json (runways, taxiways, aprons, terminal, jet bridges, gates) and data/geo/airports.json.
"""

from __future__ import annotations

import argparse
import csv
import json
import urllib.parse
import urllib.request

from stormdesk import config

GEO = config.REPO_ROOT / "data" / "geo"
RAW = GEO / "raw" / "mci_osm.json"
OVERPASS = "https://overpass-api.de/api/interpreter"
QUERY = ('[out:json][timeout:90];(way["aeroway"](39.270,-94.760,39.330,-94.680);'
         'node["aeroway"="gate"](39.270,-94.760,39.330,-94.680););out geom tags;')
ATTRIBUTION = {"osm": "Airport geometry © OpenStreetMap contributors (ODbL 1.0), via Overpass API",
               "ourairports": "Airport coordinates: OurAirports (public domain)"}


def download() -> None:
    body = urllib.parse.urlencode({"data": QUERY}).encode()
    req = urllib.request.Request(OVERPASS, data=body, headers={"User-Agent": "stormdesk-class-project/0.1"})
    RAW.parent.mkdir(parents=True, exist_ok=True)
    RAW.write_bytes(urllib.request.urlopen(req, timeout=150).read())


def _path(el) -> list[list[float]]:
    return [[round(p["lon"], 6), round(p["lat"], 6)] for p in el.get("geometry", [])]


def build_airport() -> dict:
    raw = json.loads(RAW.read_text(encoding="utf-8"))
    out = {"runways": [], "taxiways": [], "aprons": [], "terminal": [], "jet_bridges": [], "gates": [],
           "osm_timestamp": raw.get("osm3s", {}).get("timestamp_osm_base"), "attribution": ATTRIBUTION["osm"]}
    for el in raw["elements"]:
        t = el.get("tags", {})
        kind = t.get("aeroway")
        if el["type"] == "node" and kind == "gate":
            out["gates"].append({"ref": t.get("ref", ""), "lon": round(el["lon"], 6), "lat": round(el["lat"], 6)})
        elif kind == "runway":
            out["runways"].append({"ref": t.get("ref", ""), "width_m": float(t.get("width", 45)),
                                   "length_m": float(t.get("length", 0) or 0), "path": _path(el)})
        elif kind == "taxiway":
            out["taxiways"].append({"ref": t.get("ref", ""), "path": _path(el)})
        elif kind == "apron":
            out["aprons"].append({"name": t.get("name", "Passenger apron"), "polygon": _path(el)})
        elif kind == "terminal":
            out["terminal"].append({"name": t.get("name", "Terminal"), "polygon": _path(el)})
        elif kind == "jet_bridge":
            out["jet_bridges"].append({"path": _path(el)})
    out["gates"].sort(key=lambda g: (g["ref"][0], int("".join(c for c in g["ref"] if c.isdigit()) or 0)))
    return out


def build_airports(csv_path: str, codes: set[str]) -> dict:
    rows = {}
    with open(csv_path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["iata_code"] in codes and r["type"] in ("large_airport", "medium_airport"):
                rows[r["iata_code"]] = {"name": r["name"], "lat": round(float(r["latitude_deg"]), 4),
                                        "lon": round(float(r["longitude_deg"]), 4)}
    return {"airports": rows, "attribution": ATTRIBUTION["ourairports"]}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--download", action="store_true", help="refresh the raw OSM file from Overpass")
    ap.add_argument("--airports", help="path to OurAirports airports.csv to refresh airports.json")
    a = ap.parse_args()
    if a.download:
        download()
    airport = build_airport()
    (GEO / "mci.json").write_text(json.dumps(airport, separators=(",", ":")), encoding="utf-8")
    print(f"mci.json: {len(airport['gates'])} gates, {len(airport['runways'])} runways, {len(airport['taxiways'])} taxiways, "
          f"{len(airport['aprons'])} aprons")
    if a.airports:
        codes = {"MCI", "OMA", "DSM", "ICT", "TUL"} | set(config.PACK.stations)
        import sqlite3
        with sqlite3.connect(config.DB_PATH) as c:
            codes |= {r[0] for r in c.execute("select distinct dest from flights")}
        res = build_airports(a.airports, codes)
        (GEO / "airports.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
        print(f"airports.json: {len(res['airports'])} airports; missing: {sorted(codes - set(res['airports']))}")


if __name__ == "__main__":
    main()
