#!/usr/bin/env python3
"""The export refuses numbers that do not fit and drops removed sites. Run: python scripts/test-export.py"""
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("export", Path(__file__).with_name("export-gold-index.py"))
export = importlib.util.module_from_spec(spec)
spec.loader.exec_module(export)


def index():
    return {"counts": {"assignments": 2, "records_left_out": 1, "register_licences": 3, "sites": 3, "tx_sites": 2, "rx_sites": 1},
            "assignments": {"id": [1, 2]}, "sites": {"id": [1, 1, 2], "dir": [0, 1, 0], "lat": [7, 8, 9]}}


PLANS, FULL = {"bands": [1]}, {t: 3 for t in export.TABLES}
assert export.audit(index(), PLANS, FULL, 3) == []
assert export.audit(index(), PLANS, FULL, 4), "a missing spectrum record"
assert export.audit(index(), PLANS, {**FULL, "licence": 4}, 3), "a missing licence"
assert export.audit(index(), PLANS, {**FULL, "emission": 0}, 3), "an empty table"
assert export.audit(index(), {"bands": []}, FULL, 3), "no channel plans"
kept = export.without_sites(index(), {1})
assert kept["sites"] == {"id": [2], "dir": [0], "lat": [9]}
assert (kept["counts"]["sites"], kept["counts"]["tx_sites"], kept["counts"]["rx_sites"]) == (1, 1, 0)
assert kept["counts"]["licences_without_site"] == 1
print("ok")
