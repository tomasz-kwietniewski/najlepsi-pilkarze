# -*- coding: utf-8 -*-
"""
Lekkie testy skryptow z tools/ - bez frameworka, sam assert i stdlib (dziala w CI bez Pillow).
Pokrywaja:
  - merge_detail.validate() i validate_player() - dwukierunkowa spojnosc detail <-> counts,
  - build_league_split.club_to_league() i compute_by_league() - mapowanie klub -> liga,
  - fetch_awards.validate_cli_args() - blokada destrukcyjnej kombinacji --from-year + --apply,
  - merge_caps.apply_caps() - regula wszystko albo nic,
  - common.slug() / norm() - obsluga 'ł'/'Ł',
  - scoring_weights - parser wag ze scoring.js (twarde bledy),
  - pelna integralnosc realnego players.json, plikow graficznych i spojnosc HTML/metodologii.

Uruchom: python test/tools.test.py
"""
import copy
import json
import os
import re
import sys
from collections import Counter

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import build_league_split as bls          # noqa: E402
import common                             # noqa: E402
import fetch_awards as fa                 # noqa: E402
import merge_caps as mc                   # noqa: E402
import merge_detail as md                 # noqa: E402
import scoring_weights as sw              # noqa: E402

PASS = 0


def check(name, cond):
    global PASS
    assert cond, "FAIL: " + name
    PASS += 1
    print("  ok  " + name)


# --- common: norm / slug z 'ł' ---
check("common.slug: ł -> l (Łukasz Fabiański)", common.slug("Łukasz Fabiański") == "lukasz-fabianski")
check("common.norm: ł -> l (Michał)", common.norm("Michał") == "michal")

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
check("ucl: 2 przegrane finaly w jednej linii liczone jako 2",
      md.validate("X", "ucl", ["AC Milan: 1993, 1995 (finał)"],
                  {"ucl": {"win": 0, "final": 2}}) == [])
check("ucl: brak roku przy (finał) jest bledem",
      md.validate("X", "ucl", ["AC Milan (finał)"], {"ucl": {"win": 0, "final": 1}}) != [])
check("ucl: brak tagu (finał) liczony jako wygrana - rozjazd wykryty",
      md.validate("X", "ucl", ["Milan: 2003, 2005"], {"ucl": {"win": 1, "final": 1}}) != [])

# --- merge_detail.validate_player: dwukierunkowosc (brak klucza w detail) ---
check("validate_player: niezerowe counts bez wpisu w detail jest bledem",
      md.validate_player("X", {}, {"ucl": {"win": 1, "final": 0}}) != [])
check("validate_player: puste counts i puste detail = OK",
      md.validate_player("X", {}, {}) == [])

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

# --- build_league_split: mapowanie klub -> liga + granice slow ---
for club, league in [("Barcelona", "Hiszpania"), ("Real Madryt", "Hiszpania"),
                     ("Bayern Monachium", "Niemcy"), ("Manchester United", "Anglia"),
                     ("Juventus", "Włochy"), ("Paris Saint-Germain", "Francja"),
                     ("Porto", "Portugalia"), ("Ajax", "Holandia")]:
    check("klub->liga: %s -> %s" % (club, league), bls.club_to_league(club) == league)
for bad_club in ("Galatasaray", "Internacional", "Sporting Gijón", "Venice"):
    check("klub spoza top-7 nierozpoznany (%s)" % bad_club, bls.club_to_league(bad_club) is None)

_, unk_nocolon, _ = bls.compute_by_league({"league": ["Barcelona 2020"]}, {"league": 1})
check("compute_by_league: wpis bez dwukropka jest bledem", len(unk_nocolon) == 1)

# --- fetch_awards: blokada --from-year + --apply ---
try:
    fa.validate_cli_args(fa.parse_args(["--from-year", "2025", "--apply"]))
    blocked = False
except ValueError:
    blocked = True
check("fetch_awards: --from-year + --apply zablokowane", blocked)
fa.validate_cli_args(fa.parse_args(["--apply"]))
fa.validate_cli_args(fa.parse_args(["--from-year", "2025"]))
check("fetch_awards: --apply oraz --from-year osobno dozwolone", True)

# --- merge_caps: wszystko albo nic ---
sample_db = {"players": [{"name": "A", "appearances": 100, "goals": 10, "natApp": 20, "natGoals": 2}]}
before = copy.deepcopy(sample_db)
applied, errs = mc.apply_caps(sample_db, {
    "A": {"natApp": 25, "natGoals": 3},
    "Nieistniejacy": {"natApp": 10, "natGoals": 1},
}, bump=True)
check("merge_caps: przy bledzie nic nie zostaje zmodyfikowane",
      len(errs) == 1 and applied == [] and sample_db == before)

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

for fn_name, fn in [("load_league_mult", sw.load_league_mult), ("load_weights", sw.load_weights)]:
    try:
        fn(os.path.join(ROOT, "package.json"))
        ok = False
    except Exception:
        ok = True
    check("%s: brak obiektu = twardy blad" % fn_name, ok)

# --- integralnosc realnych danych ---
data = common.load_players()
players = data["players"]
check("players.json: co najmniej 150 graczy (%d)" % len(players), len(players) >= 150)
check("kazdy gracz ma zrodlo (link do Wikipedii)",
      all((p.get("source") or "").startswith("https://en.wikipedia.org/wiki/") for p in players))
srcs = [p["source"] for p in players]
check("zrodla unikalne (brak dwoch graczy z tego samego artykulu)", len(set(srcs)) == len(srcs))
check("nazwy unikalne", len({p["name"] for p in players}) == len(players))
check("kazde zdjecie istnieje na dysku i jest prawdziwym JPEG",
      all(
          os.path.exists(os.path.join(ROOT, "public", p["photo"]))
          and open(os.path.join(ROOT, "public", p["photo"]), "rb").read(3) == b"\xff\xd8\xff"
          for p in players
      ))
check("kazde zdjecie ma miniaturke webp",
      all(os.path.exists(os.path.join(ROOT, "public",
          p["photo"].replace("img/", "img/thumb/").rsplit(".", 1)[0] + ".webp")) for p in players))

img_dir = os.path.join(ROOT, "public", "img")
thumb_dir = os.path.join(img_dir, "thumb")
used_imgs = {os.path.basename(p["photo"]) for p in players}
used_thumbs = {os.path.splitext(fn)[0] + ".webp" for fn in used_imgs}
disk_imgs = {f for f in os.listdir(img_dir) if os.path.isfile(os.path.join(img_dir, f))}
disk_thumbs = {f for f in os.listdir(thumb_dir) if os.path.isfile(os.path.join(thumb_dir, f))}
check("brak osieroconych plikow w public/img i public/img/thumb",
      disk_imgs == used_imgs and disk_thumbs == used_thumbs)

check("natApp <= appearances i natGoals <= goals",
      all(p.get("natApp", 0) <= p["appearances"] and p.get("natGoals", 0) <= p["goals"] for p in players))
check("byLeague uzywa wylacznie lig z LEAGUE_MULT",
      all(lg in sw.LEAGUE_MULT for p in players for cat in (p.get("byLeague") or {}).values() for lg in cat))

# Pelna dwukierunkowa walidacja detail <-> counts dla wszystkich graczy (bramka w CI!)
detail_errs = []
for p in players:
    for err in md.validate_player(p["name"], p.get("detail"), p.get("counts")):
        detail_errs.append("%s: %s" % (p["name"], err))
check("pelna walidacja detail <-> counts dla wszystkich %d graczy" % len(players),
      not detail_errs or not print("  BLEDY:", "; ".join(detail_errs[:5])))

# Spojnosc wersji ?v= i danych metodologii w HTML
with open(os.path.join(ROOT, "public", "index.html"), encoding="utf-8") as f:
    idx_html = f.read()
with open(os.path.join(ROOT, "public", "metodologia.html"), encoding="utf-8") as f:
    met_html = f.read()
v_idx = re.search(r'scoring\.js\?v=([^"]+)', idx_html)
v_met = re.search(r'scoring\.js\?v=([^"]+)', met_html)
check("index.html i metodologia.html maja ten sam cachebust scoring.js?v=",
      bool(v_idx and v_met and v_idx.group(1) == v_met.group(1)))

m_lg = re.search(r'<script type="application/json" id="leagues">(.*?)</script>', met_html, re.S)
leagues = json.loads(m_lg.group(1))
italy = next(L for L in leagues if L["name"] == "Włochy")
check("metodologia.html: Calciopoli 2005 i 2006 = null (spojnie z punktacja)",
      italy["seasons"]["2005"] is None and italy["seasons"]["2006"] is None)
enc_ok = True
for L in leagues:
    vals = [v for v in L["seasons"].values() if v is not None]
    c = Counter(vals)
    enc = 1.0 / sum((cnt / len(vals)) ** 2 for cnt in c.values())
    if abs(enc - L["all"]["enc"]) > 1e-6 or len(vals) != L["all"]["n"]:
        enc_ok = False
check("metodologia.html: matematyka ENC zgadza sie z tabela sezonow", enc_ok)

print("\nPRZESZLO: %d asercji" % PASS)
