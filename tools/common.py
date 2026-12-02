# -*- coding: utf-8 -*-
"""
common.py - wspolne helpery dla skryptow w tools/.

Jedno miejsce dla:
  - sciezek repo (ROOT, PLAYERS_PATH - dziala tez z innych CWD i w git worktree),
  - norm() i slug() z prawidlowa obsluga 'ł'/'Ł' (nie rozkladaja sie w NFKD),
  - bezpiecznego odczytu i atomowego zapisu JSON (tempfile + os.replace).
"""
import json
import os
import re
import tempfile
import unicodedata

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PLAYERS_PATH = os.path.join(ROOT, "public", "data", "players.json")
UA = "najlepsi-pilkarze/1.0 (hobbystyczny ranking; https://najlepsipilkarze.tomaszkwietniewski.pl)"


def norm(s):
    """Normalizacja do porownan nazw: bez diakrytykow, casefold, ł->l."""
    s = str(s).replace("\u0142", "l").replace("\u0141", "L")
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().casefold().strip()


def slug(name):
    """Bezpieczny slug plikowy (ASCII, male litery, myslniki), z obsluga ł->l."""
    s = str(name).replace("\u0142", "l").replace("\u0141", "L")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_json(path, data, indent=1):
    """Atomowy zapis JSON (plik tymczasowy w tym samym katalogu + os.replace)."""
    abs_path = os.path.abspath(path)
    parent = os.path.dirname(abs_path)
    os.makedirs(parent, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(prefix=".tmp-", suffix=".json", dir=parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            json.dump(data, f, ensure_ascii=False, indent=indent)
        os.replace(tmp_path, abs_path)
    except Exception:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise


def load_players(path=None):
    return load_json(path or PLAYERS_PATH)


def save_players(data, path=None):
    save_json(path or PLAYERS_PATH, data, indent=1)
