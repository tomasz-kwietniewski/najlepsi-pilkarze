# -*- coding: utf-8 -*-
"""
make_thumbs.py - generuje miniaturki awatarow do public/img/thumb/.

Strona renderuje zdjecia jako male awatary (34-104 px), a pliki zrodlowe w public/img/
to pelne oryginaly (~80 KB kazdy, lacznie ~11 MB). Miniaturka 208 px (2x najwiekszy
awatar, wystarcza na retinie) w WebP wazy kilka KB. Lightbox dalej uzywa oryginalu.

Idempotentny: pomija miniaturki nowsze niz oryginal. Uruchamiac po fetch_photos.py.
Uzycie: python tools/make_thumbs.py [--force]
"""
import argparse
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT  # noqa: E402

IMG = os.path.join(ROOT, "public", "img")
THUMB = os.path.join(IMG, "thumb")
SIZE = 208


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Generuje miniaturki WebP 208 px do public/img/thumb/.")
    ap.add_argument("--force", action="store_true", help="Przelicz wszystkie miniaturki od nowa")
    args = ap.parse_args()

    os.makedirs(THUMB, exist_ok=True)
    made, skipped, total_in, total_out = 0, 0, 0, 0
    for fn in sorted(os.listdir(IMG)):
        src = os.path.join(IMG, fn)
        if not os.path.isfile(src) or not fn.lower().endswith((".jpg", ".jpeg", ".png")):
            continue
        dst = os.path.join(THUMB, os.path.splitext(fn)[0] + ".webp")
        if not args.force and os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(src):
            skipped += 1
            continue
        with Image.open(src) as raw:
            im = raw.convert("RGB")
            # awatary sa kwadratowe (object-fit: cover, gorna krawedz) - kadrujemy tak samo:
            # kwadrat o boku = szerokosc/wysokosc, od gory
            w, h = im.size
            side = min(w, h)
            im = im.crop((max(0, (w - side) // 2), 0, max(0, (w - side) // 2) + side, side))
            im = im.resize((SIZE, SIZE), Image.LANCZOS)
            im.save(dst, "WEBP", quality=82, method=6)
        made += 1
        total_in += os.path.getsize(src)
        total_out += os.path.getsize(dst)
    print("Miniaturki: %d wygenerowanych, %d aktualnych (pominieto)." % (made, skipped))
    if made:
        print("Rozmiar: %.1f MB oryginalow -> %.0f KB miniaturek."
              % (total_in / 1048576, total_out / 1024))


if __name__ == "__main__":
    main()
