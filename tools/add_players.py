# -*- coding: utf-8 -*-
"""
add_players.py - dodaje NOWYCH piłkarzy do players.json (krok 7 procedury aktualizacji).

Obsługuje pełny schemat rekordu (`detail`, `byLeague`, `natApp`, `natGoals`, `active`):
  - waliduje `detail` <-> `counts` w obie strony (wszystkie 14 kategorii),
  - wylicza `byLeague` OD RAZU (dzieki temu `--min-points` stosuje mnoznik ligi!),
  - pilnuje wymagalnosci pol i poprawnosci pozycji (GK/DEF/MID/FWD).

Wejście: JSON {"Nazwa": {position, appearances, goals, natApp, natGoals, source, counts, detail,
                         active?, notes?}}

Użycie:
  python tools/add_players.py public/data/players.json tmp/nowi.json --dry-run
  python tools/add_players.py public/data/players.json tmp/nowi.json --min-points 100
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_league_split import compute_by_league  # noqa: E402
from common import load_json, norm, save_json, slug  # noqa: E402
from merge_detail import validate_player  # noqa: E402
from scoring_weights import score_player  # noqa: E402

VALID_POSITIONS = {"GK", "DEF", "MID", "FWD"}
REQUIRED_FIELDS = ("position", "appearances", "goals", "counts")


def main():
    sys.stdout.reconfigure(encoding="utf-8")   # nazwiska maja diakrytyki (İlkay Gündoğan)
    ap = argparse.ArgumentParser(description="Dodaje nowych pilkarzy do players.json z walidacja i byLeague.")
    ap.add_argument("players_path", help="Sciezka do players.json")
    ap.add_argument("new_path", help="Sciezka do pliku JSON z nowymi pilkarzami")
    ap.add_argument("--dry-run", action="store_true", help="Tylko walidacja i raport bez zapisu")
    ap.add_argument("--min-points", type=float, default=None, help="Prog punktowy (po mnozniku ligi)")
    args = ap.parse_args()

    data = load_json(args.players_path)
    new = load_json(args.new_path)
    existing = {norm(p["name"]) for p in data["players"]}

    errs, added, skipped = [], [], []
    for name, e in new.items():
        if norm(name) in existing:
            errs.append("%s: juz jest w rankingu" % name)
            continue
        missing = [f for f in REQUIRED_FIELDS if f not in e]
        if missing:
            errs.append("%s: brak wymaganych pol: %s" % (name, ", ".join(missing)))
            continue
        if e["position"] not in VALID_POSITIONS:
            errs.append("%s: nieznana pozycja %r (dozwolone: GK/DEF/MID/FWD)" % (name, e["position"]))
            continue

        rec = {
            "name": name,
            "position": e["position"],
            "appearances": e["appearances"],
            "goals": e["goals"],
            "style": "counts",
            "dataComplete": True,
            "source": e.get("source", ""),
            "photo": "img/%s.jpg" % slug(name),
            "counts": e["counts"],
            "detail": {k: v for k, v in (e.get("detail") or {}).items() if isinstance(v, list) and v},
            "natApp": e.get("natApp", 0),
            "natGoals": e.get("natGoals", 0),
        }
        if e.get("notes"):
            rec["notes"] = e["notes"]
        if e.get("active"):
            rec["active"] = True

        for msg in validate_player(name, rec["detail"], rec["counts"]):
            errs.append("%s -> %s" % (name, msg))
        if rec["natApp"] > rec["appearances"] or rec["natGoals"] > rec["goals"]:
            errs.append("%s: kadra wieksza niz suma wystepow/goli" % name)

        by, unk, mm = compute_by_league(rec["detail"], rec["counts"])
        for u in unk:
            errs.append("%s -> nierozpoznany klub w byLeague: %s" % (name, u))
        for k, got, want in mm:
            errs.append("%s -> byLeague.%s (%d) != counts (%d)" % (name, k, got, want))
        if by:
            rec["byLeague"] = by

        # Punktacja juz Z uwzglednieniem byLeague (mnoznika sily ligi)!
        pts = score_player(rec)
        if args.min_points is not None and pts < args.min_points:
            skipped.append((pts, name))
            continue
        added.append((pts, rec))

    if errs:
        print("BLEDY (nic nie zapisano):")
        for err in errs:
            print("  -", err)
        sys.exit(1)

    if skipped:
        print("PONIZEJ PROGU %g pkt (z mnoznikiem ligi) - pominieci:" % args.min_points)
        for pts, name in sorted(skipped, reverse=True):
            print("   %6.1f  %s" % (pts, name))

    print("\nDODAWANI:")
    for pts, rec in sorted(added, reverse=True, key=lambda x: x[0]):
        print("   %6.1f  %-24s %s" % (pts, rec["name"], rec["photo"]))
        data["players"].append(rec)

    if args.dry_run:
        print("\n(--dry-run: bez zapisu)")
        return
    save_json(args.players_path, data, indent=1)
    print("\nZapisano %s - graczy w rankingu: %d" % (args.players_path, len(data["players"])))
    print("PAMIETAJ o zdjeciach: python tools/fetch_photos.py && python tools/make_thumbs.py")


if __name__ == "__main__":
    main()
