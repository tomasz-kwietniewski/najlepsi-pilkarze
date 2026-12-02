# -*- coding: utf-8 -*-
"""
fetch_photos.py - dociąga BRAKUJĄCE zdjęcia do public/img/<slug>.jpg prosto z Wikipedii.

Zdjęcia hostujemy lokalnie. Hotlink do Wikimedia NIE działa (rate limit + HTTP 400 na
nietypowych rozmiarach miniatur) - dlatego pobieramy plik raz i trzymamy w repo.

Skrypt bierze tytuł artykułu z pola `source` gracza, pyta API o miniaturę (domyślnie 500 px),
konwertuje do prawdziwego RGB JPEG (Wikimedia dla przezroczystych/PNG potrafi oddać PNG)
i zapisuje ją jako JPG. Rusza tylko graczy, którym pliku brakuje.

Użycie:
  python tools/fetch_photos.py                 # uzupełnia braki
  python tools/fetch_photos.py --size 800      # inna szerokość miniatury
  python tools/fetch_photos.py --force         # nadpisz także istniejące
"""
import argparse
import io
import json
import os
import sys
import time
import urllib.parse
import urllib.request

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import PLAYERS_PATH, ROOT, UA, load_json, save_json, slug  # noqa: E402

IMG = os.path.join(ROOT, "public", "img")
API = "https://en.wikipedia.org/w/api.php"


def get(url, binary=False):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                raw = r.read()
            return raw if binary else json.loads(raw.decode("utf-8"))
        except Exception:
            if attempt == 4:
                raise
            time.sleep(3 * (attempt + 1))


def thumb_url(title, size):
    url = API + "?" + urllib.parse.urlencode({
        "action": "query", "prop": "pageimages", "piprop": "thumbnail",
        "pithumbsize": size, "titles": title, "format": "json", "redirects": "1",
    })
    pages = get(url)["query"]["pages"]
    page = list(pages.values())[0]
    return (page.get("thumbnail") or {}).get("source")


def save_as_jpeg(raw_bytes, dest_path):
    """Konwertuje pobrany obraz (w tym PNG/WebP z Wikimedii) na prawdziwy RGB JPEG."""
    with Image.open(io.BytesIO(raw_bytes)) as im:
        if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
            bg = Image.new("RGB", im.size, (21, 26, 34))  # --bg2
            im_rgba = im.convert("RGBA")
            bg.paste(im_rgba, mask=im_rgba.split()[-1])
            out = bg
        else:
            out = im.convert("RGB")
        out.save(dest_path, "JPEG", quality=85, optimize=True)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Pobiera brakujace zdjecia z Wikipedii jako prawdziwe JPEG.")
    ap.add_argument("--size", type=int, default=500, help="Szerokosc miniatury z API (domyslnie 500)")
    ap.add_argument("--force", action="store_true", help="Nadpisz takze istniejace pliki")
    ap.add_argument("--players", default=PLAYERS_PATH, help="Sciezka do players.json")
    args = ap.parse_args()

    data = load_json(args.players)
    os.makedirs(IMG, exist_ok=True)
    todo, ok, fail = [], 0, []
    for p in data["players"]:
        dest = os.path.join(IMG, slug(p["name"]) + ".jpg")
        if os.path.exists(dest) and not args.force:
            continue
        todo.append((p, dest))

    if not todo:
        print("Wszyscy gracze maja zdjecia - nic do zrobienia.")
        return

    for p, dest in todo:
        src = p.get("source") or ""
        title = urllib.parse.unquote(src.rsplit("/wiki/", 1)[1]) if "/wiki/" in src else p["name"]
        try:
            url = thumb_url(title, args.size)
            if not url:
                fail.append((p["name"], "brak miniatury w artykule"))
                continue
            save_as_jpeg(get(url, binary=True), dest)
            p["photo"] = "img/" + os.path.basename(dest)
            ok += 1
            print("  OK  %-24s <- %s" % (p["name"], url.rsplit("/", 1)[-1][:60]))
        except Exception as e:
            fail.append((p["name"], str(e)))
        time.sleep(1.5)

    if ok > 0:
        save_json(args.players, data, indent=1)
        print("\nPobrano %d zdjec do %s (zaktualizowano %s)" % (ok, IMG, args.players))
        print("PAMIETAJ o miniaturkach: python tools/make_thumbs.py")
    else:
        print("\nNie pobrano zadnego zdjecia - players.json nie zmieniono.")
    for name, why in fail:
        print("  BRAK: %-24s %s" % (name, why))
    if fail:
        print("Braki uzupelnij recznie (plik public/img/<slug>.jpg, 500 px, JPG).")


if __name__ == "__main__":
    main()
