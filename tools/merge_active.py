# -*- coding: utf-8 -*-
"""Dopisuje pole `active` (true = piłkarz wciąż gra) do graczy w players.json.
Wejście: JSON {"Nazwa": {"active": bool, "lastClub":..., "lastYears":...}, ...}
(status ustala się wg reguły z kroku 6 PROCEDURY-AKTUALIZACJI, na bazie artykułów Wikipedii).
Dodaje active tylko gdy True (emeryci bez pola - render traktuje brak jako nieaktywny).
Uzycie: python tools/merge_active.py public/data/players.json active.json [--dry-run]
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_json, norm, save_json  # noqa: E402


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Aktualizuje pole active w players.json.")
    ap.add_argument("players_path", help="Sciezka do players.json")
    ap.add_argument("active_path", help="Sciezka do active.json")
    ap.add_argument("--dry-run", action="store_true", help="Tylko podglad bez zapisu")
    args = ap.parse_args()

    data = load_json(args.players_path)
    act = load_json(args.active_path)
    by_norm = {norm(p["name"]): p for p in data["players"]}
    active_list, unknown = [], []
    for name, v in act.items():
        p = by_norm.get(norm(name))
        if not p:
            unknown.append(name)
            continue
        if v.get("active") is None:
            unknown.append(name + " (brak danych: " + str(v.get("lastYears")) + ")")
            continue
        if v.get("active"):
            p["active"] = True
            active_list.append(p["name"] + " [" + str(v.get("lastClub")) + " " + str(v.get("lastYears")) + "]")
        else:
            p.pop("active", None)  # emeryt - usun ewentualne stare
    print("AKTYWNI (%d):" % len(active_list))
    for a in sorted(active_list):
        print("  +", a)
    if unknown:
        print("BEZ DANYCH / nierozpoznani:")
        for u in unknown:
            print("  ?", u)
    if args.dry_run:
        print("(--dry-run: bez zapisu)")
        return
    save_json(args.players_path, data, indent=1)
    print("Zapisano", args.players_path)


if __name__ == "__main__":
    main()
