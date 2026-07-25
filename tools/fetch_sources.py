# -*- coding: utf-8 -*-
"""
fetch_sources.py - uzupelnia brakujace pole `source` (link do artykulu na en.wikipedia).

Gracze z kohorty legacy (migracja z arkusza 2010) nie mieli zapisanego zrodla, wiec strona
nie pokazywala im linku "Zrodlo: Wikipedia". Skrypt szuka artykulu przez API i WERYFIKUJE
kandydata, zanim cokolwiek zapisze:
  - KAZDY czlon nazwiska musi wystapic w tytule artykulu (bez tego wyszukiwarka podsuwa
    krewnych: dla "Paolo Maldini" trafial syn Daniel, dla "Zinedine Zidane" syn Luca),
  - opis/streszczenie musi mowic o pilkarzu (footballer / football player / manager...),
  - artykul nie moze byc juz uzyty przez innego gracza (ochrona przed imiennikami:
    "Luis Suarez" z lat 60. to inny czlowiek niz Urugwajczyk).
Nazwy spolszczone (Szewczenko, Nedved) maja jawny alias - nie zgaduj ich wyszukiwarka.

Domyslnie DRY-RUN: wypisuje propozycje z opisem do przejrzenia. Zapis dopiero z --apply.
Uzycie: python tools/fetch_sources.py [--apply] [--players public/data/players.json]
"""
import json
import os
import sys
import time
import unicodedata
import urllib.parse
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
UA = "najlepsi-pilkarze/1.0 (https://najlepsipilkarze.tomaszkwietniewski.pl; hobby)"
API = "https://en.wikipedia.org/w/api.php"
PAUSE = 1.5

# Nazwy zapisane po polsku albo inaczej niz tytul artykulu - jawne mapowanie zamiast zgadywania.
ALIAS = {
    "Ronaldo (R9)": "Ronaldo (Brazilian footballer)",
    "Andrij Szewczenko": "Andriy Shevchenko",
    "Denis Bergkamp": "Dennis Bergkamp",
    "Pavel Nedved": "Pavel Nedvěd",
    "Juan Sebastián Verón": "Juan Sebastián Verón",
}
FOOT_WORDS = ("footballer", "football player", "football manager", "football coach",
              "goalkeeper", "soccer", "plays as a", "played as a")


def norm(s):
    s = s.replace(u"ł", "l").replace(u"Ł", "L")
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().casefold().strip()


def name_tokens(name):
    """Czlony nazwy bez nawiasow: "Ronaldo (R9)" -> ["ronaldo"]."""
    base = name.split("(")[0]
    return [t for t in norm(base).replace("-", " ").split() if len(t) > 1]


def api(params):
    params = dict(params, format="json", formatversion="2")
    url = API + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for attempt in range(5):
        try:
            return json.loads(urllib.request.urlopen(req, timeout=30).read().decode("utf-8"))
        except Exception as e:
            if attempt == 4:
                raise
            print("   retry (%s)" % e, flush=True)
            time.sleep(3 * (attempt + 1))


def candidates(name):
    """Tytuly kandydatow: alias (jesli jest) albo wyniki wyszukiwarki.
    Kolejnosc: dokladne trafienie tytulu, potem reszta (wyszukiwarka lubi podsuwac krewnych)."""
    if name in ALIAS:
        return [ALIAS[name]]
    res = api({"action": "query", "list": "search", "srsearch": name + " footballer", "srlimit": 5})
    titles = [r["title"] for r in res.get("query", {}).get("search", [])]
    want = norm(name.split("(")[0])
    return sorted(titles, key=lambda t: 0 if norm(t) == want else 1)


def describe(title):
    """(opis, czy_pilkarz) na podstawie shortdesc + poczatku artykulu."""
    res = api({"action": "query", "prop": "extracts|description", "exintro": 1,
               "explaintext": 1, "titles": title, "redirects": 1})
    pages = res.get("query", {}).get("pages", [])
    if not pages or pages[0].get("missing"):
        return None, None, False
    page = pages[0]
    desc = page.get("description") or ""
    extract = (page.get("extract") or "").replace("\n", " ")[:220]
    blob = (desc + " " + extract).lower()
    return page["title"], (desc or extract[:80]), any(w in blob for w in FOOT_WORDS)


def main():
    apply = "--apply" in sys.argv
    argv = sys.argv[1:]
    players_path = argv[argv.index("--players") + 1] if "--players" in argv \
        else os.path.join(ROOT, "public", "data", "players.json")

    data = json.load(open(players_path, encoding="utf-8"))
    used = {(p.get("source") or "").strip() for p in data["players"] if (p.get("source") or "").strip()}
    missing = [p for p in data["players"] if not (p.get("source") or "").strip()]
    print("Graczy bez source: %d\n" % len(missing))

    found, problems = [], []
    for p in missing:
        name = p["name"]
        print("Szukam:", name, flush=True)
        hit = None
        tokens = name_tokens(name) if name not in ALIAS else []
        for cand in candidates(name):
            # bramka nazwiska PRZED zapytaniem o opis: krewni maja wspolne nazwisko, ale nie imie
            if tokens and not all(t in norm(cand) for t in tokens):
                print("   odrzucone (tytul nie zawiera pelnej nazwy):", cand)
                continue
            title, desc, is_foot = describe(cand)
            time.sleep(PAUSE)
            if not title:
                continue
            url = "https://en.wikipedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_"))
            if not is_foot:
                print("   odrzucone (nie pilkarz):", title, "-", desc)
                continue
            if url in used:
                print("   odrzucone (artykul juz przypisany innemu graczowi):", title)
                continue
            hit = (url, title, desc)
            break
        if hit:
            url, title, desc = hit
            used.add(url)
            found.append((p, url, title, desc))
            print("   -> %s  [%s]" % (title, desc))
        else:
            problems.append(name)
            print("   BRAK pewnego dopasowania")

    print("\n=== PODSUMOWANIE ===")
    print("Dopasowano: %d / %d" % (len(found), len(missing)))
    if problems:
        print("Bez dopasowania (uzupelnij recznie):", ", ".join(problems))

    if not apply:
        print("\n(dry-run - nic nie zapisano; uruchom z --apply)")
        return
    for p, url, _t, _d in found:
        p["source"] = url
    json.dump(data, open(players_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\nZAPISANO %s - uzupelniono source u %d graczy." % (players_path, len(found)))


if __name__ == "__main__":
    main()
