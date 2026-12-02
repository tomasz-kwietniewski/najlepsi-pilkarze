# -*- coding: utf-8 -*-
"""
merge_detail.py - dopisuje pole `detail` (trofea i lata) do graczy w players.json,
WALIDUJE spojnosc z `counts` (w obie strony, dla wszystkich 14 kategorii) i od razu
przelicza `byLeague` (mnoznik sily ligi).

Format detail wg kategorii:
  - klubowe plaskie (league, natCup, leagueCup, natSupercup, euroSupercup, intercontinental):
      ["Klub: 1999, 2005, 2006", "Paris Saint-Germain: 2022, 2023"]  -> liczba LAT == counts[key]
  - klubowe z miejscami (ucl, uefa, conference):
      same wygrane: ["Barcelona: 2006, 2009"]; przegrany final z tagiem: ["... (finał)"]
      -> #lat-bez-tagu == win, #lat-z-tagiem "(finał)" == final
  - reprezentacyjne (wc, euro, copa): ["2022 (mistrz)", "2014 (finał)", "2019 (półfinał)"]
      -> mistrz==win, finał==final, półfinał==semi
  - nagrody (ballon, fifa): ["2009 (1.)", "2021 (2.)", "2018 (3.)"]
      -> "1."==first, "2."==second, "3."==third

Format wejscia (dwa warianty per gracz):
  A) tylko detail:  {"Nazwa": {"<categoryKey>": [...], ...}}
  B) audyt+detail:  {"Nazwa": {"counts": {...pelne counts wg Wikipedii...}, "detail": {...}}}
     -> nadpisuje counts, raportuje ROZNICE vs stare + wplyw na punkty, waliduje detail vs NOWE counts.

Uzycie:  python tools/merge_detail.py public/data/players.json path/to/detail.json [--dry-run]
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_league_split import compute_by_league  # noqa: E402
from common import load_json, norm, save_json  # noqa: E402
from scoring_weights import TROPHY_KEYS, cat_points  # noqa: E402


def counts_diff(old, new):
    """Lista (key, old, new, delta_pkt) dla zmienionych kategorii."""
    out = []
    for key in TROPHY_KEYS:
        o, n = old.get(key), new.get(key)
        if o != n:
            dp = cat_points(key, n) - cat_points(key, o)
            if dp == 0 and cat_points(key, o) == 0 and cat_points(key, n) == 0:
                continue  # pomin strukturalne zera (np. dodanie pustego copa/conference)
            out.append((key, o, n, dp))
    return out


FLAT = {"league", "natCup", "leagueCup", "natSupercup", "euroSupercup", "intercontinental"}
PLACED_CLUB = {"ucl": ["win", "final"], "uefa": ["win", "final"], "conference": ["win", "final"]}
REP = {"wc": ["win", "final", "semi"], "euro": ["win", "final", "semi"], "copa": ["win", "final", "semi"]}
AWARD = {"ballon": ["first", "second", "third"], "fifa": ["first", "second", "third"]}

AWARD_TAG = {"1.": "first", "2.": "second", "3.": "third"}


def count_years(entry):
    # "Klub: 1999, 2005, 2006" -> 3 ; "2022" -> 1
    part = entry.split(":", 1)[1] if ":" in entry else entry
    return len(re.findall(r"\d{4}", part))


def validate(name, key, arr, counts):
    """Zwraca liste bledow spojnosci detail[key] vs counts[key]."""
    errs = []
    arr = arr or []
    c = (counts or {}).get(key)
    if key in FLAT:
        want = c or 0
        got = sum(count_years(e) for e in arr)
        if got != want:
            errs.append(f"{key}: lat {got} != counts {want}")
    elif key in PLACED_CLUB:
        want = {p: (c or {}).get(p, 0) for p in PLACED_CLUB[key]}
        got = {"win": 0, "final": 0}
        for e in arr:
            n = count_years(e)
            if n == 0:
                errs.append(f"{key}: brak roku w '{e}'")
                continue
            m = re.search(r"\(([^)]+)\)", e)
            if m and norm(m.group(1)) == "final":
                got["final"] += n   # przegrany final LM/PU z tagiem "(finał)" (obsluguje tez wiele lat)
            else:
                got["win"] += n     # same lata = wygrane
        if got != want:
            errs.append(f"{key}: {got} != counts {want}")
    elif key in REP:
        want = {p: (c or {}).get(p, 0) for p in REP[key]}
        got = {"win": 0, "final": 0, "semi": 0}
        for e in arr:
            n = count_years(e)
            if n == 0:
                errs.append(f"{key}: brak roku w '{e}'")
                continue
            m = re.search(r"\(([^)]+)\)", e)
            tag = norm(m.group(1)) if m else ""
            slot = {"mistrz": "win", "final": "final", "polfinal": "semi"}.get(tag)
            if slot:
                got[slot] += n
            else:
                errs.append(f"{key}: nieznany tag w '{e}'")
        if got != want:
            errs.append(f"{key}: {got} != counts {want}")
    elif key in AWARD:
        want = {p: (c or {}).get(p, 0) for p in AWARD[key]}
        got = {"first": 0, "second": 0, "third": 0}
        for e in arr:
            n = count_years(e)
            if n == 0:
                errs.append(f"{key}: brak roku w '{e}'")
                continue
            m = re.search(r"\(([123]\.)\)", e)
            slot = AWARD_TAG.get(m.group(1)) if m else None
            if slot:
                got[slot] += n
            else:
                errs.append(f"{key}: nieznane miejsce w '{e}'")
        if got != want:
            errs.append(f"{key}: {got} != counts {want}")
    else:
        errs.append(f"{key}: nieznana kategoria")
    return errs


def validate_player(name, detail, counts):
    """Pelna dwukierunkowa walidacja detail <-> counts dla wszystkich kategorii."""
    detail = detail or {}
    counts = counts or {}
    errs = []
    keys = list(TROPHY_KEYS) + [k for k in detail if k not in TROPHY_KEYS]
    for key in keys:
        errs.extend(validate(name, key, detail.get(key) or [], counts))
    return errs


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Dopisuje detail/counts do players.json z pelna walidacja.")
    ap.add_argument("players_path", help="Sciezka do players.json")
    ap.add_argument("detail_path", help="Sciezka do pliku delta/detail JSON")
    ap.add_argument("--dry-run", action="store_true", help="Tylko walidacja i raport roznic bez zapisu")
    args = ap.parse_args()

    data = load_json(args.players_path)
    details = load_json(args.detail_path)

    by_norm = {norm(p["name"]): p for p in data["players"]}
    all_errs, applied, corrections = [], [], []
    for name, entry in details.items():
        p = by_norm.get(norm(name))
        if not p:
            all_errs.append(f"BRAK gracza: {name}")
            continue
        # Wariant B: {"counts":..., "detail":...}; wariant A: samo detail (mapa kategorii->lista).
        if isinstance(entry, dict) and ("detail" in entry or "counts" in entry):
            new_counts, detail = entry.get("counts"), entry.get("detail", {})
        else:
            new_counts, detail = None, entry
        if new_counts is not None:
            diff = counts_diff(p.get("counts") or {}, new_counts)
            if diff:
                corrections.append((p["name"], diff))
            counts = new_counts
        else:
            counts = p.get("counts") or {}

        for e in validate_player(name, detail, counts):
            all_errs.append(f"{name} -> {e}")

        by, unk, mm = compute_by_league(detail, counts)
        for u in unk:
            all_errs.append(f"{name} -> nierozpoznany klub w byLeague: {u}")
        for k, got, want in mm:
            all_errs.append(f"{name} -> byLeague.{k} ({got}) != counts ({want})")

        if new_counts is not None:
            p["counts"] = new_counts
        p["detail"] = detail
        if by:
            p["byLeague"] = by
        else:
            p.pop("byLeague", None)
        applied.append(p["name"])

    if corrections:
        print("KOREKTY COUNTS (Wikipedia = zrodlo prawdy):")
        for nm, diff in corrections:
            tot = sum(d[3] for d in diff)
            print(f"  {nm}:")
            for key, o, n, dp in diff:
                print(f"    {key}: {o} -> {n}  ({dp:+g} pkt)")
            print(f"    RAZEM: {tot:+g} pkt")
    if all_errs:
        print("BLEDY SPOJNOSCI (detail vs counts / byLeague):")
        for e in all_errs:
            print("  -", e)
        print("Nie zapisano. Popraw dane i uruchom ponownie.")
        sys.exit(1)

    print("OK - spojne z counts i byLeague:", ", ".join(applied))
    if args.dry_run:
        print("(--dry-run: bez zapisu)")
        return
    save_json(args.players_path, data, indent=1)
    print("Zapisano", args.players_path)


if __name__ == "__main__":
    main()
