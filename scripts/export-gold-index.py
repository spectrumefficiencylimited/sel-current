#!/usr/bin/env python3
"""Export the analyser's data, once a day: SEFF's published band plan index and PIB 23 channel plans, as files.

The analyser (analyser.html, built by scripts/build-analyser.sh) is SEFF's own band plan analyser. It holds every
assignment in the browser, so it needs the rows: SEFF's backend already serves them publicly, built from the gold layer's
published snapshot, and this copies that answer from the backend on this Mac.

Before anything is written, the numbers are audited against gold's Spectrum Efficiency current (`sel_current`), which is
built separately from RSM's licence detail. If they do not fit, nothing is written and the site keeps yesterday's data.

    ./scripts/export-gold-index.py
    ./scripts/export-gold-index.py --api http://127.0.0.1:8000 --gold ~/seff-data/data/gold-live.duckdb --out silver
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import duckdb

API = "http://127.0.0.1:8000"
# The published snapshot, not gold.duckdb: the pipeline writes that one, also at 05:00.
GOLD = Path.home() / "seff-data" / "data" / "gold-live.duckdb"
APP_DB = Path.home() / "seff-backend" / "spectrum.db"

# Spectrum Efficiency current: the fourteen gold tables that hold the register as it stands.
TABLES = [
    "licence", "clientname", "licencetype", "licenceconditions", "associatedlicences", "managementright", "location",
    "spectrum", "emission", "transmitconfiguration", "receiveconfiguration", "radiationpattern", "emissionlimit",
    "geographicreference",
]


def removed_licences(app_db: Path) -> set[int]:
    """Licences whose location someone asked SEFF to remove. If the list cannot be read there is no export: publishing
    without it could put a removed home back on the map."""
    db = sqlite3.connect(f"file:{app_db}?mode=ro", uri=True)
    try:
        return {int(v) for v, in db.execute("SELECT value FROM post_removals WHERE kind = 'location'")}
    finally:
        db.close()


def without_sites(index: dict, removed: set[int]) -> dict:
    """The index with no site of a removed licence, and its site counts to match."""
    sites = index["sites"]
    keep = [i for i, lid in enumerate(sites["id"]) if lid not in removed]
    index["sites"] = {name: [column[i] for i in keep] for name, column in sites.items()}
    sited = set(index["sites"]["id"])
    index["counts"].update(sites=len(keep), tx_sites=index["sites"]["dir"].count(0),
                           rx_sites=index["sites"]["dir"].count(1),
                           licences_without_site=len(set(index["assignments"]["id"]) - sited))
    return index


def audit(index: dict, plans: dict, coverage: dict[str, int], spectrum_records: int) -> list[str]:
    """Every reason not to publish; none when the numbers fit."""
    counts = index["counts"]
    faults = [f"sel_current.{table} is empty" for table, rows in coverage.items() if not rows]
    placed = counts["assignments"] + counts["records_left_out"]
    if placed != spectrum_records:
        faults.append(f"assignments {placed} against {spectrum_records} spectrum records in gold")
    if counts["register_licences"] != coverage["licence"]:
        faults.append(f"licences {counts['register_licences']} against {coverage['licence']} in gold")
    if len(index["assignments"]["id"]) != counts["assignments"] or not index["sites"]["id"]:
        faults.append("the index does not hold the rows it counts")
    if not plans.get("bands"):
        faults.append("no PIB 23 channel plans")
    return faults


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--api", default=API)
    ap.add_argument("--gold", type=Path, default=GOLD)
    ap.add_argument("--app-db", type=Path, default=APP_DB, help="where location removal requests are recorded")
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parent.parent / "silver")
    args = ap.parse_args()

    def fetch(name: str) -> dict:
        request = urllib.request.Request(f"{args.api}/api/public/band-plan/{name}", headers={"Accept-Encoding": "gzip"})
        with urllib.request.urlopen(request, timeout=60) as answer:
            body = answer.read()
        if body[:2] == b"\x1f\x8b":
            import gzip
            body = gzip.decompress(body)
        return json.loads(body)

    removed = removed_licences(args.app_db)
    index, plans = fetch("index"), fetch("channel-plans")
    conn = duckdb.connect(str(args.gold), read_only=True)
    try:
        coverage = {t: conn.execute(f"SELECT COUNT(*) FROM sel_current.{t}").fetchone()[0] for t in TABLES}
        spectrum_records = conn.execute("SELECT COUNT(DISTINCT spectrumid) FROM sel_current.spectrum").fetchone()[0]
    except duckdb.Error as exc:
        sys.exit(f"gold does not hold Spectrum Efficiency current; nothing written:\n  {exc}")
    finally:
        conn.close()
    faults = audit(index, plans, coverage, spectrum_records)
    if faults:
        sys.exit("the numbers do not fit: " + "; ".join(faults) + "; nothing written")
    index = without_sites(index, removed)
    index["source"] = "Spectrum Efficiency current, from RSM's Register of Radio Frequencies"

    meta = {"generatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "dataDate": index["data_date"],
            "source": index["source"], "tableCoverage": coverage, "counts": index["counts"]}
    args.out.mkdir(parents=True, exist_ok=True)
    for name, payload in (("band-plan-index.json", index), ("channel-plans.json", plans),
                          ("sel-current-meta.json", meta)):
        path = args.out / name
        path.write_text(json.dumps(payload, separators=(",", ":")))
        print(f"{path}  {path.stat().st_size / 1e6:.2f} MB")
    print("counts: " + ", ".join(f"{k} {v:,}" for k, v in index["counts"].items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
