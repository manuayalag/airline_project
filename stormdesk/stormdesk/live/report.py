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


if __name__ == "__main__":
    main()
