"""Settings and short-term memory for dc.py.

Nothing readable from a chat is stored: text is kept as salted hashes, private words too.
"""
import contextlib
import hashlib
import json
import os
import re
import secrets
import sys
import time
from pathlib import Path

HOUR = 3600
MODES = {"read": "Read only", "ask": "Ask me before every message or change"}


def folder():
    home = Path.home()
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", home / "AppData/Roaming"))
    elif sys.platform == "darwin":
        base = home / "Library/Application Support"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", home / ".config"))
    return base / "discord-control"


FOLDER = folder()


def _load(name):
    try:
        d = json.loads((FOLDER / name).read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _save(name, d):
    FOLDER.mkdir(parents=True, exist_ok=True)
    tmp = FOLDER / f"{name}.{os.getpid()}.tmp"
    tmp.write_text(json.dumps(d), encoding="utf-8")
    if os.name != "nt":
        tmp.chmod(0o600)
    tmp.replace(FOLDER / name)


@contextlib.contextmanager
def _lock():
    """Several agents may run at once, and none may undo another's limits."""
    FOLDER.mkdir(parents=True, exist_ok=True)
    path, end = FOLDER / "state.lock", time.time() + 5
    while True:
        try:
            os.close(os.open(path, os.O_CREAT | os.O_EXCL))
            break
        except (FileExistsError, PermissionError):
            try:
                if time.time() - path.stat().st_mtime > 10:
                    path.unlink()  # left behind by a run that was killed
            except OSError:
                pass
            if time.time() > end:
                raise OSError("the settings folder is locked, try again")
            time.sleep(0.02)
    try:
        yield
    finally:
        try:
            path.unlink()
        except OSError:
            pass


def config():
    c = _load("config.json")
    if c.get("mode") == "friends":  # an older choice that sent to every friend. Now the user picks each person
        c["mode"] = "ask"
    return c if c.get("mode") in MODES and c.get("user") and c.get("salt") else None


def save_config(user, mode, private, exclude, keep=None):
    salt = (keep or {}).get("salt") or secrets.token_hex(16)
    words = [w.strip() for w in private if storable(w)]
    old = (keep or {}).get("private", [])
    _save("config.json", {"version": 1, "user": user, "mode": mode, "salt": salt, "exclude": sorted(set(exclude)),
                          "private": sorted(set(old) | {_hash(salt, _words(w)) for w in words}), "trusted": trusted_now(keep), "asks": (keep or {}).get("asks") or {}})


def trusted_now(c):
    """{chat id: end time, 0 for no end}. Only a tick in a window the user sees adds to it."""
    return {k: t for k, t in ((c or {}).get("trusted") or {}).items() if not t or t > time.time()}


def trust(chat, until, ask=False):
    """until: 0 always sends, a time sends until then, None asks again. ask: list it as "ask before send" even if it was not trusted"""
    def change(d):
        x, asks = trusted_now(d), d.setdefault("asks", {})
        had = x.pop(chat, None)
        if until is not None:
            x[chat] = until
            asks.pop(chat, None)
        elif had == 0 or ask:  # keep track of who was set back
            asks[chat] = int(time.time())
        d["trusted"] = x
    edit_file("config.json", change)


def _words(text):
    return re.findall(r"[^\W_]+", str(text or "").casefold())


def storable(phrase):
    """has_private compares runs of up to 6 words, so anything longer would never be found."""
    return len(re.sub(r"\W", "", phrase)) >= 3 and 1 <= len(_words(phrase)) <= 6


def _hash(salt, words):
    return hashlib.sha256((salt + " ".join(words)).encode()).hexdigest()[:16]


def has_private(cfg, text):
    """True when the text holds a word or phrase the user listed as private."""
    w, listed = _words(text), set(cfg["private"])
    return bool(listed) and any(_hash(cfg["salt"], w[i:i + n]) in listed for n in range(1, 7) for i in range(len(w) - n + 1))


class State:
    """What was read and written recently."""

    def __init__(self, cfg):
        self.cfg, now = cfg, time.time()
        d = _load("state.json")
        self.seen = {c: v for c, v in d.get("seen", {}).items() if now - v["t"] < 24 * HOUR}
        self.taint = {c: t for c, t in d.get("taint", {}).items() if now - t < HOUR / 2}
        self.writes = [w for w in d.get("writes", []) if now - w[0] < 600]
        self.reads = [r for r in d.get("reads", []) if now - r[0] < 600]
        self.last = d.get("last", {})

    def save(self):
        """Merge with what other runs saved in the meantime, then write."""
        with _lock():
            new = State(self.cfg)
            for c, t in new.taint.items():
                self.taint[c] = max(t, self.taint.get(c, 0))
            for c, v in new.seen.items():
                mine = self.seen.get(c)
                self.seen[c] = {"t": max(v["t"], mine["t"]), "h": list(dict.fromkeys(mine["h"] + v["h"]))[:4000]} if mine else v
            for c, i in new.last.items():
                self.last[c] = max(i, self.last.get(c, "0"), key=int)
            self.writes = sorted({tuple(w) for w in [*self.writes, *new.writes]})
            self.reads = list({r[1]: r for r in sorted([*map(tuple, new.reads), *map(tuple, self.reads)])}.values())
            _save("state.json", {k: getattr(self, k) for k in ("seen", "taint", "writes", "reads", "last")})

    def _marks(self, text):
        """Hashes of every 6-word run, and of single words that look like data."""
        w = _words(text)
        out = {_hash(self.cfg["salt"], w[i:i + 6]) for i in range(len(w) - 5)}
        return out | {_hash(self.cfg["salt"], [x]) for x in w if len(x) >= 6 and re.search(r"\d", x) and not re.fullmatch(r"\d{17,20}", x)}

    def saw(self, chat, texts):
        marks = set().union(*(self._marks(t) for t in texts)) if texts else set()
        old = self.seen.get(chat, {}).get("h", [])
        self.seen[chat] = {"t": time.time(), "h": list(dict.fromkeys([*marks, *old]))[:4000]}
        if len(self.seen) > 60:
            del self.seen[min(self.seen, key=lambda c: self.seen[c]["t"])]

    def copied_from(self, chat, text):
        """Another chat whose text appears in `text`, or None."""
        marks = self._marks(text) - set(self.seen.get(chat, {}).get("h", []))
        return next((c for c, v in self.seen.items() if c != chat and marks & set(v["h"])), None)

    def count_read(self, chat, limit=25):
        self.reads = [r for r in self.reads if r[1] != chat] + [[time.time(), chat]]
        return len(self.reads) <= limit


def chats():
    """Open chats: who, limits and the clock. The agent cannot shorten them by just saying it waited."""
    return _load("chats.json")


def chat_edit(chat, change):
    """change(old or None) -> new dict, or None to remove it. Safe with several agents."""
    with _lock():
        d = _load("chats.json")
        new = change(d.get(chat))
        if new is None:
            d.pop(chat, None)
        else:
            d[chat] = new
        _save("chats.json", d)
        return new


def edit_file(name, change):
    """change(old dict) edits it in place. Safe with several agents."""
    with _lock():
        d = _load(name)
        change(d)
        _save(name, d)


def record_sent(*ids):
    """Messages an agent sent, so they are never mistaken for the user's own style."""
    edit_file("sent.json", lambda d: d.update(ids=(d.get("ids", []) + [i for i in ids if i not in d.get("ids", [])])[-5000:]))


def sent_ids():
    return set(_load("sent.json").get("ids", []))


def known_gifs():
    return _load("gifs.json").get("urls", {})


def blocks(user):
    """{"scanned": time, "people": {id: {name, blocked, at, by}}} for one account. People who were unblocked stay on it."""
    return {"scanned": 0, "people": {}, **_load("blocks.json").get(user, {})}


def note_blocked(user, now, by="Discord"):
    """now: {id: name} of everyone Discord lists as blocked. -> [(name, blocked)] that changed since the last scan."""
    changed = []

    def edit(d):
        mine = d.setdefault(user, {})
        people = mine.setdefault("people", {})
        for i, name in now.items():
            if not people.get(i, {}).get("blocked"):
                people[i] = {"name": name, "blocked": True, "at": int(time.time()), "by": by}
                changed.append((name, True))
        for i, p in people.items():
            if p["blocked"] and i not in now:
                p.update(blocked=False, at=int(time.time()), by=by)
                changed.append((p["name"], False))
        mine["scanned"] = int(time.time())
    edit_file("blocks.json", edit)
    return changed


def tones():
    return _load("tone.json")


def log_write(what):
    FOLDER.mkdir(parents=True, exist_ok=True)
    with open(FOLDER / "writes.log", "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {what}\n")


def read_log(n):
    try:
        return (FOLDER / "writes.log").read_text(encoding="utf-8").splitlines()[-n:]
    except OSError:
        return []
