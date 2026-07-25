# -*- coding: utf-8 -*-
"""
check_parity.py - bramka zgodnosci punktacji JS <-> Python.

Liczy sume punktow KAZDEGO gracza dwa razy:
  1. node + public/scoring.js (silnik strony),
  2. tools/scoring_weights.py (parser wag uzywany przez skrypty).
Kazda roznica > 0.001 pkt = exit 1. To chroni przed cichym rozjazdem
(np. regex w scoring_weights.py przestaje pasowac po refaktorze scoring.js).

Uruchom: python tools/check_parity.py   (wymaga node w PATH)
"""
import json
import os
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from scoring_weights import score_player, WEIGHTS, LEAGUE_MULT, TROPHY_KEYS  # noqa: E402

PLAYERS = os.path.join(ROOT, "public", "data", "players.json")

NODE_SNIPPET = (
    'const S = require(process.argv[1]);'
    'const d = JSON.parse(require("fs").readFileSync(process.argv[2], "utf8"));'
    'const out = {};'
    'for (const p of d.players) out[p.name] = S.scorePlayer(p).total;'
    'process.stdout.write(JSON.stringify(out));'
)


def main():
    # sanity: parser faktycznie wyciagnal wagi (raise w scoring_weights juz to gwarantuje,
    # ale sprawdzamy tez sensownosc wartosci)
    assert WEIGHTS["league"] > 0 and len(LEAGUE_MULT) >= 5 and len(TROPHY_KEYS) >= 10

    js = subprocess.run(
        ["node", "-e", NODE_SNIPPET, os.path.join(ROOT, "public", "scoring.js"), PLAYERS],
        capture_output=True, text=True, encoding="utf-8")
    if js.returncode != 0:
        print("Blad node:", js.stderr)
        sys.exit(1)
    js_totals = json.loads(js.stdout)

    data = json.load(open(PLAYERS, encoding="utf-8"))
    bad = []
    for p in data["players"]:
        py = score_player(p)
        jsv = js_totals.get(p["name"])
        if jsv is None or abs(py - jsv) > 0.001:
            bad.append((p["name"], jsv, py))

    if bad:
        print("ROZJAZD JS vs Python u %d graczy:" % len(bad))
        for name, jsv, py in bad[:20]:
            print("  %-28s js=%s  py=%s" % (name, jsv, py))
        sys.exit(1)
    print("Parity OK: %d graczy, punktacja JS == Python (tolerancja 0.001)." % len(data["players"]))


if __name__ == "__main__":
    main()
