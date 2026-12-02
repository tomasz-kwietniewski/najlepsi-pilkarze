# -*- coding: utf-8 -*-
"""Dopisuje natApp/natGoals (wystepy i gole w reprezentacji) do graczy w players.json.
Klub wyliczany na stronie jako appearances-natApp / goals-natGoals, wiec WALIDUJEMY,
ze natApp<=appearances i natGoals<=goals (inaczej klub wyszedlby ujemny).
Regula "wszystko albo nic": przy dowolnym bledzie plik nie jest zapisywany.

Wejscie: JSON {"Nazwa": {"natApp": N, "natGoals": M, "natTeam": "..."}, ...}
  - pasuje wprost plik `infobox.json` z tools/fetch_wiki.py (doroczna aktualizacja).
Dopasowanie nazw odporne na akcenty/wielkosc liter (NFKD+casefold, ł->l).

Uzycie: python tools/merge_caps.py public/data/players.json caps.json [--dry-run] [--bump]

  --bump  DOROCZNA AKTUALIZACJA: przyrost wystepow/goli w kadrze (np. po mundialu) dolicza
          takze do `appearances`/`goals`, bo suma = klub + reprezentacja. Bez tej flagi
          zmienia sie tylko natApp/natGoals (czyli rozbicie klub/kadra), a suma zostaje.
          Uwaga: --bump zaklada, ze wystepy KLUBOWE sie nie zmienily (sezon klubowy zamkniety).
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_json, norm, save_json  # noqa: E402


def apply_caps(data, caps, bump=False):
    """Waliduje i przygotowuje aktualizacje (wszystko albo nic). Zwraca (applied, errs)."""
    by_norm = {norm(p["name"]): p for p in data["players"]}
    errs, updates, applied = [], [], []
    for name, v in caps.items():
        p = by_norm.get(norm(name))
        if not p:
            errs.append("BRAK gracza: " + name)
            continue
        na, ng = v.get("natApp"), v.get("natGoals")
        if na is None:
            errs.append(name + ": brak natApp (nie pobrano)")
            continue
        d_app = na - (p.get("natApp") or 0)
        d_goals = (ng - (p.get("natGoals") or 0)) if ng is not None else 0
        if bump and d_app < 0:
            errs.append("%s: natApp spadlo %d -> %d (podejrzane)"
                        % (name, p.get("natApp") or 0, na))
            continue
        base_app = (p.get("appearances") or 0) + (d_app if bump else 0)
        base_goals = (p.get("goals") or 0) + (d_goals if bump else 0)
        if na > base_app:
            errs.append("%s: natApp %d > appearances %d" % (name, na, base_app))
            continue
        if ng is not None and ng > base_goals:
            errs.append("%s: natGoals %d > goals %d" % (name, ng, base_goals))
            continue
        updates.append((p, na, ng, d_app, d_goals, base_app, base_goals))

    if errs:
        return [], errs

    for p, na, ng, d_app, d_goals, base_app, base_goals in updates:
        if bump and (d_app or d_goals):
            p["appearances"], p["goals"] = base_app, base_goals
        p["natApp"] = na
        if ng is not None:
            p["natGoals"] = ng
        if d_app or d_goals:
            applied.append("%s (kadra %d wyst/%dg; %+d wyst, %+d goli)"
                           % (p["name"], na, ng if ng is not None else 0, d_app, d_goals))
    return applied, []


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Dopisuje natApp/natGoals do players.json (wszystko albo nic).")
    ap.add_argument("players_path", help="Sciezka do players.json")
    ap.add_argument("caps_path", help="Sciezka do caps.json / infobox.json")
    ap.add_argument("--dry-run", action="store_true", help="Tylko walidacja bez zapisu")
    ap.add_argument("--bump", action="store_true", help="Dolicz przyrost kadry takze do appearances/goals")
    args = ap.parse_args()

    data = load_json(args.players_path)
    caps = load_json(args.caps_path)
    applied, errs = apply_caps(data, caps, bump=args.bump)

    if errs:
        print("BLEDY (nic nie zapisano):")
        for e in errs:
            print("  -", e)
        sys.exit(1)

    print("OK:", "; ".join(applied) if applied else "brak zmian")
    if args.dry_run:
        print("(--dry-run: bez zapisu)")
        return
    save_json(args.players_path, data, indent=1)
    print("Zapisano", args.players_path)


if __name__ == "__main__":
    main()
