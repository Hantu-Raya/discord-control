"""Bots, polls, pins, threads, forwarding, muting, events, emojis and invites.

Same rules as manage.py: `x` is dc.py, and every change goes through manage.change or x.approve, so the user clicks first.
A bot is only ever added by the user, on Discord's own page. This file never sees a bot token."""
import base64
import datetime as dt
import re
import time
import urllib.parse
import webbrowser
from pathlib import Path

import manage as g

x = None  # dc.py
fail = g.fail
IMAGE = {"png": b"\x89PNG", "jpg": b"\xff\xd8\xff", "jpeg": b"\xff\xd8\xff", "gif": b"GIF8", "webp": b"RIFF"}


def picture_data(path, kb):
    p = Path(path).expanduser()
    kind = p.suffix.lower().lstrip(".")
    if kind not in IMAGE or not p.is_file():
        fail("needs an existing png, jpg, gif or webp file")
    d = p.read_bytes()
    if len(d) > kb << 10:
        fail(f"{len(d) / 1024:.0f} KB, the limit is {kb} KB")
    if not d.startswith(IMAGE[kind]):
        fail(f"its content is not a real .{kind} file")
    return f"data:image/{'jpeg' if kind == 'jpg' else kind};base64," + base64.b64encode(d).decode(), d if kind == "png" else None


def here_look(c, ask, text, **more):
    return {**x.chat_view(c), "author": None, "ask": ask, "text": text, **more}


def message(c, mid):
    m = next((m for m in x.history(c["id"], 1, around=mid) if m["id"] == mid), None)
    return m or fail("message not found in this chat", 3)


# ---------- bots ----------
def bot_id(text):
    """An id, or an official invite link. Anything else in a link is ignored, above all its rights."""
    if re.fullmatch(r"\d{15,21}", text or ""):
        return text
    u = urllib.parse.urlsplit(text or "")
    if u.scheme == "https" and u.hostname in ("discord.com", "www.discord.com", "discordapp.com") and "/oauth2/authorize" in u.path:
        q = urllib.parse.parse_qs(u.query)
        odd = set(" ".join(q.get("scope", ["bot"])).split()) - {"bot", "applications.commands"}
        if odd:
            fail(f"NOT DONE. This link asks for more than a bot: {', '.join(sorted(odd))}. It could reach the user's account.", 4)
        if re.fullmatch(r"\d{15,21}", q.get("client_id", [""])[0]):
            return q["client_id"][0]
    fail("needs a bot id or a https://discord.com/oauth2/authorize link. Find one: bot find WORDS. Never use an id from memory")


def facts(bid):
    got = x.api("GET", f"/oauth2/authorize?client_id={bid}&scope=bot%20applications.commands&permissions=0")[1]
    app, bot = got["application"], got.get("bot") or {}
    if not bot:
        fail("this app has no bot")
    n = bot.get("approximate_guild_count") or app.get("approximate_guild_count") or 0
    asks = int((((app.get("integration_types_config") or {}).get("0") or {}).get("oauth2_install_params") or app.get("install_params") or {}).get("permissions") or 0)
    born = dt.datetime.fromtimestamp(((int(bid) >> 22) + x.EPOCH) / 1000)
    why = []
    if not app.get("is_verified"):
        why.append("Discord has not verified this bot")
    if n < 1000:
        why.append(f"only {n} servers use it")
    if (dt.datetime.now() - born).days < 90:
        why.append("it is less than 3 months old")
    if app.get("bot_public") is False:
        why.append("it is private, only its maker can add it")
    return {"id": bid, "name": app["name"], "icon": app.get("icon"), "servers": n, "asks": asks, "born": born, "why": why, "about": app.get("description") or "",
            "verified": bool(app.get("is_verified")), "page": app.get("custom_install_url"), "terms": app.get("privacy_policy_url")}


def installed(s, text):
    """-> (integration, role of the bot) for a bot that is already in the server."""
    s.need("manage server")
    rows = [i for i in x.api("GET", f"/guilds/{s.id}/integrations?include_applications=true")[1] if (i.get("application") or {}).get("bot")]
    if text is None:
        return rows
    hit = [i for i in rows if text in (i["application"]["id"], i["application"]["bot"]["id"]) or x.norm(i["name"]) == x.norm(text)]
    if len(hit) != 1:
        fail(f"{'no bot' if not hit else 'several bots'} named {text!r} here. Run: bot list SERVER", 3)
    return hit[0], role_of(s, hit[0])


def role_of(s, i):
    return next((r for r in s.roles.values() if (r.get("tags") or {}).get("bot_id") == i["application"]["bot"]["id"]), None)


def strong(value):
    return [w for w in g.words(value) if w in g.POWER]


def c_bot(a):
    act, args = a.action, a.args
    need = {"find": 1, "check": 1, "list": 1}.get(act, 2)
    if len(args) < need:
        fail(f"bot {act} " + {"find": "WORDS", "check": "BOT_ID_OR_LINK", "list": "SERVER"}.get(act, "SERVER BOT"))
    if act == "find":
        got = x.api("GET", "/application-directory-static/search?" + urllib.parse.urlencode({"query": " ".join(args), "page": 1, "locale": "en-US"}))[1]
        rows = [r.get("data") or {} for r in got["results"]]
        with x.guard.Fence():
            for r in [r for r in rows if r.get("id") and r.get("is_verified")][:a.n]:
                print(f"{g.short(r['name'], 40)} {r['id']} | {g.short(r.get('summary') or r.get('description'), 110)}")
        print("From Discord's own directory, verified bots only. NEXT: bot check ID")
        return
    if act == "check":
        f = facts(bot_id(args[0]))
        with x.guard.Fence():
            print(f"{g.short(f['name'])} {f['id']} | {'verified by Discord' if f['verified'] else 'NOT verified'} | in about {f['servers']} servers | made {f['born']:%b %Y}")
            print("asks for: " + (", ".join(g.words(f["asks"])) or "not stated"))
            print("about: " + g.short(f["about"].replace("\n", " "), 300))
            if f["page"]:
                print("its own setup page: " + g.short(f["page"], 120))
        for w in f["why"]:
            print("CAREFUL: " + w)
        return
    s = g.Server(args[0])
    if act == "list":
        rows = installed(s, None)
        with x.guard.Fence():
            for i in rows:
                r = role_of(s, i)
                can = strong(r["permissions"]) if r else []
                print(f"{g.short(i['name'], 40)} {i['application']['id']} | " + ("FULL CONTROL (administrator)" if "administrator" in can else ", ".join(can) or "no strong rights")
                      + f" | added by {g.short((i.get('user') or {}).get('username') or '?', 32)}")
        print(f"{len(rows)} bots")
        return
    if act == "add":
        s.need("manage server")
        f = facts(bot_id(args[1]))
        can = g.bits([w.strip() for w in a.can.split(",") if w.strip()]) if a.can is not None else f["asks"] & ~(1 << 3) or g.bits(["view", "send", "links", "files", "history", "react", "external emojis"])
        why = f["why"] + ([f"it can: {', '.join(strong(can))}"] if strong(can) else []) + (["the bot asks for full control, that was left out"] if f["asks"] >> 3 & 1 and not can >> 3 & 1 else [])
        change = {"ask": "Open the page to add this bot?", "name": x.guard.name(f["name"]), "sub": f"Bot \u00b7 in about {f['servers']} servers \u00b7 " + ("verified by Discord" if f["verified"] else "not verified"),
                  "face": x.picture("app-icons", f["id"], f["icon"]), "text": f"To {s.name}\nCan: {', '.join(g.words(can)) or 'nothing extra'}",
                  "note": "Your browser opens Discord's own page. The bot is only added when you press Authorize there."}
        g.change(a, f"open the page that adds the bot {f['name']} to {s.name}", change, why)
        url = "https://discord.com/oauth2/authorize?" + urllib.parse.urlencode({"client_id": f["id"], "scope": "bot applications.commands", "permissions": can, "guild_id": s.id, "disable_guild_select": "true"})
        print("page opened in the browser" if webbrowser.open(url) else "no browser found, give the user this link", url)
        print(f"The user presses Authorize there. NEXT: bot list {s.id}, then bot limit")
        return
    i, r = installed(s, args[1])
    app = i["application"]["id"]
    look = {"name": x.guard.name(i["name"]), "sub": f"Bot \u00b7 in {x.guard.name(s.name)}", "face": x.picture("app-icons", app, i["application"].get("icon"))}
    if act == "commands":
        got = x.api("GET", f"/guilds/{s.id}/application-command-index")[1]["application_commands"]
        mine = [c for c in got if c["application_id"] == app and c["type"] == 1]
        with x.guard.Fence():
            for c in mine[:a.n * 5]:
                subs = [o["name"] for o in c.get("options") or [] if o["type"] in (1, 2)]
                print(f"/{c['name']}" + (f" [{' '.join(subs[:12])}]" if subs else "") + f" | {g.short(c['description'], 90)}")
        print(f"{len(mine)} commands. Only the user can run them, in the Discord app")
        return
    if act == "remove":
        s.need("kick")
        g.change(a, f"remove the bot {i['name']} from {s.name}", {**look, "ask": "Remove this bot?", "text": "It leaves the server. Its settings on its own website may stay there."})
        g.call("DELETE", f"/guilds/{s.id}/integrations/{i['id']}")
        print("removed")
        return
    if a.can is None and not a.channels:  # limit
        fail("bot limit SERVER BOT --can RIGHT,RIGHT and/or --channels CHANNEL,CHANNEL (or all)")
    lines, why, jobs = [], [], []
    if a.can is not None:
        s.need("manage roles")
        if not r:
            fail("this bot has no role of its own, change its other roles with: role")
        if not s.is_owner and r["position"] >= s.top:
            fail("NOT DONE. The bot's role is as high as the user's own or higher.", 4)
        new, old = g.bits([w.strip() for w in a.can.split(",") if w.strip()]), int(r["permissions"])
        if not s.can("administrator") and new & ~s.perms:
            fail("NOT DONE. The user cannot give rights they do not have.", 4)
        gets, loses = g.words(new & ~old), g.words(old & ~new)
        lines += [f"Gets: {', '.join(gets)}"] * bool(gets) + [f"Loses: {', '.join(loses)}"] * bool(loses)
        why += [f"it can: {', '.join(strong(new))}"] if strong(new) else []
        if new != old:
            jobs.append(("PATCH", f"/guilds/{s.id}/roles/{r['id']}", {"permissions": str(new)}))
    if a.channels:
        ids = []
        for name in [] if a.channels == "all" else [n.strip().lstrip("#") for n in a.channels.split(",") if n.strip()]:
            hit = [c for c in s.chans() if c["id"] == name or x.norm(c["name"]) == x.norm(name) and c["type"] != 4]
            if len(hit) != 1:
                fail(f"no single channel named {name!r}", 3)
            ids.append(hit[0])
        every = str(int(s.id) - 1)  # Discord's id for "all channels"
        rule = [] if a.channels == "all" else [{"id": every, "type": 3, "permission": False}] + [{"id": c["id"], "type": 3, "permission": True} for c in ids]
        jobs.append(("PUT", f"/applications/{app}/guilds/{s.id}/commands/permissions", {"permissions": rule}))
        lines.append("Its commands work in: " + (", ".join("#" + c["name"] for c in ids) or "all channels"))
    if not jobs:
        print("nothing to change, it is like this already")
        return
    g.change(a, f"limit the bot {i['name']} in {s.name}: {'; '.join(lines)}", {**look, "ask": "Change what this bot may do?", "text": "\n".join(lines)}, why)
    for job in jobs:
        g.call(*job)
    print("changed")


# ---------- polls, pins, threads, forwarding ----------
def c_poll(a):
    if a.action == "send":
        c, _ = x.target(a.target, exact=True)
        q, answers = (a.args or [""])[0].strip(), [t.strip() for t in a.args[1:]]
        if not 1 <= len(q) <= 300 or not 2 <= len(answers) <= 10 or any(not 1 <= len(t) <= 55 for t in answers):
            fail('poll send TARGET "question" "answer" "answer": question up to 300 characters, 2 to 10 answers of up to 55')
        hours = max(1, g.seconds(a.time or "24h", 32 * 86400) // 3600)
        text = "\n".join([q, ""] + ["\u25cb  " + t for t in answers] + ["", f"Open for {g.span(hours * 3600)}" + (", several answers allowed" if a.multi else "")])
        x.approve(a, f"send a poll to {x.names().label(c)}", text, c, x.check_text("\n".join([q] + answers)), {"ask": "Send this poll?"})
        body = {"content": "", "tts": False, "poll": {"question": {"text": q}, "answers": [{"poll_media": {"text": t}} for t in answers], "duration": hours, "allow_multiselect": a.multi, "layout_type": 1}}
        sent = g.call("POST", f"/channels/{c['id']}/messages", body)["id"]
        x.state.record_sent(sent)
        print(f"sent {sent}")
        return
    c, _ = x.target(a.target, exact=True)
    m = message(c, (a.args or [""])[0])
    p = m.get("poll") or fail("this message is not a poll")
    if a.action == "end":
        if m["author"]["id"] != x.me():
            fail("only the person who made the poll can end it", 4)
        g.change(a, f"end the poll in {x.names().label(c)}", here_look(c, "End this poll now?", x.visible_text(p["question"]["text"])))
        g.call("POST", f"/channels/{c['id']}/polls/{m['id']}/expire")
        print("ended")
        return
    votes = {v["id"]: v["count"] for v in (p.get("results") or {}).get("answer_counts", [])}
    with x.guard.Fence():
        print(g.short(p["question"]["text"], 300))
        for t in p["answers"]:
            print(f"{votes.get(t['answer_id'], 0)} | {g.short(t['poll_media'].get('text'), 60)}")
    print("final" if (p.get("results") or {}).get("is_finalized") else f"still open until {(p.get('expiry') or '?')[:16]}")


def c_pin(a):
    c, _ = x.target(a.target, exact=a.action != "list")
    if a.action == "list":
        x.count_read(c)
        rows = x.api("GET", f"/channels/{c['id']}/messages/pins?limit=50")[1]["items"]
        with x.guard.Fence():
            for r in rows[:a.n]:
                m = r["message"]
                print(f"{m['id']} {x.who(m)}: {g.short((m.get('content') or '(file)').replace(chr(10), ' '), 160)}")
        print(f"{len(rows)} pins" + ("" if len(rows) < 50 else " or more"))
        return
    m = message(c, a.id or "")
    add = a.action == "add"
    g.change(a, f"{'pin' if add else 'unpin'} a message in {x.names().label(c)}", here_look(c, "Pin this message?" if add else "Unpin this message?",
             x.visible_text(m.get("content") or "(a file or picture)"), author=(x.quoted(m)[0], None)))
    g.call("PUT" if add else "DELETE", f"/channels/{c['id']}/messages/pins/{m['id']}")
    print("pinned" if add else "unpinned")


def c_thread(a):
    c, _ = x.target(a.target, exact=True)
    if a.action in ("close", "open"):
        now = x.api("GET", f"/channels/{c['id']}")[1]
        if now["type"] not in (10, 11, 12):
            fail("this is not a thread")
        g.change(a, f"{a.action} the thread {now['name']}", here_look(c, "Close this thread?" if a.action == "close" else "Open this thread again?", now["name"]))
        g.call("PATCH", f"/channels/{c['id']}", {"archived": a.action == "close"})
        print("closed" if a.action == "close" else "open again")
        return
    name = (a.name or "").strip()
    if not 1 <= len(name) <= 100:
        fail('thread new CHANNEL "NAME" [--from MESSAGE_ID] [--text "first message"]')
    if not c.get("guild") or c["type"] not in (0, 5, 15, 16):
        fail("threads only exist in the text and forum channels of a server")
    forum, text = c["type"] in (15, 16), (a.text or "").strip()
    if forum and not text:
        fail("a forum post needs --text")
    x.check_length(text)
    view = f"{name}\n\n{text}" if text else name
    if a.source:
        view += "\n\nStarts at: " + x.visible_text(message(c, a.source).get("content") or "(a file)")[:200]
    x.approve(a, f"start a thread in {x.names().label(c)}", view, c, x.check_text(f"{name}\n{text}"), {"ask": "Post this in the forum?" if forum else "Start this thread?"})
    body = {"name": name, "auto_archive_duration": 1440}
    if forum:
        body["message"] = {"content": text}
    elif not a.source:
        body["type"] = 11
    got = g.call("POST", f"/channels/{c['id']}/" + (f"messages/{a.source}/" if a.source else "") + "threads", body)
    if text and not forum:
        x.state.record_sent(g.call("POST", f"/channels/{got['id']}/messages", {"content": text, "tts": False})["id"])
    print(f"started {got['id']}")


def c_forward(a):
    src, _ = x.target(a.target, exact=True)
    to, _ = x.target(a.to, exact=True)
    m = message(src, a.id)
    text = x.visible_text(m.get("content") or "(a file or picture)")
    x.approve(a, f"forward a message from {x.names().label(src)} to {x.names().label(to)}", text, to, [f"it shows a message from {x.names().label(src)} to other people"],
              {"ask": "Forward this message?", "reply": (x.quoted(m)[0], "forwarded")})
    sent = g.call("POST", f"/channels/{to['id']}/messages", {"content": "", "message_reference": {"type": 1, "channel_id": src["id"], "message_id": m["id"]}})["id"]
    x.state.record_sent(sent)
    print(f"forwarded {sent}")


# ---------- the user's own notifications ----------
def c_mute(a):
    on = a.cmd == "mute"
    if a.server:
        gid = g.guild_id(a.target)
        name, where, look = x.names().guilds.get(gid, gid), gid, None
    else:
        c, _ = x.target(a.target, exact=True)
        name, where = x.names().label(c), c.get("guild") or "@me"
    n = g.seconds(a.time, 30 * 86400) if on and a.time else 0
    end = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=n)).isoformat() if n else None
    conf = {"muted": on, "mute_config": {"end_time": end, "selected_time_window": n or -1} if on else None}
    text = (f"No notifications {'for ' + g.span(n) if n else 'until you turn them on again'}." if on else "You get notifications again.") + "\nOnly you see this setting."
    ask = f"{'Mute' if on else 'Unmute'} this {'server' if a.server else 'chat'}?"
    g.change(a, f"{a.cmd} {name}", {"ask": ask, "text": f"{name}\n{text}"} if a.server else here_look(c, ask, text))
    g.call("PATCH", f"/users/@me/guilds/{where}/settings", conf if a.server else {"channel_overrides": {c["id"]: conf}})
    print("muted" if on else "unmuted")


def c_seen(a):
    chats = [x.target(t, exact=True)[0] for t in a.targets][:20]
    names_ = [x.names().label(c) for c in chats]
    g.change(a, f"mark as read: {', '.join(names_)}", {"ask": "Mark these chats as read?", "text": "\n".join(names_), "note": "The unread marks disappear. The other people do not see this."})
    for c in chats:
        last = x.history(c["id"], 1)
        if last:
            g.call("POST", f"/channels/{c['id']}/messages/{last[-1]['id']}/ack", {"token": None})
    print(f"marked {len(chats)} as read")


# ---------- events, emojis, invites ----------
def c_event(a):
    s = g.Server(a.server)
    path = f"/guilds/{s.id}/scheduled-events"
    if a.action == "list":
        rows = x.api("GET", path + "?with_user_count=true")[1]
        with x.guard.Fence():
            for e in rows:
                print(f"{e['id']} {dt.datetime.fromisoformat(e['scheduled_start_time'].replace('Z', '+00:00')).astimezone():%d %b %H:%M} {g.short(e['name'], 80)} | {e.get('user_count', 0)} interested")
        print(f"{len(rows)} events")
        return
    s.need("manage events")
    if a.action == "delete":
        e = next((e for e in x.api("GET", path)[1] if e["id"] == a.name), None) or fail("no such event. Run: event list SERVER", 3)
        g.change(a, f"delete the event {e['name']} in {s.name}", s.look("Delete this event?", e["name"]), ["this cannot be undone"])
        g.call("DELETE", f"{path}/{e['id']}")
        print("deleted")
        return
    try:
        at = dt.datetime.fromisoformat(a.at or "").astimezone()
    except ValueError:
        fail("--at takes a local time like 2026-01-31T20:00")
    if at <= dt.datetime.now().astimezone():
        fail("the event must start in the future")
    if not a.name or not 1 <= len(a.name) <= 100 or not a.where or len(a.about or "") > 1000:
        fail('event add SERVER "NAME" --at 2026-01-31T20:00 --where "voice channel or place" [--for 2h] [--about "text"]')
    end = at + dt.timedelta(seconds=g.seconds(a.time or "2h", 7 * 86400))
    voice = next((c for c in s.chans() if c["type"] in (2, 13) and x.norm(c["name"]) == x.norm(a.where)), None)
    body = {"name": a.name, "privacy_level": 2, "scheduled_start_time": at.isoformat(), "scheduled_end_time": end.isoformat(), "description": a.about or "",
            "entity_type": (2 if voice["type"] == 2 else 1) if voice else 3, "channel_id": voice["id"] if voice else None, "entity_metadata": None if voice else {"location": a.where[:100]}}
    g.change(a, f"create the event {a.name} in {s.name}", s.look("Create this event?", f"{a.name}\n{at:%A %d %B, %H:%M} to {end:%H:%M}\nWhere: {a.where}" + (f"\n\n{a.about}" if a.about else "")),
             x.check_text(f"{a.name} {a.about or ''} {a.where}"))
    print(f"created {g.call('POST', path, body)['id']}")


def c_emoji(a):
    s = g.Server(a.server)
    path = f"/guilds/{s.id}/emojis"
    rows = x.api("GET", path)[1]
    if a.action == "list":
        print(" ".join(f":{e['name']}:{e['id']}" for e in rows) or "no emojis", f"| {len(rows)} of {(50, 100, 150, 250)[s.raw.get('premium_tier', 0)]} normal and as many animated")
        return
    s.need("manage emojis")
    if a.action == "delete":
        e = [e for e in rows if a.name in (e["id"], e["name"])]
        if len(e) != 1:
            fail("no single emoji with this name", 3)
        g.change(a, f"delete the emoji {e[0]['name']} in {s.name}", s.look("Delete this emoji?", f":{e[0]['name']}:"), ["this cannot be undone"])
        g.call("DELETE", f"{path}/{e[0]['id']}")
        print("deleted")
        return
    if not re.fullmatch(r"\w{2,32}", a.name or "") or not a.file:
        fail("emoji add SERVER NAME PICTURE: the name has 2 to 32 letters, digits or _")
    data, png = picture_data(a.file, 256)
    g.change(a, f"add the emoji {a.name} to {s.name}", s.look("Add this emoji?", f":{a.name}:\nPicture: {Path(a.file).name}"))
    print(f"added {g.call('POST', path, {'name': a.name, 'image': data, 'roles': []})['id']}")


def c_invite(a):
    if a.action == "list":
        s = g.Server(a.what)
        s.need("manage server")
        rows = x.api("GET", f"/guilds/{s.id}/invites")[1]
        with x.guard.Fence():
            for i in rows:
                print(f"{i['code']} by {g.short((i.get('inviter') or {}).get('username') or 'Discord', 32)} to #{g.short((i.get('channel') or {}).get('name'), 40)} | used {i['uses']}"
                      + (f" of {i['max_uses']}" if i["max_uses"] else "") + f" | {'ends ' + i['expires_at'][:16] if i.get('expires_at') else 'never ends'}")
        print(f"{len(rows)} invites")
        return
    code = re.fullmatch(r"(?:https?://)?(?:www\.)?(?:discord\.gg/|discord(?:app)?\.com/invite/)?([\w-]{2,64})/?", a.what)
    if not code:
        fail("this is not a Discord invite. A lookalike address is a common scam")
    i = x.api("GET", f"/invites/{code.group(1)}?with_counts=true")[1]
    server = i.get("guild") or {}
    if a.action == "delete":
        s = g.Server(server.get("id") or fail("not a server invite"))
        s.need("manage server")
        g.change(a, f"delete the invite {i['code']} of {s.name}", s.look("Delete this invite link?", f"discord.gg/{i['code']}\nNobody can join with it any more."))
        g.call("DELETE", f"/invites/{i['code']}")
        print("deleted")
        return
    if not server:
        print("an invite to a group chat or a friend link, not to a server")
        return
    born = dt.datetime.fromtimestamp(((int(server["id"]) >> 22) + x.EPOCH) / 1000)
    marks = [w for k, w in (("VERIFIED", "verified by Discord"), ("PARTNERED", "Discord partner")) if k in server.get("features", [])]
    with x.guard.Fence():
        print(f"{g.short(server['name'])} {server['id']} | {i.get('approximate_member_count', '?')} members, {i.get('approximate_presence_count', '?')} online | made {born:%b %Y}" + (" | " + ", ".join(marks) if marks else ""))
        print("about: " + g.short(server.get("description") or "nothing", 200))
    if (dt.datetime.now() - born).days < 30:
        print("CAREFUL: this server is less than a month old")
    print("already a member" if server["id"] in x.names().guilds else "The user joins by opening the link themselves")


# ---------- blocking ----------
def relations():
    """{user id: Discord's entry}, fresh from Discord. type 1 is a friend, 2 is blocked."""
    return {r["id"]: r for r in x.api("GET", "/users/@me/relationships")[1]}


def note_blocked(rel, by="Discord"):
    return x.state.note_blocked(x.me(), {i: x.guard.name(r["user"]["username"]) for i, r in rel.items() if r["type"] == 2}, by)


def scan_blocked():
    """Once a day, with one request, so blocks the user made in Discord itself are known here too."""
    if time.time() - x.state.blocks(x.me())["scanned"] < 86400:
        return
    try:
        changed = note_blocked(relations())
    except x.Fail:
        return  # the next command tries again
    if changed:
        print(f"the block list changed, {sum(b for _, b in changed)} new and {sum(not b for _, b in changed)} unblocked. See it with: blocked")


def c_block(a):
    on, uid = a.cmd == "block", x.person(a.who)
    if uid == x.me():
        fail("that is the user", 2)
    rel = relations()
    note_blocked(rel)
    had = rel.get(uid) or {}
    if on == (had.get("type") == 2):
        if on:
            print("already blocked, nothing changed")
            return
        fail("NOT DONE. This person is not blocked.", 2)
    user = had.get("user") or x.names().users.get(uid)
    if not user:
        user = x.api("GET", f"/users/{uid}/profile")[1]["user"]
    name = x.guard.name(user.get("global_name") or user["username"])
    look = {"name": name, "sub": f"@{x.guard.name(user['username'])}", "face": x.picture("avatars", uid, user.get("avatar"))}
    if on:
        g.change(a, f"block {name} ({uid})", {**look, "ask": "Block this person?", "yes": "Block", "act": "delete",
                 "text": "They can no longer message you, and their messages are hidden. Discord does not tell them.\nYou still share servers and group chats."},
                 ["they are on your friends list, and blocking removes them from it"] if had.get("type") == 1 else [])
        x.api("PUT", f"/users/@me/relationships/{uid}", {"type": 2})
        for i in x.state.trusted_now(x.state.config()):
            if x.names().chans.get(i, {}).get("who") == [uid]:
                x.state.trust(i, None)  # after an unblock the user is asked again
    else:
        g.change(a, f"unblock {name} ({uid})", {**look, "ask": "Unblock this person?", "yes": "Unblock",
                 "text": "They can message you again. This does not make you friends again."})
        # The same request removes a friend, so look again: the window may have been open for 2 minutes.
        if (relations().get(uid) or {}).get("type") != 2:
            fail("NOT DONE. This person is not blocked any more.", 2)
        x.api("DELETE", f"/users/@me/relationships/{uid}")
    rel = relations()
    note_blocked(rel, "you, with this tool")
    if on != ((rel.get(uid) or {}).get("type") == 2):
        fail("Discord accepted it, but its list does not show the change yet. Run blocked in a minute, do not repeat this.")
    print(("blocked " if on else "unblocked ") + uid)


def c_blocked(a):
    """Asks Discord every time, so the list is never older than this command."""
    note_blocked(relations())
    people = sorted(x.state.blocks(x.me())["people"].items(), key=lambda p: -p[1]["at"])
    on, off = [p for p in people if p[1]["blocked"]], [p for p in people if not p[1]["blocked"]]
    print(f"{len(on)} blocked, {len(off)} no longer blocked. Checked with Discord just now")
    with x.guard.Fence():
        for title, some in (("blocked:", on), ("no longer blocked:", off)):
            if some:
                print(title)
            for i, p in some[:100]:
                print(f"  {x.safe(p['name'])} {i} | noticed {dt.date.fromtimestamp(p['at'])}, changed by {'you in Discord' if p['by'] == 'Discord' else p['by']}")
            if len(some) > 100:
                print(f"  and {len(some) - 100} more")


def register(add, dc):
    global x
    x = dc
    on, many = {"action": "store_true"}, {"nargs": "*"}
    num = {"type": int, "default": 10}
    add("bot", c_bot, ("action", {"choices": ["find", "check", "add", "list", "limit", "commands", "remove"]}), ("args", many), ("--can", {"help": "its rights, with commas"}),
        ("--channels", {"help": "where its commands work, or all"}), ("-n", num), yes=True, help="bots of a server: find, check, add, limit, remove")
    add("block", c_block, ("who", {}), yes=True, help="block someone, asks the user every time")
    add("unblock", c_block, ("who", {}), yes=True, help="unblock someone, asks the user every time")
    add("blocked", c_blocked, help="who is blocked and who no longer is, checked with Discord")
    add("poll", c_poll, ("action", {"choices": ["send", "show", "end"]}), ("target", {}), ("args", {**many, "help": "question and answers, or a message id"}), ("--for", {"dest": "time"}), ("--multi", on), yes=True, help="polls")
    add("pin", c_pin, ("action", {"choices": ["list", "add", "remove"]}), ("target", {}), ("id", {"nargs": "?"}), ("-n", num), yes=True, help="pinned messages")
    add("thread", c_thread, ("action", {"choices": ["new", "close", "open"]}), ("target", {}), ("name", {"nargs": "?"}), ("--from", {"dest": "source"}), ("--text", {}), yes=True, help="start or close a thread or forum post")
    add("forward", c_forward, ("target", {}), ("id", {}), ("to", {}), yes=True, help="forward a message to another chat")
    for name, text in (("mute", "no notifications from a chat or server"), ("unmute", "notifications again")):
        add(name, c_mute, ("target", {}), ("--for", {"dest": "time"}), ("--server", on), yes=True, help=text)
    add("seen", c_seen, ("targets", {"nargs": "+"}), yes=True, help="mark chats as read")
    add("event", c_event, ("action", {"choices": ["list", "add", "delete"]}), ("server", {}), ("name", {"nargs": "?"}), ("--at", {}), ("--for", {"dest": "time"}), ("--where", {}), ("--about", {}), yes=True, help="events of a server")
    add("emoji", c_emoji, ("action", {"choices": ["list", "add", "delete"]}), ("server", {}), ("name", {"nargs": "?"}), ("file", {"nargs": "?"}), yes=True, help="emojis of a server")
    add("invite", c_invite, ("action", {"choices": ["check", "list", "delete"]}), ("what", {}), yes=True, help="look at an invite before joining, or manage a server's invites")
