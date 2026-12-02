# -*- coding: utf-8 -*-
"""
fetch_wiki.py - pobiera z angielskiej Wikipedii dane potrzebne do dorocznej aktualizacji rankingu:
  * sekcje "Honours" (trofea) -> <out>/honours/<slug>.txt
  * dane z infoboksu: wystepy/gole w reprezentacji (caps), kluby i lata -> <out>/infobox.json

Uzycie (z dowolnego katalogu):
  python tools/fetch_wiki.py --out tmp/wiki --active
  python tools/fetch_wiki.py --out tmp/wiki --names "Pedri|Nico Williams"
  python tools/fetch_wiki.py --out tmp/wiki --titles "Pedri|Nico_Williams"   (gracze spoza players.json)

Wikipedia rate-limituje szybkie zapytania (HTTP 429) - skrypt robi przerwy i retry.
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import PLAYERS_PATH, UA, load_json, save_json, slug  # noqa: E402

API = "https://en.wikipedia.org/w/api.php"
PAUSE = 2.0  # sekundy miedzy zapytaniami


def api_wikitext(title):
    url = API + "?" + urllib.parse.urlencode(
        {"action": "parse", "page": title, "prop": "wikitext", "format": "json", "redirects": "1"}
    )
    for attempt in range(6):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = json.loads(r.read().decode("utf-8"))
            if "error" in data:
                raise RuntimeError(data["error"].get("info", "blad API"))
            return data["parse"]["wikitext"]["*"]
        except Exception:
            if attempt == 5:
                raise
            time.sleep(4 * (attempt + 1))  # retry m.in. na HTTP 429


def title_from_source(url, name):
    if url and "/wiki/" in url:
        return urllib.parse.unquote(url.rsplit("/wiki/", 1)[1])
    return name.replace(" ", "_")


def honours_section(wikitext):
    """Tekst sekcji Honours (do nastepnego naglowka tego samego poziomu)."""
    m = re.search(r"^==\s*Honou?rs\s*==\s*$", wikitext, re.M | re.I)
    if not m:
        return ""
    rest = wikitext[m.end():]
    nxt = re.search(r"^==[^=]", rest, re.M)
    return rest[: nxt.start()] if nxt else rest


def num(val):
    """Wyluskuje liczbe z pola infoboksu: '{{0}}12', '[[...|191]]', '191<ref .../>' -> int."""
    if val is None:
        return None
    v = re.sub(r"<ref[^>]*?/>|<ref.*?</ref>", "", val, flags=re.S)
    v = re.sub(r"<!--.*?-->", "", v, flags=re.S)
    v = re.sub(r"\{\{0+\}\}", "", v)          # {{0}} to wyrownanie kolumn, nie liczba
    v = v.split("|")[-1].replace("]", "").replace("[", "")
    nums = re.findall(r"\d+", v)
    return int(nums[-1]) if nums else None


def field(wikitext, key):
    m = re.search(r"^\s*\|\s*" + key + r"\s*=([^\n]*)$", wikitext, re.M)
    return m.group(1).strip() if m else None


def infobox(wikitext):
    """Reprezentacja (ostatni wpis = seniorska kadra A) + kluby z latami (do statusu aktywnosci)."""
    out = {"natApp": None, "natGoals": None, "natTeam": None, "clubs": [], "currentClub": None}
    best_idx = -1
    for i in range(1, 12):
        team = field(wikitext, "nationalteam%d" % i)
        if not team:
            continue
        # pomijamy kadry mlodziezowe/olimpijskie - liczy sie seniorska (zwykle bez U.. w nazwie)
        if re.search(r"U-?\d{2}|Olympic|Youth", team, re.I):
            continue
        caps = num(field(wikitext, "nationalcaps%d" % i))
        if caps is None:
            continue
        if i > best_idx:
            best_idx = i
            out["natTeam"] = re.sub(r"[\[\]]", "", team).split("|")[-1].strip()
            out["natApp"] = caps
            out["natGoals"] = num(field(wikitext, "nationalgoals%d" % i)) or 0
    for i in range(1, 20):
        club = field(wikitext, "clubs%d" % i)
        if not club:
            continue
        years = field(wikitext, "years%d" % i) or ""
        years = re.sub(r"<!--.*?-->", "", years, flags=re.S).strip()
        out["clubs"].append(
            {
                "club": re.sub(r"[\[\]']", "", club).split("|")[-1].strip(),
                "years": years,
                "caps": num(field(wikitext, "caps%d" % i)),
                "goals": num(field(wikitext, "goals%d" % i)),
            }
        )
    cc = field(wikitext, "currentclub")
    if cc:
        out["currentClub"] = re.sub(r"[\[\]']", "", cc).split("|")[-1].strip()
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Pobiera sekcje Honours i infobox z en.wikipedia.")
    ap.add_argument("--out", default="tmp/wiki", help="Katalog wyjsciowy")
    ap.add_argument("--players", default=PLAYERS_PATH, help="Sciezka do players.json")
    ap.add_argument("--active", action="store_true", help="Tylko gracze z active:true")
    ap.add_argument("--names", default=None, help="Lista nazw rozdzielona '|'")
    ap.add_argument("--titles", default=None, help="Tytuly artykulow Wikipedii rozdzielone '|'")
    args = ap.parse_args()

    targets = []  # (nazwa wyswietlana, tytul Wiki)
    if args.titles:
        for t in args.titles.split("|"):
            targets.append((t.replace("_", " "), t))
    else:
        data = load_json(args.players)
        want = {n.strip().casefold() for n in args.names.split("|")} if args.names else None
        for p in data["players"]:
            if args.active and not p.get("active"):
                continue
            if want is not None and p["name"].casefold() not in want:
                continue
            targets.append((p["name"], title_from_source(p.get("source", ""), p["name"])))

    if not targets:
        print("Brak graczy do pobrania (podaj --active, --names albo --titles).")
        sys.exit(1)

    os.makedirs(os.path.join(args.out, "honours"), exist_ok=True)
    box = {}
    for i, (name, title) in enumerate(targets, 1):
        print("[%d/%d] %s (%s)" % (i, len(targets), name, title), flush=True)
        wt = api_wikitext(title)
        h = honours_section(wt)
        with open(os.path.join(args.out, "honours", slug(name) + ".txt"), "w", encoding="utf-8") as f:
            f.write("# " + name + " | " + title + "\n\n" + h)
        box[name] = infobox(wt)
        box[name]["title"] = title
        box[name]["honoursChars"] = len(h)
        time.sleep(PAUSE)

    save_json(os.path.join(args.out, "infobox.json"), box, indent=1)
    print("\nZapisano: %s/honours/*.txt oraz %s/infobox.json" % (args.out, args.out))


if __name__ == "__main__":
    main()
