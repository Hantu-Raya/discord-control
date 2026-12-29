"""A small meme dictionary, so an agent understands what people mean and which GIF fits.

references/memes.json is read by this file only. An agent sees a few lines of it, never the whole file."""
import collections
import functools
import json
import re
from pathlib import Path

FILE = Path(__file__).resolve().parent.parent / "references" / "memes.json"
TONE = {"edgy": "edgy: only with people who joke like that", "avoid": "avoid: understand it, never send it"}


def plain(text):
    return " ".join(re.findall(r"[^\W_]+", (text or "").casefold().replace("'", "").replace("\u2019", "")))


@functools.lru_cache(maxsize=None)
def book():
    try:
        d = json.loads(FILE.read_text(encoding="utf-8"))
        return d["memes"], frozenset(d.get("ordinary", ()))
    except (OSError, ValueError, KeyError):
        return [], frozenset()


def load():
    return book()[0]


@functools.lru_cache(maxsize=None)
def phrases():
    """{phrase: meme}. Only phrases that are not normal talk: two or more words, or one long word few entries use."""
    common = collections.Counter(w for m in load() for w in set(plain(m["means"] + " " + m["use"]).split()))
    out = {}
    for m in load():
        for p in [*re.split(r" / |\(|\)", m["name"]), *m["say"]]:
            p = plain(p)
            if " " in p or (len(p) >= 7 and p.isalpha() and not common[p]):
                out.setdefault(p, m)
    return out


def inside(text, most=3, talk=True):
    """The memes a text mentions, the longest phrase first. talk: skip short phrases like "sad dog", people also say them normally."""
    t, found = f" {plain(text)} ", []
    for p in sorted((p for p in phrases() if f" {p} " in t and (not talk or (p not in book()[1] and (len(p) >= 9 or " " not in p)))), key=len, reverse=True):
        if phrases()[p] not in found:
            found.append(phrases()[p])
    return found[:most]


def find(words, most=5):
    """The memes that fit some words: a name, or a moment such as "lost again"."""
    want, rows = set(plain(words).split()), []
    for m in load():
        name, about = set(plain(m["name"] + " " + " ".join(m["say"])).split()), set(plain(m["use"] + " " + m["means"] + " " + " ".join(m["moods"])).split())
        score = 3 * len(want & name) + len(want & about) + 6 * any(plain(x) == plain(words) for x in [m["name"], *m["say"]])
        if score:
            rows.append((score / (len(want) or 1), m))
    return [m for _, m in sorted(rows, key=lambda r: -r[0])[:most]]


def line(m, long=True):
    return f"{m['name']} ({m['year']}): {m['means']}" + (f" Use: {m['use']}. Mood: {', '.join(m['moods'])}." if long else "") + (f" [{TONE[m['tone']]}]" if m["tone"] in TONE else "")
