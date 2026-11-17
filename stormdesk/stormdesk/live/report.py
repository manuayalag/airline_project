"""Coverage report for the live recording (phase F1 exit check).

    python -m stormdesk.live.report

How many snapshots, how many aircraft per snapshot, whether any aircraft was ever seen on the ground at MCI, the
arrivals and departures counted, and the success rate and latency of every feed.
"""

from __future__ import annotations

from stormdesk.live import store


def main() -> None:
    with store.connect() as c:
        first, last, snaps = c.execute("select min(t), max(t), count(distinct t) from aircraft").fetchone()
        if not snaps:
            print("No recording yet. Run: python -m stormdesk.live.poller")
            return
        per = c.execute("select avg(n), max(n) from (select t, count(*) n from aircraft group by t)").fetchone()
        ground = c.execute("select count(distinct hex) from aircraft where phase='on_ground'").fetchone()[0]
        ground_snaps = c.execute("select count(distinct t) from aircraft where phase='on_ground'").fetchone()[0]
        print(f"Recording {first} -> {last}: {snaps} snapshots, {per[0]:.1f} aircraft on average (max {per[1]}) within 30 NM")
        print(f"Seen on the ground at MCI: {ground} aircraft, in {ground_snaps} of {snaps} snapshots "
              f"({ground_snaps / snaps:.0%}). If this stays near 0, surface coverage at MCI is missing.")
        print("Movements counted from ADS-B:")
        for r in c.execute("select kind, coalesce(carrier, 'General aviation / unknown') carrier, count(*) n from movements "
                           "group by kind, carrier order by n desc limit 12"):
            print(f"  {r['kind']:9} {r['carrier']:28} {r['n']}")
        print("Feeds:")
        for r in c.execute("select source, count(*) polls, sum(ok) ok, cast(avg(latency_ms) as int) ms from polls group by source"):
            print(f"  {r['source']:28} {r['ok']}/{r['polls']} ok, {r['ms']} ms average")
        notes = c.execute("select kind, model, count(*) n, round(sum(cost_usd), 4) usd from notes group by kind, model").fetchall()
        for r in notes:
            print(f"Notes: {r['kind']} by {r['model']}: {r['n']}, {r['usd']} USD")
        validate(c, first, last)


def validate(c, first: str, last: str) -> None:
    """Compare our airline movements with OpenSky's arrival/departure lists for the same window (needs the free
    account; OpenSky publishes these lists after the day is processed, so run it the next day)."""
    import json
    from datetime import datetime

    from stormdesk.live import feeds
    tok = feeds.OpenSkyToken()
    if not tok.configured:
        print("Validation: needs OPENSKY_CLIENT_ID / OPENSKY_CLIENT_SECRET in stormdesk/.env")
        return
    b, e = int(datetime.fromisoformat(first).timestamp()), int(datetime.fromisoformat(last).timestamp())
    print("Validation against OpenSky (same window):")
    for kind, ours_kind in (("arrival", "arrival"), ("departure", "departure")):
        status, text = feeds._get(f"https://opensky-network.org/api/flights/{kind}?airport=KMCI&begin={b}&end={e}", tok.header(), 60)
        if status != 200:
            print(f"  {kind}: OpenSky has no list for this window yet (HTTP {status}); try again tomorrow")
            continue
        theirs = {(f.get("callsign") or "").strip() for f in json.loads(text) if (f.get("callsign") or "").strip()}
        ours = {r["callsign"] for r in c.execute("select callsign from movements where kind=? and t>=? and t<=? and carrier is not null",
                                                   (ours_kind, first, last)) if r["callsign"]}
        theirs_airline = {x for x in theirs if x[:3].isalpha() and x[3:4].isdigit()}
        both = ours & theirs_airline
        recall = len(both) / len(theirs_airline) if theirs_airline else float("nan")
        print(f"  {kind}s: OpenSky {len(theirs_airline)} airline flights, ours {len(ours)}, matched {len(both)} "
              f"(we caught {recall:.0%} of OpenSky's list)")


if __name__ == "__main__":
    main()
