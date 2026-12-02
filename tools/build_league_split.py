# -*- coding: utf-8 -*-
"""Dodaje pole byLeague (rozbicie 4 krajowych trofeow per liga) do players.json.
Zrodlem jest pole detail (Klub: lata). Waliduje, ze sumy == counts."""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import PLAYERS_PATH, load_players, save_players  # noqa: E402

CATS = ["league", "natCup", "leagueCup", "natSupercup"]

# Granice slow (\b) chronia przed falszywymi dopasowaniami (np. Internacional, Sporting Gijon, Venice).
CLUB2LEAGUE = [
    (re.compile(
        r"\b(?:Manchester United|Manchester City|Chelsea|Arsenal|Liverpool|Leicester(?: City)?|"
        r"Blackburn(?: Rovers)?|Leeds(?: United)?|Tottenham(?: Hotspur)?|Everton|Middlesbrough|"
        r"Aston Villa|Portsmouth|Wigan|Southampton|Sunderland|Newcastle|Nottingham(?: Forest)?|"
        r"West Ham|Crystal Palace)\b",
        re.I,
    ), "Anglia"),
    (re.compile(
        r"\b(?:FC )?(?:Barcelona|Real Madryt|Real Madrid|Atl[eé]tico(?: Madryt| Madrid)?|"
        r"Valencia|Deportivo(?: La Coru[nñ]a)?|Sevilla|Villarreal|Mallorca|"
        r"(?:Real )?Zaragoza|Real Sociedad|(?:Real )?Betis|Athletic(?: Bilbao| Club)?|"
        r"Espanyol|Celta(?: Vigo)?)\b",
        re.I,
    ), "Hiszpania"),
    (re.compile(
        r"\b(?:Juventus|(?:AC )?Milan|Inter(?: Mediolan| Milan)?(?!nacional)|Napoli|Lazio|"
        r"(?:AS )?Roma|Sampdoria|Fiorentina|Parma|Bologna|Torino|Atalanta)\b",
        re.I,
    ), "Włochy"),
    (re.compile(
        r"\b(?:Bayern(?: Monachium| Munich)?|(?:Borussia )?Dortmund|Werder(?: Brema| Bremen)?|"
        r"(?:VfB )?Stuttgart|(?:1\. FC )?Kaiserslautern|(?:VfL )?Wolfsburg|"
        r"(?:Bayer )?Leverkusen|Bayer|Schalke(?: 04)?|Borussia M[oö]nchengladbach|"
        r"Eintracht(?: Frankfurt)?|Hamburg(?:er SV)?|(?:RB )?Lipsk|(?:RB )?Leipzig)\b",
        re.I,
    ), "Niemcy"),
    (re.compile(
        r"\b(?:PSG|Paris Saint-Germain|(?:Olympique )?Lyon|Marsylia|Olympique Marsylia|"
        r"(?:Olympique )?Marseille|(?:AS )?Monaco|Bordeaux|Lille|Nantes|Lens|Auxerre|"
        r"Montpellier|Saint-[EÉ]tienne|Nancy|Rennes|Strasbourg|Guingamp|Sochaux|Nicea|Nice)\b",
        re.I,
    ), "Francja"),
    (re.compile(
        r"\b(?:(?:FC )?Porto|Benfica|Sporting(?: CP| Lizbona| Lisbon)?(?!\s+Gij)|"
        r"Boavista|Braga|Vit[oó]ria(?: SC)?)\b",
        re.I,
    ), "Portugalia"),
    (re.compile(
        r"\b(?:Ajax|PSV(?: Eindhoven)?|Feyenoord|Twente|AZ(?: Alkmaar)?|Utrecht|Vitesse)\b",
        re.I,
    ), "Holandia"),
]


def club_to_league(club):
    """Mapuje nazwe klubu na jedna z 7 top-lig (albo None dla klubow spoza top-7)."""
    if not club:
        return None
    hits = [lg for rx, lg in CLUB2LEAGUE if rx.search(club)]
    if len(hits) == 1:
        return hits[0]
    return None


def compute_by_league(detail, counts):
    """Wylicza slownik byLeague dla jednego gracza. Zwraca (by_league, unknown_clubs, mismatches)."""
    detail = detail or {}
    counts = counts or {}
    by = {}
    unknown = []
    mism = []
    for k in CATS:
        want = counts.get(k) or 0
        entries = detail.get(k) or []
        per = {}
        for entry in entries:
            i = entry.rfind(":")
            if i < 0:
                unknown.append(f"{entry} [{k}: brak dwukropka]")
                continue
            club = entry[:i].strip()
            years = [y for y in entry[i + 1:].split(",") if y.strip()]
            lg = club_to_league(club)
            if lg is None:
                unknown.append(f"{club} [{k}]")
            per[lg] = per.get(lg, 0) + len(years)
        total = sum(per.values())
        if total != want:
            mism.append((k, total, want))
        if per:
            clean = {lg: n for lg, n in per.items() if lg is not None}
            if clean:
                by[k] = clean
    return by, unknown, mism


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Generuje pole byLeague w players.json na podstawie detail.")
    ap.add_argument("--players", default=PLAYERS_PATH, help="Sciezka do players.json")
    ap.add_argument("--dry-run", action="store_true", help="Tylko walidacja bez zapisu")
    args = ap.parse_args()

    data = load_players(args.players)
    players = data["players"]
    unknown, mism = set(), []
    for p in players:
        by, unk, mm = compute_by_league(p.get("detail"), p.get("counts"))
        unknown.update(unk)
        for k, got, want in mm:
            mism.append((p["name"], k, got, want))
        if by:
            p["byLeague"] = by
        else:
            p.pop("byLeague", None)
    print("Nierozpoznane kluby:", " | ".join(sorted(unknown)) if unknown else "BRAK")
    print("Niezgodnosci suma vs counts:", len(mism))
    for m in mism:
        print("  ", m)
    if unknown or mism:
        print("PRZERWANO - napraw mapowanie/dane przed zapisem.")
        sys.exit(1)
    if args.dry_run:
        print("(--dry-run: bez zapisu)")
        return
    save_players(data, args.players)
    print("Zapisano byLeague dla", sum(1 for p in players if "byLeague" in p), "graczy.")


if __name__ == "__main__":
    main()
