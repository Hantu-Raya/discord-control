"""Pacing: full speed in short bursts, slower only for many requests of one kind, and exact obedience when Discord says wait.

Discord counts each kind of request on its own and does not publish the numbers. Sunbird does not pass its counters on,
so the bursts below are careful guesses. The answer 429 is the only sure sign, and it is remembered for the next command."""
import collections
import random
import re
import threading
import time

import state

# (kind, how many, in how many seconds). First match wins.
# Publicly known: 5 messages in 5 s per chat, 4 reactions in 1 s, 10 member changes in 10 s. These stay below that.
BURSTS = [(r"/messages/search", 2, 4), (r"POST /channels/\d+/messages$", 4, 6), (r"/reactions", 3, 2), (r"/(members|bans)/", 4, 6), (r"GET ", 6, 4), (r"", 4, 4)]
WPM, LONGEST = (35, 60), 60  # typing speed, and the most seconds one message is typed
SHORT = 15  # seconds this tool waits by itself, longer is for the user to know
_lock, _last, _slow, _blocked, _hits = threading.Lock(), collections.defaultdict(collections.deque), {}, None, 0


class Stop(Exception):
    pass


def kind(method, path):
    """Discord counts per chat or server, so the first id stays and all later ones are the same."""
    parts, seen = path.split("?")[0].strip("/").split("/"), 0
    for i, p in enumerate(parts):
        if re.fullmatch(r"\d{15,21}", p):
            seen += 1
            parts[i] = p if seen == 1 else "ID"
        elif i and parts[i - 1] == "reactions":
            parts[i] = "EMOJI"
    return f"{method} /" + "/".join(parts)


def _stop(left):
    raise Stop(f"NOT DONE. Discord asked for a pause of {left:.0f} more seconds. Stop, tell the user, and do not try before {time.strftime('%H:%M:%S', time.localtime(time.time() + left))}.")


def before(k):
    """Waits only when this kind of request was just used a lot, or when Discord asked for it."""
    global _blocked
    if _blocked is None:
        _blocked = {a: b for a, b in (state._load("pace.json") or {}).items() if isinstance(b, (int, float))}
    left = max(_blocked.get(k, 0), _blocked.get("all", 0)) - time.time()
    if left > SHORT:
        _stop(left)
    if left > 0:
        time.sleep(left)
    many, span = next((n, s) for p, n, s in BURSTS if re.search(p, k))
    span *= _slow.get(k, 1)
    with _lock:
        q, now = _last[k], time.monotonic()
        while q and q[0] <= now - span:
            q.popleft()
        at = now if len(q) < many else max(now, q[-many] + span)
        q.append(at)
    if at > now:
        time.sleep(at - now)


def typing(text, show):
    """Take as long as a person needs to type this, while the chat shows "typing...". A word counts as 5 characters.

    show: tells Discord that the user is typing. Discord shows it for about 10 seconds, so it is repeated."""
    typed = re.sub(r"https?://\S+", "", text)  # links are pasted
    if not typed.strip():
        time.sleep(random.uniform(2, 4))  # picking a GIF or a file
        return
    left = min(LONGEST, len(typed) / 5 / random.uniform(*WPM) * 60)
    while left > 0:
        show()
        step = min(8, left)
        time.sleep(step)
        left -= step


def limited(k, data, tries):
    """Discord said 429, so the request was not carried out. Wait exactly as long as asked, once, then go slower."""
    global _hits
    data = data if isinstance(data, dict) else {}
    left = float(data.get("retry_after") or 5) + random.uniform(0.2, 0.6)
    where = "all" if data.get("global") else k
    _hits += 1
    _slow[k] = _slow.get(k, 1) * 2
    until = time.time() + left
    (_blocked if _blocked is not None else {})[where] = until

    def note(d):
        for old in [a for a, b in d.items() if b <= time.time()]:
            del d[old]
        d[where] = until
    state.edit_file("pace.json", note)
    if left > SHORT or where == "all" or tries or _hits > 3:
        _stop(left)
    time.sleep(left)
