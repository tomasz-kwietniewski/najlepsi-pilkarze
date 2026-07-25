# -*- coding: utf-8 -*-
"""
Lekkie testy skryptow z tools/ - bez frameworka, sam assert (jak test/scoring.test.js).
Pokrywaja logike, ktora dotad nie miala zadnej bramki:
  - merge_detail.validate() - spojnosc "Trofea i lata" z counts (wszystkie 4 rodziny kategorii),
  - build_league_split.club_to_league() - mapowanie klub -> liga (kruche regexy),
  - scoring_weights - parser wag ze scoring.js (twarde bledy zamiast cichych fallbackow),
  - integralnosc realnego players.json (source, byLeague, unikalnosc).

Uruchom: python test/tools.test.py
"""
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import build_league_split as bls          # noqa: E402
import merge_detail as md                 # noqa: E402
import scoring_weights as sw              # noqa: E402

PASS = 0


def check(name, cond):
    global PASS
    assert cond, "FAIL: " + name
    PASS += 1
    print("  ok  " + name)


# --- merge_detail.validate: kategorie plaskie (lata po dwukropku) ---
check("flat: 3 lata == counts 3",
      md.validate("X", "league", ["Barcelona: 1999, 2005, 2006"], {"league": 3}) == [])
check("flat: 2 kluby, 4 lata == counts 4",
      md.validate("X", "league", ["Bayern: 2013, 2014", "PSG: 2022, 2023"], {"league": 4}) == [])
check("flat: rozjazd lat vs counts jest bledem",
      md.validate("X", "league", ["Barcelona: 1999, 2005"], {"league": 3}) != [])

# --- merge_detail.validate: klubowe z miejscami (wygrana vs przegrany final) ---
check("ucl: 2 wygrane + 1 przegrany final",
      md.validate("X", "ucl", ["Milan: 2003, 2007", "Milan: 2005 (finał)"],
                  {"ucl": {"win": 2, "final": 1}}) == [])
check("ucl: brak tagu (finał) liczony jako wygrana - rozjazd wykryty",
      md.validate("X", "ucl", ["Milan: 2003, 2005"], {"ucl": {"win": 1, "final": 1}}) != [])

# --- merge_detail.validate: reprezentacja (mistrz/final/polfinal) ---
check("wc: mistrz + final + polfinal",
      md.validate("X", "wc", ["2022 (mistrz)", "2014 (finał)", "1990 (półfinał)"],
                  {"wc": {"win": 1, "final": 1, "semi": 1}}) == [])
check("wc: nieznany tag jest bledem",
      md.validate("X", "wc", ["2022 (cwiercfinal)"], {"wc": {"win": 1}}) != [])
check("euro: polfinal z 'ł' rozpoznany (pulapka NFKD)",
      md.validate("X", "euro", ["2016 (półfinał)"], {"euro": {"semi": 1}}) == [])

# --- merge_detail.validate: nagrody indywidualne ---
check("ballon: 1./2./3. miejsca",
      md.validate("X", "ballon", ["2009 (1.)", "2011 (2.)", "2007 (3.)"],
                  {"ballon": {"first": 1, "second": 1, "third": 1}}) == [])
check("ballon: brak miejsca w nawiasie jest bledem",
      md.validate("X", "ballon", ["2009"], {"ballon": {"first": 1}}) != [])
check("nieznana kategoria jest bledem",
      md.validate("X", "nieistniejaca", ["2020"], {}) != [])

# --- build_league_split: mapowanie klub -> liga ---
for club, league in [("Barcelona", "Hiszpania"), ("Real Madryt", "Hiszpania"),
                     ("Bayern", "Niemcy"), ("Manchester United", "Anglia"),
                     ("Juventus", "Włochy"), ("PSG", "Francja"),
                     ("Porto", "Portugalia"), ("Ajax", "Holandia")]:
    check("klub->liga: %s -> %s" % (club, league), bls.club_to_league(club) == league)
check("klub spoza top-7 nierozpoznany (Galatasaray)", bls.club_to_league("Galatasaray") is None)

# --- scoring_weights: parser wag ze scoring.js ---
check("WEIGHTS: mistrzostwo 5", sw.WEIGHTS["league"] == 5)
check("WEIGHTS: MS 12/8/6", sw.WEIGHTS["wc"] == {"win": 12, "final": 8, "semi": 6})
check("LEAGUE_MULT: 7 lig, Anglia 1.0, Niemcy 0.6",
      len(sw.LEAGUE_MULT) == 7 and sw.LEAGUE_MULT["Anglia"] == 1.0 and sw.LEAGUE_MULT["Niemcy"] == 0.6)
check("TROPHY_KEYS czytane z CATEGORIES (14 kategorii, wc pierwsza)",
      len(sw.TROPHY_KEYS) == 14 and sw.TROPHY_KEYS[0] == "wc")
check("league_mult: liga spoza tabeli -> 1 (bez kary)", sw.league_mult("Szkocja") == 1)
check("national_points: 3 mistrzostwa Niemiec = 3 x 5 x 0.6 = 9",
      abs(sw.national_points("league", {"Niemcy": 3}) - 9) < 1e-9)
check("score_player: 350 wystepow MID = 10 pkt",
      abs(sw.score_player({"position": "MID", "appearances": 350, "goals": 0, "counts": {}}) - 10) < 1e-9)

# parser musi krzyczec, a nie cicho zwracac pustke
try:
    sw.load_league_mult(os.path.join(ROOT, "package.json"))
    ok = False
except Exception:
    ok = True
check("load_league_mult: brak LEAGUE_MULT = twardy blad (nie ciche {})", ok)
try:
    sw.load_weights(os.path.join(ROOT, "package.json"))
    ok = False
except Exception:
    ok = True
check("load_weights: brak WEIGHTS = twardy blad", ok)

# --- integralnosc realnych danych ---
data = json.load(open(os.path.join(ROOT, "public", "data", "players.json"), encoding="utf-8"))
players = data["players"]
check("players.json: 150 graczy", len(players) == 150)
check("kazdy gracz ma zrodlo (link do Wikipedii)",
      all((p.get("source") or "").startswith("https://en.wikipedia.org/wiki/") for p in players))
srcs = [p["source"] for p in players]
check("zrodla unikalne (brak dwoch graczy z tego samego artykulu)", len(set(srcs)) == len(srcs))
check("nazwy unikalne", len({p["name"] for p in players}) == len(players))
check("kazde zdjecie istnieje na dysku",
      all(os.path.exists(os.path.join(ROOT, "public", p["photo"])) for p in players))
check("kazde zdjecie ma miniaturke webp",
      all(os.path.exists(os.path.join(ROOT, "public",
          p["photo"].replace("img/", "img/thumb/").rsplit(".", 1)[0] + ".webp")) for p in players))
check("natApp <= appearances i natGoals <= goals",
      all(p.get("natApp", 0) <= p["appearances"] and p.get("natGoals", 0) <= p["goals"] for p in players))
check("byLeague uzywa wylacznie lig z LEAGUE_MULT",
      all(lg in sw.LEAGUE_MULT for p in players for cat in (p.get("byLeague") or {}).values() for lg in cat))

print("\nPRZESZLO: %d asercji" % PASS)
