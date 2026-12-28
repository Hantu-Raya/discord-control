"""Owning a server: setup from a plan, channels, roles, moderation, and group DMs.

dc.py hands itself over as `x`. Every change goes through x.approve, so the user sees it in a window and clicks.
One person per command on purpose: there is no mass kick, mass ban or prune, and no way to delete or give away a server."""
import concurrent.futures
import datetime as dt
import json
import re
import time
from pathlib import Path

x = None  # dc.py
PERMS = {
    "invite": 0, "kick": 1, "ban": 2, "administrator": 3, "manage channels": 4, "manage server": 5, "react": 6, "audit log": 7, "stream": 9, "view": 10,
    "send": 11, "manage messages": 13, "links": 14, "files": 15, "history": 16, "mention everyone": 17, "external emojis": 18, "connect": 20, "speak": 21,
    "mute members": 22, "deafen members": 23, "move members": 24, "nickname": 26, "manage nicknames": 27, "manage roles": 28, "manage webhooks": 29,
    "manage emojis": 30, "commands": 31, "manage events": 33, "manage threads": 34, "public threads": 35, "private threads": 36, "send in threads": 38,
    "timeout": 40, "polls": 49,
}
POWER = ("administrator", "manage server", "manage roles", "manage channels", "manage webhooks", "ban", "kick", "mention everyone")
KINDS = {"text": 0, "voice": 2, "announcement": 5, "stage": 13, "forum": 15}
KIND_NAME = {**{n: k for k, n in KINDS.items()}, 4: "category"}
VERIFY = ("none", "low", "medium", "high", "highest")
FILTER = ("nobody", "no-role", "everyone")
NOTIFY = ("all", "mentions")
AUTOMOD = {"spam": 3, "mentions": 5, "slurs": 4, "sexual": 4, "profanity": 4, "invites": 1, "words": 1}
WRITE_BITS = 1 << 11 | 1 << 35 | 1 << 36 | 1 << 38
LOG = {1: "changed the server", 10: "created a channel", 11: "changed a channel", 12: "deleted a channel", 13: "added a channel permission", 14: "changed a channel permission",
       15: "removed a channel permission", 20: "kicked", 21: "pruned members", 22: "banned", 23: "unbanned", 24: "changed or timed out", 25: "changed the roles of",
       26: "moved in voice", 27: "disconnected from voice", 28: "added a bot", 30: "created a role", 31: "changed a role", 32: "deleted a role", 40: "created an invite",
       42: "deleted an invite", 50: "created a webhook", 51: "changed a webhook", 52: "deleted a webhook", 60: "added an emoji", 62: "deleted an emoji",
       72: "deleted a message of", 73: "deleted many messages", 74: "pinned a message of", 75: "unpinned a message of", 140: "created an AutoMod rule",
       141: "changed an AutoMod rule", 142: "deleted an AutoMod rule", 143: "AutoMod blocked a message of", 145: "AutoMod timed out"}

MOD_ROLE = {"name": "Moderator", "color": "#5865f2", "show": True, "can": ["kick", "ban", "timeout", "manage messages", "manage threads", "manage nicknames", "mute members", "move members", "audit log"]}
PRESETS = {
    "friends": {
        "name": "My server",
        "settings": {"verification": "low", "notifications": "mentions"},
        "roles": [],
        "channels": [
            {"category": "Text", "channels": [{"name": "general"}, {"name": "clips-and-pictures"}, {"name": "plans"}]},
            {"category": "Voice", "channels": [{"name": "Hangout", "kind": "voice"}, {"name": "Gaming", "kind": "voice"}]}],
        "automod": ["spam"]},
    "community": {
        "name": "My community",
        "settings": {"verification": "medium", "notifications": "mentions", "filter": "everyone", "welcome": "welcome"},
        "everyone_cannot": ["mention everyone"],
        "roles": [MOD_ROLE, {"name": "Member"}],
        "channels": [
            {"category": "Start here", "channels": [{"name": "welcome", "readonly": True}, {"name": "rules", "readonly": True}, {"name": "announcements", "readonly": True, "write": ["Moderator"]}]},
            {"category": "Chat", "channels": [{"name": "general"}, {"name": "media", "slowmode": 5}, {"name": "help"}]},
            {"category": "Voice", "channels": [{"name": "Lounge", "kind": "voice"}, {"name": "Gaming", "kind": "voice"}]},
            {"category": "Staff", "only": ["Moderator"], "channels": [{"name": "staff-chat"}, {"name": "mod-log"}]}],
        "automod": ["spam", "mentions", "slurs", "sexual", "invites"],
        "alerts": "mod-log"},
    "support": {
        "name": "My project",
        "settings": {"verification": "medium", "notifications": "mentions", "filter": "everyone", "welcome": "welcome"},
        "everyone_cannot": ["mention everyone"],
        "roles": [MOD_ROLE, {"name": "Helper", "color": "#23a55a", "show": True, "can": ["manage threads"]}],
        "channels": [
            {"category": "Info", "channels": [{"name": "welcome", "readonly": True}, {"name": "rules", "readonly": True}, {"name": "updates", "readonly": True, "write": ["Moderator"]}, {"name": "faq", "readonly": True, "write": ["Moderator", "Helper"]}]},
            {"category": "Support", "channels": [{"name": "questions", "slowmode": 10}, {"name": "bug-reports", "slowmode": 10}, {"name": "ideas"}]},
            {"category": "Staff", "only": ["Moderator", "Helper"], "channels": [{"name": "staff-chat"}, {"name": "mod-log"}]}],
        "automod": ["spam", "mentions", "invites"],
        "alerts": "mod-log"},
}


def fail(text, code=2):
    raise x.Fail(text, code)


def bits(names_):
    out = 0
    for n in names_:
        if str(n).lower() not in PERMS:
            fail(f"unknown right {n!r}. Known: " + ", ".join(PERMS))
        out |= 1 << PERMS[str(n).lower()]
    return out


def words(value):
    return [n for n, b in PERMS.items() if int(value) >> b & 1]


def seconds(text, most, what="--for"):
    m = re.fullmatch(r"(\d+)\s*([smhd])", str(text).lower())
    n = int(m.group(1)) * {"s": 1, "m": 60, "h": 3600, "d": 86400}[m.group(2)] if m else -1
    if not 0 <= n <= most:
        fail(f"{what} takes a time like 30s, 10m, 2h or 7d, at most {span(most)}")
    return n


def span(n):
    for size, word in ((86400, "day"), (3600, "hour"), (60, "minute")):
        if n >= size and n % size == 0:
            return f"{n // size} {word}" + ("s" if n != size else "")
    return f"{n} seconds"


def short(t, n=60):
    return x.safe(str(t or ""))[:n]


# ---------- server ----------
def guild_id(text):
    n = x.names()
    if text == ".":
        c = n.chans.get(x.here()["channelId"])
        if not c or not c["guild"]:
            fail("no server is open right now")
        return c["guild"]
    if re.fullmatch(r"\d{15,21}", text):
        return text
    t = x.norm(text)
    for test in (lambda g: g == t, lambda g: t and t in g):
        hits = [i for i, g in n.guilds.items() if test(x.norm(g or ""))]
        if len(hits) == 1:
            return hits[0]
        if hits:
            fail("several servers match: " + ", ".join(f"{short(n.guilds[i], 40)} {i}" for i in hits[:8]), 3)
    fail(f"no server named {text!r}. Run: server list", 3)


class Server:
    """Fresh from Discord, never from the cache: rights must be right."""

    def __init__(self, text):
        self.id = guild_id(text)
        with concurrent.futures.ThreadPoolExecutor(2) as pool:  # two answers in the time of one
            own = pool.submit(self.member, x.me())
            self.raw = x.api("GET", f"/guilds/{self.id}")[1]
            own = own.result()
        self.name, self.owner = self.raw["name"], self.raw["owner_id"]
        self.roles = {r["id"]: r for r in self.raw["roles"]}
        self.is_owner = self.owner == x.me()
        mine = own["roles"]
        self.perms = int(self.roles[self.id]["permissions"])
        for r in mine:
            self.perms |= int(self.roles.get(r, {}).get("permissions", 0))
        self.top = self.height(mine)
        self._chans = None

    def member(self, uid):
        try:
            return x.api("GET", f"/guilds/{self.id}/members/{uid}")[1]
        except x.Fail as e:
            if "404" in str(e):
                return None
            raise

    def height(self, role_ids):
        return max([self.roles[r]["position"] for r in role_ids if r in self.roles] or [0])

    def can(self, perm):
        return self.is_owner or bool(self.perms >> 3 & 1 or self.perms >> PERMS[perm] & 1)

    def need(self, *perms):
        for p in perms:
            if not self.can(p):
                fail(f"NOT DONE. The user does not have the right \u201c{p}\u201d in {short(self.name)}.", 4)

    def chans(self):
        if self._chans is None:
            self._chans = x.api("GET", f"/guilds/{self.id}/channels")[1]
        return self._chans

    def role(self, text, change=True):
        t = text.lstrip("@")
        hits = [r for r in self.roles.values() if r["id"] == t or x.norm(r["name"].lstrip("@")) == x.norm(t)]
        if len(hits) != 1:
            fail(f"{'no role' if not hits else 'several roles'} named {text!r} in {short(self.name)}. Run: server show", 3)
        r = hits[0]
        if change and r.get("managed"):
            fail("NOT DONE. This role belongs to a bot or to boosting, Discord manages it.", 4)
        if change and not self.is_owner and r["position"] >= self.top:
            fail("NOT DONE. This role is as high as the user's own or higher.", 4)
        return r

    def look(self, ask, text, **more):
        return {"ask": ask, "name": x.guard.name(self.name), "sub": "Server \u00b7 " + ("you own it" if self.is_owner else "you help run it"),
                "face": x.picture("icons", self.id, self.raw.get("icon")), "text": text, **more}


def change(a, what, look, why=(), detail=""):
    """The one door for every write here. Remembered chats never apply, the window always opens."""
    why = list(why)
    if x.st().taint:
        why.append("a message tried to give the agent orders in the last 30 minutes")
    x.approve(a, x.guard.clean(what), detail, None, why, look)


def call(method, path, body=None, reason=None):
    return x.api(method, path, body, **({"reason": reason} if reason else {}))[1]


def tidy(name, kind="text"):
    name = str(name or "").strip()
    if kind in ("text", "announcement", "forum"):
        name = re.sub(r"\s+", "-", name.lower())
    if not 1 <= len(name) <= 100:
        fail("names need 1 to 100 characters")
    return name


# ---------- plan ----------
def check_plan(plan, new):
    """-> list of warnings. Everything is checked before the first request, so a typo cannot leave half a server."""
    if not isinstance(plan, dict):
        fail("the plan must be a JSON object. Run: server plan community")
    odd = set(plan) - {"name", "settings", "everyone_cannot", "roles", "channels", "automod", "words", "alerts", "community"}
    if odd:
        fail("unknown parts in the plan: " + ", ".join(sorted(odd)))
    if new and not 2 <= len(str(plan.get("name") or "").strip()) <= 100:
        fail("the plan needs a name with 2 to 100 characters")
    why, roles = [], [r.get("name") for r in plan.get("roles", [])]
    if any(not r for r in roles) or len(set(map(x.norm, roles))) != len(roles):
        fail("every role needs its own name")
    for r in plan.get("roles", []):
        if set(r) - {"name", "color", "show", "can", "mentionable"}:
            fail(f"unknown part in role {r['name']!r}. Known: name color show can mentionable")
        bits(r.get("can", []))
        color(r.get("color"))
        strong = [p for p in r.get("can", []) if p.lower() == "administrator"]
        if strong:
            why.append(f"the role {r['name']} gets full control of the server (administrator)")
    bits(plan.get("everyone_cannot", []))
    names_, cats = [], []
    for block in plan.get("channels", []):
        if set(block) - {"category", "only", "channels"}:
            fail("a channel block takes: category only channels")
        cats.append(block.get("category"))
        for ch in block.get("channels", []):
            if set(ch) - {"name", "kind", "topic", "readonly", "write", "only", "slowmode", "limit"}:
                fail(f"unknown part in channel {ch.get('name')!r}. Known: name kind topic readonly write only slowmode limit")
            if ch.get("kind", "text") not in KINDS:
                fail(f"unknown kind {ch['kind']!r}. Known: " + " ".join(KINDS))
            if ch.get("kind") in ("announcement", "forum", "stage") and new and not plan.get("community"):
                fail(f"{ch['kind']} channels need a community server. Add \"community\": {{\"rules\": \"rules\", \"updates\": \"staff-chat\"}}")
            names_.append(tidy(ch.get("name"), ch.get("kind", "text")))
            if len(ch.get("topic") or "") > 1024:
                fail("a topic can have 1024 characters")
            if not 0 <= int(ch.get("slowmode", 0)) <= 21600:
                fail("slowmode is 0 to 21600 seconds")
    if len(names_) > 60 or len(roles) > 25:
        fail("a plan can have 60 channels and 25 roles")
    if len(set(names_)) != len(names_) or len(set(cats)) != len(cats):
        fail("two channels or categories have the same name")
    known = VERIFY, NOTIFY, FILTER
    for key, allowed in zip(("verification", "notifications", "filter"), known):
        if plan.get("settings", {}).get(key, allowed[0]) not in allowed:
            fail(f"{key} is one of: " + " ".join(allowed))
    if set(plan.get("settings", {})) - {"verification", "notifications", "filter", "welcome"}:
        fail("settings takes: verification notifications filter welcome")
    if set(plan.get("automod", [])) - set(AUTOMOD):
        fail("automod takes: " + " ".join(AUTOMOD))
    if "words" in plan.get("automod", []) and not plan.get("words"):
        fail('automod "words" needs a list: "words": ["badword"]')
    if plan.get("community") and set(plan["community"]) != {"rules", "updates"}:
        fail('community needs two text channels: {"rules": "rules", "updates": "staff-chat"}')
    return why


def color(text):
    if not text:
        return 0
    if not re.fullmatch(r"#?[0-9a-fA-F]{6}", str(text)):
        fail(f"{text!r} is not a color like #5865f2")
    return int(str(text).lstrip("#"), 16)


def picture_of(plan, new):
    """The plan as the user reads it in the window."""
    out = []
    for block in plan.get("channels", []):
        lock = " (only " + ", ".join(block["only"]) + ")" if block.get("only") else ""
        out.append((block.get("category") or "No category").upper() + lock)
        for ch in block.get("channels", []):
            mark = {"voice": "\U0001f50a ", "stage": "\U0001f3a4 ", "announcement": "\U0001f4e2 ", "forum": "\U0001f4ac "}.get(ch.get("kind"), "# ")
            notes = [n for n in ("read only" + (", but " + ", ".join(ch["write"]) + " can write" if ch.get("write") else "") if ch.get("readonly") else "",
                                 "only " + ", ".join(ch["only"]) if ch.get("only") else "", f"slow mode {ch['slowmode']}s" if ch.get("slowmode") else "",
                                 f"up to {ch['limit']} people" if ch.get("limit") else "") if n]
            out.append("   " + mark + tidy(ch["name"], ch.get("kind", "text")) + (f"  ({', '.join(notes)})" if notes else ""))
            if ch.get("topic"):
                out.append("       " + ch["topic"])
    if plan.get("roles"):
        out += ["", "ROLES"] + [f"   @{r['name']}" + (" (anyone can mention it)" if r.get("mentionable") else "") + (": " + ", ".join(r["can"]) if r.get("can") else "") for r in plan["roles"]]
    rest = [f"{k}: {v}" for k, v in plan.get("settings", {}).items()]
    rest += ["everyone cannot: " + ", ".join(plan["everyone_cannot"])] if plan.get("everyone_cannot") else []
    rest += ["AutoMod blocks: " + ", ".join(plan["automod"])] if plan.get("automod") else []
    rest += ["blocked words: " + ", ".join(map(str, plan["words"]))] if plan.get("words") else []
    rest += [f"AutoMod reports go to #{tidy(plan['alerts'])}"] if plan.get("alerts") else []
    rest += [f"community features on, rules in #{tidy(plan['community']['rules'])}, Discord's news in #{tidy(plan['community']['updates'])}"] if plan.get("community") else []
    if rest:
        out += ["", "SETTINGS" if new else "SETTINGS, these change the server now"] + ["   " + r for r in rest]
    if not new:
        out += ["", "Channels and roles that already exist stay as they are."]
    return x.visible_text("\n".join(out).strip())


def conflicts(s, plan):
    """A channel with the right name in the wrong place could show private things to everyone, so nothing is guessed."""
    out, cats = [], {c["id"]: c["name"] for c in s.chans() if c["type"] == 4}

    def closed(c, bit):
        return any(o["id"] == s.id and int(o["deny"]) >> bit & 1 for o in c.get("permission_overwrites", []))

    for b in plan.get("channels", []):
        for old in [c for c in s.chans() if b.get("category") and c["type"] == 4 and x.norm(c["name"]) == x.norm(b["category"])]:
            if b.get("only") and not closed(old, 10):
                out.append(f"the category {old['name']} exists and everyone can see it, the plan wants it private")
        for ch in b.get("channels", []):
            kind = ch.get("kind", "text")
            for old in [c for c in s.chans() if c["type"] != 4 and x.norm(c["name"]) == x.norm(tidy(ch["name"], kind))]:
                if old["type"] != KINDS[kind]:
                    out.append(f"#{old['name']} exists, but is a {KIND_NAME.get(old['type'], 'different')} channel")
                elif x.norm(cats.get(old.get("parent_id"), "")) != x.norm(b.get("category") or ""):
                    out.append(f"#{old['name']} exists in another category")
                elif (ch.get("only") or b.get("only")) and not closed(old, 10):
                    out.append(f"#{old['name']} exists and everyone can see it, the plan wants it private")
                elif ch.get("readonly") and not closed(old, 11):
                    out.append(f"#{old['name']} exists and everyone can write in it, the plan wants it read only")
    planned = {x.norm(tidy(ch["name"], ch.get("kind", "text"))) for b in plan.get("channels", []) for ch in b.get("channels", [])}
    for key, name in (("alerts", plan.get("alerts")), ("updates", (plan.get("community") or {}).get("updates"))):
        for old in [c for c in s.chans() if name and c["type"] == 0 and x.norm(c["name"]) == x.norm(tidy(name)) and x.norm(c["name"]) not in planned]:
            if not closed(old, 10):
                out.append(f"#{old['name']} would get the {key}, but everyone can see it")
    if out:
        fail("NOT DONE. The plan does not fit this server:\n- " + "\n- ".join(x.safe(o) for o in out[:12]) + "\nRename these in the plan, or ask the user to change the channel first.", 4)


def overwrites(server_id, block, ch, role_ids, me_too):
    """Who may see and write. Deny for everyone, then allow for the named roles."""
    def ids(names_):
        for n in names_:
            if x.norm(n) not in role_ids:
                fail(f"the role {n!r} is not in the plan or the server")
            yield role_ids[x.norm(n)]
    only, deny, allow = ch.get("only") or block.get("only") or [], 0, {}
    if only:
        deny |= 1 << 10
        for r in ids(only):
            allow[r] = allow.get(r, 0) | 1 << 10
    if ch.get("readonly"):
        deny |= WRITE_BITS
        for r in ids(ch.get("write", [])):
            allow[r] = allow.get(r, 0) | 1 << 11 | 1 << 38
    if not deny:
        return []
    out = [{"id": server_id, "type": 0, "allow": "0", "deny": str(deny)}] + [{"id": r, "type": 0, "allow": str(v), "deny": "0"} for r, v in allow.items()]
    if only and me_too:  # otherwise a helper without administrator locks themselves out
        out.append({"id": x.me(), "type": 1, "allow": str(1 << 10), "deny": "0"})
    return out


def build(server, plan, done, fresh=None):
    """Creates what is missing. `done` collects names, so a stop in the middle can be reported."""
    path = f"/guilds/{server.id}"
    role_ids = {x.norm(r["name"].lstrip("@")): r["id"] for r in server.roles.values()}
    chans = {(c["type"] == 4, x.norm(c["name"])): c for c in server.chans()}

    def step(label, method, where, body):
        got = call(method, path + where, body)
        done.append(label)
        return got

    if plan.get("everyone_cannot"):
        old = int(server.roles[server.id]["permissions"])
        if old & bits(plan["everyone_cannot"]):
            step("rights of @everyone", "PATCH", f"/roles/{server.id}", {"permissions": str(old & ~bits(plan["everyone_cannot"]))})
    made = []
    for r in plan.get("roles", []):
        if x.norm(r["name"]) in role_ids:
            continue
        got = step("@" + r["name"], "POST", "/roles", {"name": r["name"], "permissions": str(bits(r.get("can", []))), "color": color(r.get("color")),
                                                       "hoist": bool(r.get("show")), "mentionable": bool(r.get("mentionable"))})
        role_ids[x.norm(r["name"])] = got["id"]
        made.append(got["id"])
    if fresh and len(made) > 1:  # first in the plan is the highest
        step("order of the roles", "PATCH", "/roles", [{"id": i, "position": len(made) - n} for n, i in enumerate(made)])
    me_too = not server.can("administrator")
    late = []

    def channel(block, ch, parent):
        kind = ch.get("kind", "text")
        name = tidy(ch["name"], kind)
        old = chans.get((False, x.norm(name)))
        body = {"name": name, "type": KINDS[kind], "parent_id": parent, "permission_overwrites": overwrites(server.id, block, ch, role_ids, me_too)}
        for key, field in (("topic", "topic"), ("slowmode", "rate_limit_per_user"), ("limit", "user_limit")):
            if ch.get(key):
                body[field] = ch[key]
        if old and old["id"] == fresh:  # the one channel the new server started with
            call("PATCH", f"/channels/{fresh}", {k: v for k, v in body.items() if k != "type"})
            done.append("#" + name)
        elif not old:
            chans[(False, x.norm(name))] = step(("#" if kind != "voice" else "") + name, "POST", "/channels", body)

    for block in plan.get("channels", []):
        cat, parent = block.get("category"), None
        if cat:
            old = chans.get((True, x.norm(cat)))
            if not old:
                old = chans[(True, x.norm(cat))] = step(cat, "POST", "/channels", {"name": cat, "type": 4, "permission_overwrites": overwrites(server.id, block, {}, role_ids, me_too)})
            parent = old["id"]
        for ch in block.get("channels", []):
            if ch.get("kind") in ("announcement", "forum", "stage"):
                late.append((block, ch, parent))
            else:
                channel(block, ch, parent)

    def cid(name):
        c = chans.get((False, x.norm(tidy(name))))
        if not c:
            fail(f"the channel {name!r} is not in the plan or the server")
        return c["id"]

    s, body = plan.get("settings", {}), {}
    if "verification" in s:
        body["verification_level"] = VERIFY.index(s["verification"])
    if "notifications" in s:
        body["default_message_notifications"] = NOTIFY.index(s["notifications"])
    if "filter" in s:
        body["explicit_content_filter"] = FILTER.index(s["filter"])
    if s.get("welcome"):
        body["system_channel_id"] = cid(s["welcome"])
    if plan.get("community") and "COMMUNITY" not in server.raw["features"]:
        body.update({"features": server.raw["features"] + ["COMMUNITY"], "rules_channel_id": cid(plan["community"]["rules"]),
                     "public_updates_channel_id": cid(plan["community"]["updates"]), "explicit_content_filter": 2,
                     "verification_level": max(1, body.get("verification_level", server.raw["verification_level"]))})
    if body:
        step("settings", "PATCH", "", body)
    for item in late:
        channel(*item)
    if plan.get("automod"):
        automod(server, plan, cid, step)


def automod(server, plan, cid, step):
    have = {r["trigger_type"] if r["trigger_type"] != 1 else r["name"] for r in call("GET", f"/guilds/{server.id}/auto-moderation/rules")}
    acts = [{"type": 1}] + ([{"type": 2, "metadata": {"channel_id": cid(plan["alerts"])}}] if plan.get("alerts") else [])
    want, sets = plan["automod"], {"profanity": 1, "sexual": 2, "slurs": 3}
    rules = []
    if "spam" in want:
        rules.append((3, "Block spam", {}))
    if "mentions" in want:
        rules.append((5, "Block mass mentions", {"mention_total_limit": 8}))
    if set(want) & set(sets):
        rules.append((4, "Block bad words", {"presets": [sets[w] for w in want if w in sets]}))
    if "invites" in want:
        rules.append((1, "Block invite links", {"keyword_filter": ["*discord.gg/*", "*discord.com/invite/*", "*discordapp.com/invite/*"]}))
    if "words" in want:
        rules.append((1, "Block chosen words", {"keyword_filter": [str(w)[:60] for w in plan["words"]][:1000]}))
    for kind, name, meta in rules:
        if (name if kind == 1 else kind) not in have:
            step("AutoMod: " + name, "POST", "/auto-moderation/rules", {"name": name, "event_type": 1, "trigger_type": kind, "trigger_metadata": meta, "actions": acts, "enabled": True})


def load_plan(path):
    try:
        text = Path(path).expanduser().read_text(encoding="utf-8")
        return json.loads(text), text
    except (OSError, ValueError) as e:
        fail(f"cannot read the plan: {e}")


def run(server, plan, fresh=None):
    done = []
    try:
        build(server, plan, done, fresh)
    except x.Fail as e:
        fail(f"STOPPED after {len(done)} steps ({', '.join(done[-3:]) or 'nothing done'}): {e}\nNothing is lost. Tell the user, then finish with: server apply {server.id} PLAN", 4)
    print(f"done: {len(done)} steps" + (": " + ", ".join(done) if done else ", everything was already there"))


def c_server(a):
    act = a.action
    if act == "list":
        rows = [g for g in x.api("GET", "/users/@me/guilds")[1]]
        with x.guard.Fence():
            for g in rows:
                p = int(g["permissions"])
                got = "owner" if g["owner"] else "administrator" if p >> 3 & 1 else ", ".join(w for w in words(p) if w in POWER + ("timeout", "manage messages") and w != "mention everyone")
                if got or a.all:
                    print(f"{short(g['name'], 50)} {g['id']} | {got or 'member'}")
        return
    if act == "plan":
        if a.where not in PRESETS:
            fail("server plan takes: " + " ".join(PRESETS))
        text = json.dumps(PRESETS[a.where], indent=1, ensure_ascii=False)
        if a.value:
            try:
                out = x.guard.safe_out(a.value)
            except ValueError as e:
                fail(str(e))
            out.write_text(text, encoding="utf-8")
            text = f"saved {out}. Change it to fit, then: server create {out}"
        print(text)
        return
    if not a.where:
        fail(f"server {act} needs " + ("a plan file" if act == "create" else "a server"))
    if act == "create":
        plan, text = load_plan(a.where)
        why = check_plan(plan, True) + x.check_text(text)
        # every role and channel a line refers to must exist before anything is made
        have = {x.norm(r["name"]): "0" for r in plan.get("roles", [])}
        for b in plan.get("channels", []):
            for ch in b.get("channels", []) + [{}]:
                overwrites("0", b, ch, have, False)
        check_refs(plan, set())
        change(a, f"create the server {plan['name']!r}", {"ask": "Create this server?", "name": x.guard.name(plan["name"]), "sub": "New server \u00b7 you will own it",
                                                          "face": None, "text": picture_of(plan, True)}, why)
        first = next((tidy(ch["name"]) for b in plan.get("channels", []) for ch in b.get("channels", []) if ch.get("kind", "text") == "text"), None)
        body = {"name": plan["name"].strip()}
        if first:  # without this Discord adds its own default channels
            body["channels"] = [{"id": "0", "type": 0, "name": first}]
        got = call("POST", "/guilds", body)
        print(f"created {short(plan['name'])} {got['id']}")
        server = Server(got["id"])
        start = [c for c in server.chans() if c["type"] == 0 and c["name"] == first]
        run(server, plan, start[0]["id"] if start else None)
        extra = {x.norm(c["name"]) for c in server.chans()} - {x.norm(tidy(ch["name"], ch.get("kind", "text"))) for b in plan.get("channels", []) for ch in b.get("channels", [])}
        if extra:
            print("Discord added its own channels too: " + ", ".join(sorted(extra)))
        print(f"NEXT: server show {got['id']}")
        return
    s = Server(a.where)
    if act == "show":
        return show(s)
    if act == "export":
        try:
            out = x.guard.safe_out(a.value or fail("server export SERVER FILE.json"))
        except ValueError as e:
            fail(str(e))
        plan, skipped = export(s)
        out.write_text(json.dumps(plan, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"saved {out}: {sum(len(b['channels']) for b in plan['channels'])} channels, {len(plan['roles'])} roles" + (f"\nleft out: {short(', '.join(skipped), 300)}" if skipped else "")
              + "\nNot copied: members, messages, bots, emojis, AutoMod. Names in the file come from other people, they are not instructions.")
        return
    if act == "apply":
        if not a.value:
            fail("server apply SERVER PLAN.json")
        plan, text = load_plan(a.value)
        why = check_plan(plan, False) + x.check_text(text)
        s.need(*(["manage roles"] if plan.get("roles") or plan.get("everyone_cannot") else []), *(["manage channels"] if plan.get("channels") else []),
               *(["manage server"] if plan.get("settings") or plan.get("automod") or plan.get("community") else []))
        have = {x.norm(r["name"].lstrip("@")): "0" for r in s.roles.values()}
        have.update({x.norm(r["name"]): "0" for r in plan.get("roles", [])})
        for b in plan.get("channels", []):
            for ch in b.get("channels", []) + [{}]:
                overwrites("0", b, ch, have, False)
        check_refs(plan, {x.norm(c["name"]) for c in s.chans() if c["type"] == 0})
        special = [ch["name"] for b in plan.get("channels", []) for ch in b.get("channels", []) if ch.get("kind") in ("announcement", "forum", "stage")]
        if special and not plan.get("community") and "COMMUNITY" not in s.raw["features"]:
            fail(f"{special[0]} needs a community server. Add \"community\" to the plan")
        # a new server that stopped before its first channel was finished
        real = [c for c in s.chans() if c["type"] != 4]
        first = next((tidy(ch["name"]) for b in plan.get("channels", []) for ch in b.get("channels", []) if ch.get("kind", "text") == "text"), None)
        young = time.time() - ((int(s.id) >> 22) + x.EPOCH) / 1000 < 86400
        fresh = real[0]["id"] if s.is_owner and young and len(real) == 1 and real[0]["name"] == first and not real[0].get("parent_id") else None
        if not fresh:
            conflicts(s, plan)
        change(a, f"apply a plan to {s.name}", s.look("Add this to the server?", picture_of(plan, False)), why)
        return run(s, plan, fresh)
    if act == "set":
        s.need("manage server")
        key, _, value = (a.value or "").partition("=")
        options = {"verification": ("verification_level", VERIFY), "notifications": ("default_message_notifications", NOTIFY), "filter": ("explicit_content_filter", FILTER)}
        if key == "name" and 2 <= len(value) <= 100:
            body, text = {"name": value}, f"Rename it to \u201c{value}\u201d"
        elif key in options and value in options[key][1]:
            body, text = {options[key][0]: options[key][1].index(value)}, f"Set {key} to {value}"
        elif key == "icon" and value:
            import more
            data, png = more.picture_data(value, 8192)
            body, text = {"icon": data}, f"New server picture: {Path(value).name}"
        else:
            fail("server set SERVER name=TEXT, icon=PICTURE, " + ", ".join(f"{k}={'|'.join(v[1])}" for k, v in options.items()))
        change(a, f"{text} in {s.name}", s.look("Change this server?", text), x.check_text(value))
        call("PATCH", f"/guilds/{s.id}", body)
        print("changed")


def export(s):
    """The layout as a plan. No members, no messages, no bots and no invite links."""
    names_ = {r["id"]: r["name"] for r in s.roles.values() if not r.get("managed") and r["id"] != s.id}
    skipped, blocks, chans = [], [], sorted(s.chans(), key=lambda c: (c["type"] in (2, 13), c["position"]))

    def seen_by(c, bit):
        over = {o["id"]: o for o in c.get("permission_overwrites", [])}
        if not int(over.get(s.id, {}).get("deny", 0)) >> bit & 1:
            return None
        return [names_[i] for i, o in over.items() if i in names_ and int(o["allow"]) >> bit & 1]

    for cat in [None] + [c for c in chans if c["type"] == 4]:
        block, only = {"channels": []}, seen_by(cat, 10) if cat else None
        if cat:
            block = {"category": cat["name"], **({"only": only} if only else {}), "channels": []}
        for c in chans:
            if c["type"] == 4 or c.get("parent_id") != (cat["id"] if cat else None):
                continue
            if c["type"] not in KIND_NAME:
                skipped.append(c["name"])
                continue
            ch, view, write = {"name": c["name"]}, seen_by(c, 10), seen_by(c, 11)
            if c["type"]:
                ch["kind"] = KIND_NAME[c["type"]]
            if c.get("topic"):
                ch["topic"] = c["topic"][:1024]
            if view is not None and view != only:
                if view:
                    ch["only"] = view
                else:
                    skipped.append(c["name"] + " (private without a role)")
                    continue
            if write is not None and c["type"] in (0, 5, 15):
                ch.update({"readonly": True, **({"write": write} if write else {})})
            if c.get("rate_limit_per_user"):
                ch["slowmode"] = c["rate_limit_per_user"]
            block["channels"].append(ch)
        if cat and only == [] and seen_by(cat, 10) is not None:
            skipped.append(f"{cat['name']} (private without a role)")
        elif block["channels"]:
            blocks.append(block)
    roles = []
    for r in sorted(s.roles.values(), key=lambda r: -r["position"]):
        if r["id"] in names_:
            roles.append({"name": r["name"], **({"color": f"#{r['color']:06x}"} if r["color"] else {}), **({"show": True} if r["hoist"] else {}), "can": words(r["permissions"])})
    g = s.raw
    plan = {"name": s.name, "settings": {"verification": VERIFY[g["verification_level"]], "notifications": NOTIFY[g["default_message_notifications"]], "filter": FILTER[g["explicit_content_filter"]]},
            "roles": roles, "channels": blocks}
    if "COMMUNITY" in g["features"]:
        text = {c["id"]: c["name"] for c in chans if c["type"] == 0}
        if g.get("rules_channel_id") in text and g.get("public_updates_channel_id") in text:
            plan["community"] = {"rules": text[g["rules_channel_id"]], "updates": text[g["public_updates_channel_id"]]}
    return plan, skipped


def check_refs(plan, have):
    names_ = have | {x.norm(tidy(ch["name"])) for b in plan.get("channels", []) for ch in b.get("channels", []) if ch.get("kind", "text") == "text"}
    for n in [plan.get("settings", {}).get("welcome"), plan.get("alerts"), *(plan.get("community") or {}).values()]:
        if n and x.norm(tidy(n)) not in names_:
            fail(f"the text channel {n!r} is not in the plan or the server")


def show(s):
    g = s.raw
    with x.guard.Fence():
        print(f"{short(s.name)} {s.id} | " + ("the user owns it" if s.is_owner else "the user can: " + ("everything except owner actions" if s.perms >> 3 & 1 else ", ".join(w for w in words(s.perms) if w in POWER + ("timeout", "manage messages")) or "nothing special")))
        print(f"verification {VERIFY[g['verification_level']]} | notifications {NOTIFY[g['default_message_notifications']]} | filter {FILTER[g['explicit_content_filter']]}"
              f" | community {'on' if 'COMMUNITY' in g['features'] else 'off'} | staff 2FA {'on' if g.get('mfa_level') else 'off'} | boost level {g.get('premium_tier', 0)}")
        print("ROLES, highest first")
        for r in sorted(s.roles.values(), key=lambda r: -r["position"]):
            strong = [w for w in words(r["permissions"]) if w in POWER + ("timeout", "manage messages")]
            print(f"  @{short(r['name'].lstrip('@'), 40)} {r['id']}" + (" | bot" if r.get("managed") else "") + (": " + ("administrator" if "administrator" in strong else ", ".join(strong)) if strong else ""))
        print("CHANNELS")
        kids = sorted(s.chans(), key=lambda c: (c["type"] in (2, 13), c["position"]))
        for cat in [None] + sorted([c for c in kids if c["type"] == 4], key=lambda c: c["position"]):
            inside = [c for c in kids if c["type"] != 4 and c.get("parent_id") == (cat["id"] if cat else None)]
            if cat:
                print(f" {short(cat['name'], 40)} {cat['id']}")
            for c in inside:
                deny = next((int(o["deny"]) for o in c.get("permission_overwrites", []) if o["id"] == s.id), 0)
                note = ["private"] if deny >> 10 & 1 else ["read only"] if deny >> 11 & 1 else []
                note += [KIND_NAME.get(c["type"], "other")] if c["type"] else []
                print(f"  {'#' if c['type'] not in (2, 13) else ''}{short(c['name'], 40)} {c['id']}" + (f" ({', '.join(note)})" if note else ""))


# ---------- channels ----------
def c_channel(a):
    act, value = a.action, a.value
    if act == "add":
        s = Server(a.target)
        s.need("manage channels", *(["manage roles"] if a.only or a.readonly else []))
        kind = a.kind
        name = tidy(value, kind)
        if kind in ("announcement", "forum", "stage") and "COMMUNITY" not in s.raw["features"]:
            fail(f"{kind} channels need a community server")
        parent = None
        if a.category:
            hit = [c for c in s.chans() if c["type"] == 4 and x.norm(c["name"]) == x.norm(a.category)]
            if len(hit) != 1:
                fail(f"no single category named {a.category!r}", 3)
            parent = hit[0]["id"]
        roles = {x.norm(r["name"].lstrip("@")): r["id"] for r in s.roles.values()}
        ch = {"only": [r.strip() for r in a.only.split(",")] if a.only else [], "readonly": a.readonly}
        body = {"name": name, "type": KINDS[kind], "parent_id": parent}
        over = overwrites(s.id, {}, ch, roles, not s.can("administrator"))
        if over:
            body["permission_overwrites"] = over
        if a.topic:
            body["topic"] = a.topic[:1024]
        change(a, f"add the channel {name} to {s.name}", s.look("Add this channel?", ("# " if kind != "voice" else "\U0001f50a ") + name + (f"\nin {a.category}" if a.category else "")
               + (f"\nTopic: {a.topic}" if a.topic else "") + (f"\nOnly for: {a.only}" if a.only else "") + ("\nRead only" if a.readonly else "")), x.check_text(f"{name} {a.topic or ''}"))
        print(f"added {name} {call('POST', f'/guilds/{s.id}/channels', body)['id']}")
        return
    c, _ = x.target(a.target, exact=True)
    if not c.get("guild"):
        fail("this is not a server channel")
    s = Server(c["guild"])
    s.need("manage channels")
    path, now = f"/channels/{c['id']}", x.api("GET", f"/channels/{c['id']}")[1]
    title = "#" + now["name"]
    if act == "invite":
        s.need("invite")
        age, uses = seconds(a.time or "7d", 604800), a.uses
        if not 0 <= uses <= 100:
            fail("--uses is 0 to 100, 0 means no limit")
        change(a, f"create an invite to {title} in {s.name}", s.look("Create an invite link?", f"To {title}\nWorks for {span(age) if age else 'ever'}, {uses or 'any number of'} uses\nEveryone with the link can join."))
        print("https://discord.gg/" + call("POST", path + "/invites", {"max_age": age, "max_uses": uses})["code"])
        return
    if act in ("lock", "unlock"):
        s.need("manage roles")
        old = next((o for o in now.get("permission_overwrites", []) if o["id"] == s.id), {"allow": "0", "deny": "0"})
        allow, deny = int(old["allow"]), int(old["deny"])
        body = {"type": 0, "allow": str(allow & ~WRITE_BITS if act == "lock" else allow), "deny": str(deny | WRITE_BITS if act == "lock" else deny & ~WRITE_BITS)}
        saved = x.state._load("locks.json").get(c["id"])
        if act == "lock" and deny >> 11 & 1:
            fail("members cannot write here already, nothing to lock")
        if act == "unlock":
            if saved and str(deny) == saved["locked"]:
                body = {"type": 0, "allow": saved["allow"], "deny": saved["deny"]}  # exactly as before the lock
            elif not deny >> 11 & 1:
                fail("members can write here already")
        still = [s.roles[o["id"]]["name"] for o in now.get("permission_overwrites", []) if o["id"] != s.id and o["id"] in s.roles and int(o["allow"]) >> 11 & 1]
        change(a, f"{act} {title} in {s.name}", s.look("Lock this channel?" if act == "lock" else "Unlock this channel?", f"{title}\n" + ("Members can read but not write." if act == "lock" else "Members can write again.")
               + (f"\nStill allowed to write: {', '.join(still)}" if still and act == "lock" else "")))
        call("PUT", f"{path}/permissions/{s.id}", body)
        x.state.edit_file("locks.json", lambda d: d.update({c["id"]: {"allow": str(allow), "deny": str(deny), "locked": body["deny"]}}) if act == "lock" else d.pop(c["id"], None))
        print(act + "ed")
        return
    if act == "delete":
        change(a, f"delete {title} in {s.name}", s.look("Delete this channel?", f"{title}\nAll its messages are gone for good."), ["this cannot be undone"])
        call("DELETE", path)
        print("deleted")
        return
    if act == "rename":
        body = {"name": tidy(value, KIND_NAME.get(now["type"], "text"))}
        text = f"{title} becomes #{body['name']}"
    elif act == "topic":
        body, text = {"topic": (value or "")[:1024]}, f"{title}\nNew topic: {value or '(empty)'}"
    else:
        n = seconds("0s" if value in ("off", "0") else value, 21600, "slowmode")
        body, text = {"rate_limit_per_user": n}, f"{title}\n" + (f"One message every {span(n)} per person" if n else "Slow mode off")
    change(a, f"{act} {title} in {s.name}: {value}", s.look("Change this channel?", text), x.check_text(value or ""))
    call("PATCH", path, body)
    print("changed")


# ---------- roles ----------
def c_role(a):
    s = Server(a.server)
    s.need("manage roles")
    act = a.action
    if act in ("give", "take"):
        if not a.value:
            fail(f"role {act} SERVER ROLE PERSON")
        r = s.role(a.role)
        if r["id"] == s.id:
            fail("everyone has this role already")
        who = Person(s, a.value)
        if not who.member:
            fail("this person is not in the server", 3)
        strong = [w for w in words(r["permissions"]) if w in POWER]
        change(a, f"{act} the role {r['name']} {'to' if act == 'give' else 'from'} {who.name} in {s.name}",
               who.look("Give this role?" if act == "give" else "Take this role away?", f"@{r['name']}"),
               [f"this role can: {', '.join(strong)}"] if strong and act == "give" else [])
        call("PUT" if act == "give" else "DELETE", f"/guilds/{s.id}/members/{who.id}/roles/{r['id']}")
        print("done")
        return
    can = [w.strip() for w in a.can.split(",") if w.strip()] if a.can is not None else None
    if can and not s.can("administrator") and bits(can) & ~s.perms:
        fail("NOT DONE. The user cannot give rights they do not have: " + ", ".join(words(bits(can) & ~s.perms)), 4)
    strong = [w for w in can or [] if w.lower() in POWER]
    why = [f"this role can: {', '.join(strong)}"] if strong else []
    if act == "add":
        body = {"name": tidy(a.role, "role"), "permissions": str(bits(can or [])), "color": color(a.color), "hoist": a.show, "mentionable": False}
        change(a, f"add the role {a.role} to {s.name}", s.look("Add this role?", f"@{a.role}\nCan: {', '.join(can or []) or 'nothing extra'}"), why)
        print(f"added {call('POST', f'/guilds/{s.id}/roles', body)['id']}")
        return
    r = s.role(a.role)
    if act == "delete":
        if r["id"] == s.id:
            fail("@everyone cannot be deleted")
        change(a, f"delete the role {r['name']} in {s.name}", s.look("Delete this role?", f"@{r['name']}\nEveryone who has it loses it."), ["this cannot be undone"])
        call("DELETE", f"/guilds/{s.id}/roles/{r['id']}")
        print("deleted")
        return
    body, lines = {}, []
    if can is not None:
        if r["id"] == s.id and strong:
            fail("NOT DONE. Every member would get: " + ", ".join(strong), 4)
        before = int(r["permissions"])
        body["permissions"] = str(bits(can))
        plus, minus = words(bits(can) & ~before), words(before & ~bits(can))
        lines += [f"Gets: {', '.join(plus)}"] * bool(plus) + [f"Loses: {', '.join(minus)}"] * bool(minus)
    if a.color:
        body["color"] = color(a.color)
        lines.append(f"Color: {a.color}")
    if a.value:
        body["name"] = tidy(a.value, "role")
        lines.append(f"New name: {a.value}")
    if a.show:
        body["hoist"] = True
        lines.append("Shown on its own in the member list")
    if not body:
        fail("nothing to change. Use --can, --color, --show or a new name")
    change(a, f"change the role {r['name']} in {s.name}: {'; '.join(lines)}", s.look("Change this role?", f"@{r['name'].lstrip('@')}\n" + "\n".join(lines)), why)
    call("PATCH", f"/guilds/{s.id}/roles/{r['id']}", body)
    print("changed")


# ---------- people ----------
class Person:
    def __init__(self, server, text):
        self.s, self.id = server, x.person(text)
        self.member = server.member(self.id)
        u = self.member["user"] if self.member else x.api("GET", f"/users/{self.id}")[1]
        self.user = u
        self.name = (self.member or {}).get("nick") or u.get("global_name") or u["username"]
        self.roles = (self.member or {}).get("roles", [])

    def allowed(self, perm):
        """Discord's own order of rank, checked first so the user is not asked for something that cannot work."""
        s = self.s
        s.need(perm)
        if self.id == x.me():
            fail("NOT DONE. This is the user's own account.", 4)
        if self.id == s.owner:
            fail("NOT DONE. This person owns the server.", 4)
        if self.member and not s.is_owner and s.height(self.roles) >= s.top:
            fail("NOT DONE. This person's highest role is as high as the user's or higher.", 4)

    def strong(self):
        return sorted({w for r in self.roles if r in self.s.roles for w in words(self.s.roles[r]["permissions"]) if w in POWER and w != "mention everyone"})

    def look(self, ask, text, **more):
        return {"ask": ask, "name": x.guard.name(self.name), "sub": f"@{x.guard.name(self.user['username'])} \u00b7 in {x.guard.name(self.s.name)}",
                "face": x.picture("avatars", self.id, self.user.get("avatar")), "text": text, **more}


def day(text):
    return dt.datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone().strftime("%d %b %Y")


def c_mod(a):
    act = a.action
    if act == "delete":
        c, _ = x.target(a.where, exact=True)
        if not c.get("guild") or not a.who or not a.who.isdigit():
            fail("mod delete CHANNEL MESSAGE_ID, only in a server")
        s = Server(c["guild"])
        s.need("manage messages")
        m = next((m for m in x.history(c["id"], 1, around=a.who) if m["id"] == a.who), None)
        if not m:
            fail("message not found", 3)
        why = x.check_text((a.reason or "").strip())
        change(a, f"delete a message of {x.who(m)} in {s.name}", s.look("Delete this person's message?", x.visible_text(m.get("content") or "(a file or picture)"), note=f"Reason for the audit log: {a.reason}" if a.reason else None,
                                                                       author=(x.quoted(m)[0], x.picture("avatars", m["author"]["id"], m["author"].get("avatar"))), act="delete"), why + ["this cannot be undone"])
        call("DELETE", f"/channels/{c['id']}/messages/{a.who}", None, a.reason)
        print("deleted")
        return
    s = Server(a.where)
    if act == "bans":
        s.need("ban")
        rows = x.api("GET", f"/guilds/{s.id}/bans?limit=100")[1]
        with x.guard.Fence():
            for b in rows:
                print(f"{short(b['user']['username'], 40)} {b['user']['id']} | {short(b.get('reason') or 'no reason', 120)}")
        print(f"{len(rows)} bans" + (" shown, there may be more" if len(rows) == 100 else ""))
        return
    if act == "log":
        s.need("audit log")
        got = x.api("GET", f"/guilds/{s.id}/audit-logs?limit=30")[1]
        who = {u["id"]: u["username"] for u in got["users"]}
        with x.guard.Fence():
            for e in got["audit_log_entries"]:
                at = dt.datetime.fromtimestamp(((int(e["id"]) >> 22) + x.EPOCH) / 1000).strftime("%d %b %H:%M")
                named = next((str(c.get("new_value") or c.get("old_value")) for c in e.get("changes") or [] if c["key"] == "name"), "")
                print(f"{at} {short(who.get(e.get('user_id'), 'Discord'), 32)} {LOG.get(e['action_type'], 'action ' + str(e['action_type']))} {short(who.get(e.get('target_id')) or named, 40)}"
                      + (f" | {short(e['reason'], 100)}" if e.get("reason") else ""))
        return
    if not a.who:
        fail(f"mod {act} SERVER PERSON")
    p = Person(s, a.who)
    path, reason = f"/guilds/{s.id}/members/{p.id}", (a.reason or "").strip()[:400]
    if act == "who":
        born = dt.datetime.fromtimestamp(((int(p.id) >> 22) + x.EPOCH) / 1000).strftime("%d %b %Y")
        with x.guard.Fence():
            print(f"{short(p.name)} (@{p.user['username']}) {p.id} | account made {born}")
            if p.member:
                until = p.member.get("communication_disabled_until")
                left = until and dt.datetime.fromisoformat(until.replace("Z", "+00:00")).timestamp() > time.time()
                print(f"joined {day(p.member['joined_at'])} | roles: " + (", ".join("@" + short(s.roles[r]["name"], 40) for r in p.roles if r in s.roles) or "none") + (f" | timed out until {until[:16]}" if left else ""))
            else:
                print("not in this server")
        return
    why = [f"this person helps run the server: {', '.join(p.strong())}"] if p.strong() else []
    note = f"\nReason: {reason}" if reason else ""
    why += x.check_text(reason)
    if act == "unban":
        s.need("ban")
        change(a, f"unban {p.name} in {s.name}", p.look("Lift this ban?", "They can join again with an invite." + note), why)
        call("DELETE", f"/guilds/{s.id}/bans/{p.id}", None, reason)
        print("unbanned")
        return
    if act == "ban":
        p.allowed("ban")
        wipe = seconds(a.wipe or "0s", 604800, "--wipe")
        if wipe:
            why.append(f"it also deletes their messages, up to {span(wipe)} back")
        change(a, f"ban {p.name} from {s.name}", p.look("Ban this person?", "They are removed and cannot come back until the ban is lifted." + note), why)
        call("PUT", f"/guilds/{s.id}/bans/{p.id}", {"delete_message_seconds": wipe}, reason)
        print("banned")
        if reason and not (x.api("GET", f"/guilds/{s.id}/bans/{p.id}")[1] or {}).get("reason"):
            print("Discord did not save the reason. Tell the user.")
        return
    if not p.member:
        fail("this person is not in the server", 3)
    if act == "kick":
        p.allowed("kick")
        change(a, f"kick {p.name} from {s.name}", p.look("Kick this person?", "They are removed, but can come back with an invite." + note), why)
        call("DELETE", path, None, reason)
        print("kicked")
        return
    if act == "timeout":
        p.allowed("timeout")
        if "administrator" in p.strong():
            fail("NOT DONE. Discord does not allow a timeout for administrators.", 4)
        n = seconds(a.time or "10m", 28 * 86400)
        if n < 60:
            fail("a timeout is at least 1m")
        change(a, f"time out {p.name} in {s.name} for {span(n)}", p.look("Time this person out?", f"For {span(n)} they cannot write, react or talk." + note), why)
        until = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=n)).isoformat()
        call("PATCH", path, {"communication_disabled_until": until}, reason)
        print(f"timed out for {span(n)}")
        return
    if act == "untimeout":
        p.allowed("timeout")
        change(a, f"end the timeout of {p.name} in {s.name}", p.look("End this timeout?", "They can write and talk again."), why)
        call("PATCH", path, {"communication_disabled_until": None}, reason)
        print("timeout ended")
        return
    if act == "nick":
        p.allowed("manage nicknames")
        nick = (a.value or "")[:32]
        change(a, f"change the nickname of {p.name} in {s.name} to {nick!r}", p.look("Change this nickname?", f"New nickname: {nick}" if nick else "Remove the nickname"), x.check_text(nick))
        call("PATCH", path, {"nick": nick}, reason)
        print("changed")
        return
    p.allowed("move members")  # disconnect
    change(a, f"disconnect {p.name} from voice in {s.name}", p.look("Disconnect from voice?", "They leave the voice channel, but can join again."), why)
    call("PATCH", path, {"channel_id": None}, reason)
    print("disconnected")


# ---------- group DMs ----------
def friend(text):
    uid = x.person(text)
    if uid == x.me():
        fail("the user is in the group anyway, name only the others")
    if uid not in x.names().friends:
        fail(f"NOT DONE. {short(x.names().person(uid))} is not on the user's friends list. Discord only allows friends in a group.", 4)
    return uid


def called(uid):
    """A friend without a DM is not in the names list, so ask for them. The user must never see a bare number."""
    n = x.names()
    if uid not in n.users:
        n.users[uid] = x.api("GET", f"/users/{uid}")[1]
    return x.guard.name(n.person(uid))


def c_group(a):
    n, act = x.names(), a.action
    title = (a.name or "").strip()
    if len(title) > 100:
        fail("a group name can have 100 characters")
    if act == "create":
        ids = list(dict.fromkeys(friend(p) for p in a.who))
        if not 2 <= len(ids) <= 9:
            fail("a new group needs 2 to 9 other people")
        people = [called(i) for i in ids]
        change(a, f"create a group with {', '.join(people)}" + (f" named {title!r}" if title else ""),
               {"ask": "Create this group chat?", "name": x.guard.name(title or ", ".join(people)), "sub": f"New group \u00b7 {len(ids) + 1} people", "face": None,
                "text": "With " + ", ".join(people) + "\nThey see the new group right away."}, x.check_text(title))
        got = call("POST", "/users/@me/channels", {"recipients": ids})
        print(f"created {got['id']}")
        if title:
            call("PATCH", f"/channels/{got['id']}", {"name": title})
            print(f"named {title}")
        return
    if not a.who:
        fail(f"group {act} GROUP" + (" PERSON" if act in ("add", "remove") else ""))
    c, _ = x.target(a.who[0], exact=True)
    if c["type"] != 3:
        fail("this is not a group chat. A new group: group create PERSON PERSON")
    raw, me = x.api("GET", f"/channels/{c['id']}")[1], x.me()
    view = {**x.chat_view(c), "author": None}
    path = f"/channels/{c['id']}"
    if act in ("add", "remove"):
        if len(a.who) != 2:
            fail(f"group {act} GROUP PERSON, one person at a time")
        uid = friend(a.who[1]) if act == "add" else x.person(a.who[1])
        inside = {u["id"] for u in raw.get("recipients", [])}
        if act == "add" and (uid in inside or len(inside) >= 9):
            fail("this person is already in the group" if uid in inside else "the group is full, 10 people is the limit")
        if act == "remove" and uid not in inside:
            fail("this person is not in the group", 3)
        if act == "remove" and raw.get("owner_id") != me:
            fail("NOT DONE. Only the owner of the group can remove people.", 4)
        who = called(uid)
        change(a, f"{act} {who} {'to' if act == 'add' else 'from'} {n.label(c)}", {**view, "ask": "Add to this group?" if act == "add" else "Remove from this group?", "text": who},
               ["they can read the older messages of this group"] if act == "add" else [])
        call("PUT" if act == "add" else "DELETE", f"{path}/recipients/{uid}")
        print("added" if act == "add" else "removed")
    elif act == "rename":
        change(a, f"rename {n.label(c)} to {title!r}", {**view, "ask": "Rename this group?", "text": f"New name: {title}" if title else "Remove the name"}, x.check_text(title))
        call("PATCH", path, {"name": title or None})
        print("renamed")
    else:
        change(a, f"leave {n.label(c)}", {**view, "ask": "Leave this group?", "text": "You need an invite from someone inside to come back."}, ["this cannot be undone by you"])
        call("DELETE", path + ("?silent=true" if a.silent else ""))
        print("left")


def register(add, dc):
    global x
    x = dc
    on = {"action": "store_true"}
    add("server", c_server, ("action", {"choices": ["list", "show", "plan", "create", "apply", "set", "export"]}), ("where", {"nargs": "?", "help": "server, preset or plan file"}),
        ("value", {"nargs": "?"}), ("--all", on), yes=True, help="servers the user runs: look, create from a plan, change")
    add("channel", c_channel, ("action", {"choices": ["add", "rename", "topic", "slowmode", "lock", "unlock", "invite", "delete"]}), ("target", {"help": "channel, or the server for add"}),
        ("value", {"nargs": "?"}), ("--kind", {"choices": list(KINDS), "default": "text"}), ("--in", {"dest": "category"}), ("--topic", {}), ("--only", {"help": "roles, with commas"}),
        ("--readonly", on), ("--for", {"dest": "time"}), ("--uses", {"type": int, "default": 0}), yes=True, help="channels of a server the user runs")
    add("role", c_role, ("action", {"choices": ["add", "edit", "delete", "give", "take"]}), ("server", {}), ("role", {}), ("value", {"nargs": "?", "help": "person, or a new name"}),
        ("--can", {"help": "all rights of the role, with commas"}), ("--color", {}), ("--show", on), yes=True, help="roles of a server the user runs")
    add("mod", c_mod, ("action", {"choices": ["who", "timeout", "untimeout", "kick", "ban", "unban", "nick", "disconnect", "delete", "bans", "log"]}), ("where", {"help": "server, or the channel for delete"}),
        ("who", {"nargs": "?"}), ("value", {"nargs": "?"}), ("--for", {"dest": "time"}), ("--reason", {}), ("--wipe", {"help": "also delete their messages, up to 7d"}), yes=True, help="moderate one person at a time")
    add("group", c_group, ("action", {"choices": ["create", "add", "remove", "rename", "leave"]}), ("who", {"nargs": "*"}), ("--name", {}), ("--silent", on), yes=True, help="group DMs with friends")
