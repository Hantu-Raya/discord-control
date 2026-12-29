"""Offline checks. Everything Discord or the app would answer is made up here; any other request raises."""
import contextlib, importlib.util, io, json, os, sys, tempfile, time
sys.dont_write_bytecode = True
SCRIPTS = sys.argv[1]
os.environ["APPDATA"] = os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
sys.path.insert(0, SCRIPTS)
spec = importlib.util.spec_from_file_location("dcx", os.path.join(SCRIPTS, "dc.py"))
d = importlib.util.module_from_spec(spec)
spec.loader.exec_module(d)
m, more, pace, state = d.manage, d.more, d.pace, d.state
import webbrowser
opened = []
webbrowser.open = lambda u: opened.append(u) or True

ME, SAM, KIM, STR = "100000000000000001", "100000000000000002", "100000000000000003", "100000000000000009"
DM, GRP, GID, CH, SECRET = "200000000000000001", "200000000000000002", "300000000000000001", "400000000000000001", "400000000000000009"
BOT = "500000000000000001"
person = lambda i, n: {"id": i, "username": n, "global_name": n.title(), "avatar": None}
bad = []


real_typing, real_history, real_settle, real_peek = d.pace.typing, d.history, d.settle, d.peek


def world():
    d._names = d._cfg = d._st = d._me = d._plan = None
    d.js = lambda c: json.dumps({"userId": ME, "channelId": DM, "guildId": None}) if c == "phoenix.here()" else (_ for _ in ()).throw(AssertionError("BLOCKED " + c[:60]))
    d.http = lambda *a, **k: (_ for _ in ()).throw(AssertionError("BLOCKED http"))
    d._open = d.http
    d.picture = lambda *a: None
    d.wait_js = lambda e, *a, **k: {"guilds": [{"k": GID.zfill(20), "n": "Fake Server", "b": 0}], "rel": [{"j": json.dumps({"user_id": i, "type": 1})} for i in (SAM, KIM)],
        "chans": [{"k": "0".zfill(20) + ":" + DM.zfill(20), "n": None, "t": 1, "r": json.dumps([SAM]), "l": "1"}, {"k": "0".zfill(20) + ":" + GRP.zfill(20), "n": "Kim", "t": 3, "r": json.dumps([SAM, KIM]), "l": "1"},
                  {"k": GID.zfill(20) + ":" + CH.zfill(20), "n": "general", "t": 0, "r": None, "l": "1"}],
        "users": [{"j": json.dumps(person(SAM, "sam"))}, {"j": json.dumps(person(KIM, "kimmy"))}]} if e == d.LOAD else (_ for _ in ()).throw(AssertionError("BLOCKED " + e[:60]))
    d.sql = lambda *a: []
    state._save("config.json", {"version": 1, "user": ME, "mode": "ask", "salt": "x", "exclude": [], "private": [], "trusted": {DM: 0}})
    for n in ("state.json", "locks.json", "chats.json", "pace.json", "blocks.json", "tone.json"):
        with contextlib.suppress(OSError):
            os.remove(state.FOLDER / n)
    d.asked, d.w, d.answer = [], [], "allow"
    d.pace.typing = lambda text, show: d.typed.append(text)  # no real waiting, tested on its own at the end
    d.typed = []
    d.peek = lambda cid: ""
    d.rel = {SAM: (1, "sam"), KIM: (1, "kimmy")}
    d.box.approve = lambda v, seconds=120: d.asked.append(v) or d.answer
    d.chans = [{"id": CH, "type": 0, "name": "general", "position": 0, "permission_overwrites": []}]
    d.role = {"id": GID, "name": "@everyone", "permissions": str(1 << 10 | 1 << 11 | 1 << 17), "position": 0, "color": 0, "hoist": False}
    d.owner, d.mine, d.msgs, d.over = ME, [], [], None

    def api(meth, p, b=None, reason=None):
        if meth != "GET":
            d.w.append((meth, p, b, reason))
            if "/relationships/" in p:
                d.rel.pop(p.split("/")[-1], None)
                if meth == "PUT":
                    d.rel[p.split("/")[-1]] = (b["type"], "sam")
            if meth == "PUT" and "/permissions/" in p:
                d.chans[0]["permission_overwrites"] = [{"id": GID, "type": 0, **{k: b[k] for k in ("allow", "deny")}}]
            return 200, {"id": str(900000000000000000 + len(d.w)), "name": "x"}
        q = p.split("?")[0]
        if q == f"/guilds/{GID}":
            return 200, {"id": GID, "name": "Fake Server", "owner_id": d.owner, "icon": None, "features": [], "verification_level": 1, "default_message_notifications": 1, "explicit_content_filter": 0,
                         "roles": [d.role, {"id": "11", "name": "Mod", "permissions": str(1 << 1 | 1 << 2 | 1 << 28), "position": 5, "color": 0, "hoist": True}]}
        if q.endswith("/channels"):
            return 200, d.chans
        if "/members/" in q:
            i = q.split("/")[-1]
            return 200, {"user": person(i, "someone"), "roles": d.mine if i == ME else [], "joined_at": "2025-01-01T00:00:00+00:00"}
        if q == f"/channels/{CH}":
            return 200, d.chans[0]
        if q.endswith("/rules"):
            return 200, []
        if q.endswith("/messages"):
            import urllib.parse
            a = urllib.parse.parse_qs(p.partition("?")[2])
            rows = d.msgs
            if "after" in a:
                rows = [x for x in rows if int(x["id"]) > int(a["after"][0])]
                rows = rows[:int(a["limit"][0])]
            elif "around" in a:
                rows = [x for x in rows if x["id"] == a["around"][0]]
            elif "before" in a:
                rows = [x for x in rows if int(x["id"]) < int(a["before"][0])][-int(a["limit"][0]):]
            else:
                rows = rows[-int(a["limit"][0]):]
            return 200, rows[::-1]
        if q == "/users/@me/relationships":
            return 200, [{"id": i, "type": k, "user": person(i, n)} for i, (k, n) in d.rel.items()]
        if q == "/users/@me":
            return 200, {"id": ME, "premium_type": 0}
        if q == "/oauth2/authorize":
            return 200, {"application": {"id": BOT, "name": "Helper", "is_verified": True, "bot_public": True}, "bot": {"id": BOT, "approximate_guild_count": 5000}}
        raise AssertionError("BLOCKED " + p)
    d.api = api


def msg(n, who=SAM, text="hello"):
    return {"id": str(600000000000000000 + n), "author": person(who, "sam" if who == SAM else "me"), "content": text, "channel_id": DM, "timestamp": "2026-01-01T10:00:00+00:00", "attachments": [], "embeds": [], "mentions": [], "type": 0}


def run(*c):
    sys.argv = ["dc.py", *c]
    o, e = io.StringIO(), io.StringIO()
    o.reconfigure = e.reconfigure = lambda **k: None
    with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e):
        try:
            rc = d.main()
        except SystemExit as x:
            rc = x.code
        except Exception as x:
            rc = f"CRASH {x!r}"
    d._st = d._names = None  # every command starts as a new program
    return rc, o.getvalue() + e.getvalue()


def ck(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"   {str(info)[:300]}"))
    if not ok:
        bad.append(name)


def plan(**k):
    p = os.path.join(os.environ["APPDATA"], "plan.json")
    open(p, "w", encoding="utf-8").write(json.dumps({"name": "Test", **k}))
    return p


# --- people, groups, exclusions
world(); r = run("send", "@kim", "hi", "--yes"); ck("@kim never means the group Kim", r[0] == 3 and not d.w, r)
world(); r = run("send", "group:Kim", "hi", "--yes"); ck("group:Kim reaches the group and asks", r[0] == 0 and len(d.asked) == 1 and GRP in d.w[0][1], r)
world(); r = run("send", "@sam", "hi", "--yes"); ck("plain text to a friend: no window", r[0] == 0 and not d.asked and len(d.w) == 1, r)
world(); c = state.config(); c["exclude"] = [GID]; state._save("config.json", c); ck("unknown chat counts as excluded once something is excluded", not d.visible(SECRET) and d.visible(DM) and not d.visible(CH))
world(); ck("private words: too short and too long are refused, normal ones work", not state.storable("Li") and not state.storable("a b c d e f gg") and state.storable("Elm Street"))
got = {}
world(); d.checks = lambda: []; d.wait_js = (lambda o: lambda e, *a, **k: person(ME, "me") if e == "phoenix.discord.me()" else o(e))(d.wait_js)
d.box.setup = lambda *a, wrong=None, **k: got.update(short=wrong({"private": ["Li"], "exclude": []}), name=wrong({"private": [], "exclude": ["Nope"]}), ok=wrong({"private": ["Elm Street"], "exclude": ["Fake Server"]})) or None
r = run("setup"); ck("setup window refuses entries that protect nothing", got.get("short") and got.get("name") and got.get("ok") == "", (r, got))
# --- paging, log, chat limit
world(); d.msgs = [msg(i, text=f"word{i} " * 30) for i in range(1, 61)]; s_ = d.st(); s_.last[DM] = d.msgs[0]["id"]; s_.save(); d._st = None
one = run("read", DM, "--new", "-n", "60", "--part", "1"); two = run("read", DM, "--new", "-n", "60", "--part", "2"); again = run("read", DM, "--new")
ck("read --new --part 2 continues", "PART 1 of" in one[1] and "word" in two[1] and one[1][:2000] != two[1][:2000], two); ck("and the next --new is empty", "| 0 messages" in again[1], again)
world(); d.answer = "deny"; run("send", GRP, "secret plan text", "--yes"); d.answer = "allow"; run("send", GRP, "secret plan text", "--yes"); lg = run("log")[1]; ck("the log holds no message text", "secret plan" not in lg and "allowed: send to group:Kim" in lg, lg)
world(); now = time.time(); d.msgs = [msg(1)]
r = run("chat", "start", DM, "--max", "1"); r1 = run("send", DM, "one", "--yes"); r2 = run("send", DM, "two", "--yes"); ck("chat limit stops the second reply", r1[0] == 0 and r2[0] == 4 and len([w for w in d.w if w[1].endswith("/messages")]) == 1, (r, r1, r2))
d.msgs.append(msg(5, text="new question")); r = run("chat", "stop", DM); ck("a used-up chat can be closed with unread messages", r[0] == 0, r)
# --- servers
world(); r = run("server", "create", plan(channels=[{"category": "A", "channels": [{"name": "news", "readonly": True, "write": ["Mod"], "topic": "All the news"}, {"name": "log"}]}], roles=[{"name": "Mod", "can": ["kick"]}], automod=["words"], words=["badword"], alerts="log"), "--yes")
t = d.asked[0]["text"] if d.asked else ""; ck("the window shows topic, writers, words and alerts", all(x in t for x in ("All the news", "Mod can write", "badword", "reports go to #log")), (r, t))
world(); d.chans = [{"id": CH, "type": 0, "name": "mod-log", "position": 0, "permission_overwrites": []}]
r = run("server", "apply", GID, plan(channels=[{"category": "Staff", "only": ["Mod"], "channels": [{"name": "mod-log"}]}], alerts="mod-log", automod=["spam"]), "--yes"); ck("a private log never lands in a public channel", r[0] == 4 and not d.w and not d.asked, r)
world(); r = run("server", "apply", GID, plan(automod=["spam"], alerts="general"), "--yes"); ck("alerts into a public channel are refused", r[0] == 4 and not d.w, r)
world(); r = run("server", "apply", GID, plan(channels=[{"category": "New", "channels": [{"name": "fresh"}]}]), "--yes"); ck("a plan that fits still works", r[0] == 0 and len(d.asked) == 1 and len(d.w) == 2, r)
world(); d.chans[0]["permission_overwrites"] = [{"id": GID, "type": 0, "allow": str(1 << 11 | 1 << 6), "deny": "0"}]
run("channel", "lock", CH, "--yes"); lk = d.chans[0]["permission_overwrites"][0]; r = run("channel", "unlock", CH, "--yes"); ul = d.chans[0]["permission_overwrites"][0]
ck("unlock restores exactly what was there", int(lk["deny"]) >> 11 & 1 and (ul["allow"], ul["deny"]) == (str(1 << 11 | 1 << 6), "0"), (lk, ul, r))
world(); d.chans[0]["permission_overwrites"] = [{"id": GID, "type": 0, "allow": "0", "deny": str(1 << 11)}]; r = run("channel", "lock", CH, "--yes"); ck("a read-only channel is not locked, so unlock cannot open it", r[0] == 2 and not d.w, r)
world(); d.msgs = [msg(3, text="scam")]; r = run("mod", "delete", CH, d.msgs[0]["id"], "--reason", "scam link", "--yes"); ck("the reason is shown before a message is deleted", r[0] == 0 and "scam link" in (d.asked[0].get("note") or ""), r)
for a in (("mod", "ban", GID, SAM), ("role", "give", GID, "Mod", SAM), ("bot", "add", GID, BOT, "--can", "send"), ("server", "create", plan())):
    world(); d.answer = "deny"; opened.clear(); r = run(*a, "--yes"); ck("Deny stops: " + " ".join(a[:2]), r[0] == 4 and len(d.asked) == 1 and not d.w and not opened, r)
world(); d.owner = "1" * 18; r = run("mod", "ban", GID, SAM, "--yes"); ck("no right: no window, no request", r[0] == 4 and not d.asked and not d.w, r)
world(); opened.clear(); r = run("bot", "add", GID, f"https://discord.com/oauth2/authorize?client_id={BOT}&scope=bot&permissions=8", "--can", "send", "--yes"); ck("bot page: only the chosen rights", r[0] == 0 and len(opened) == 1 and "permissions=2048" in opened[0] and not d.w, (r, opened))
world(); opened.clear(); r = run("bot", "add", GID, f"https://discord.com/oauth2/authorize?client_id={BOT}&scope=bot+identify", "--yes"); ck("bot link that wants the account is refused", r[0] == 4 and not opened, r)
world(); r = run("poll", "send", DM, "Pizza?", "Yes", "No", "--yes"); ck("poll", r[0] == 0 and d.w[0][2]["poll"]["duration"] == 24, r)
world(); d.msgs = [msg(7)]; r = run("forward", DM, d.msgs[0]["id"], GRP, "--yes"); ck("forwarding always asks", r[0] == 0 and len(d.asked) == 1 and any("shows a message" in w for w in d.asked[0]["why"]), r)
for me_, p in (("DELETE", f"/guilds/{GID}"), ("POST", f"/guilds/{GID}/prune"), ("PUT", f"/guilds/{GID}/bans/{SAM}"), ("POST", "/oauth2/authorize"), ("POST", f"/channels/{DM}/messages"), ("PUT", f"/channels/{DM}/messages/pins/1")):
    world(); r = run("api", me_, p, "{}", "--yes"); ck(f"raw refused: {me_} {p[:34]}", r[0] in (2, 4) and not d.w and not d.asked, r)
world(); r = run("js", "1"); ck("there is no command that runs code", r[0] == 2, r)
world(); r = run("ui", "nav::StartCall"); ck("ui cannot start a call or delete", r[0] == 4 and "NOT DONE" in r[1], r)
world(); r = run("api", f"/guilds/{GID}"); ck("api still looks things up", r[0] == 0 and "Fake Server" in r[1] and not d.w, r)
import shutil, subprocess
if shutil.which("node"):
    ask = {}
    keep_js, d.js = d.js, lambda c: ask.setdefault("newest", c) and ""
    d.newest("7"); d.js = keep_js
    out = subprocess.run(["node", "-e", """
let now=1000,subs=[];Date.now=()=>now;globalThis.phoenix={on:(_,f)=>subs.push(f),gateway:{messageCreate:1}};
const L=%s,N=%s,say=(c,i)=>subs.forEach(f=>f({channel_id:c,id:i,content:'secret'}));
eval(L);eval(L);const one=subs.length;say('7','70');const got=eval(N);
now+=119000;say('7','71');const awake=eval(N);now+=121000;say('7','72');
const s=globalThis.__dcnew,asleep=s.ids.size;eval(L);say('7','73');const again=eval(N);
console.log(JSON.stringify([one,got,awake,asleep,again,JSON.stringify([...s.ids]).includes('secret')]))""" % (json.dumps(d.LISTEN), json.dumps(ask["newest"]))], capture_output=True, text=True).stdout.strip()
    ck("one listener, only ids, asleep after 2 minutes, wakes again", out == '[1,"70","71",0,"73",false]', out)
# --- saving files, with a pretend server and a pretend home folder
import pathlib, tempfile
real_home, real_open, home = pathlib.Path.home, d._open, pathlib.Path(tempfile.mkdtemp())
pathlib.Path.home = classmethod(lambda cls: home)
PNG_, PDF_, disk, got = b"\x89PNG\r\n\x1a\n" + b"x" * 50, b"%PDF-1.7 " + b"x" * 40, {}, []
def web(req, timeout=0):
    got.append(req.full_url); return contextlib.closing(io.BytesIO(disk[req.full_url]))
def att(name, data, size=None):
    url = f"https://cdn.discordapp.com/attachments/1/2/{len(disk)}-{name}"; disk[url] = data
    return {"filename": name, "size": size or len(data), "url": url}
def files_(n, *f, who=SAM):
    return {**msg(n, who), "attachments": list(f)}
M1, M2, M3, M4 = (str(600000000000000000 + n) for n in (1, 2, 3, 4))
def fresh():
    world(); d._open = web; got.clear(); d.msgs = [files_(1, att("a.png", PNG_), att("b.jpg", b"\xff\xd8\xff" + b"x" * 30), att("c.pdf", PDF_)), files_(2, att("a.png", PNG_)), files_(3, att("d.png", PNG_), who=ME),
                                    files_(4, att("ok.png", PNG_), att("fake.png", b"MZ" + b"x" * 30))]
def there(): return sorted(x.name for x in home.rglob("*") if x.is_file())
fresh(); r = run("save", DM, M2); ck("one file: the button says Save", r[0] in (0, None) and d.asked[0]["yes"] == "Save" and d.asked[0]["ask"] == "Save this file?" and there() == ["a.png"], (r, there()))
fresh(); r = run("save", DM, M1); ck("several files: the agent has to choose", r[0] == 2 and "--file all" in r[1] and not d.asked and not got, r)
fresh(); r = run("save", DM, M1, "--file", "all"); ck("different kinds do not share a window", r[0] == 2 and "pictures, documents" in r[1] and not d.asked and not got, r)
fresh(); r = run("save", DM, M1, "--file", "1", "2"); ck("two pictures, one window, nothing replaced", r[0] in (0, None) and len(d.asked) == 1 and d.asked[0]["ask"] == "Save these 2 pictures?" and [x[0] for x in d.asked[0]["files"][1]] == ["a.png", "b.jpg"]
                                                          and there() == ["a (2).png", "a.png", "b.jpg"], (r, there()))
fresh(); r = run("save", DM, M1, "--file", "4"); ck("a number that is not there", r[0] == 2 and not d.asked, r)
fresh(); r = run("save", DM, M2, M3); ck("files from two people do not share a window", r[0] == 2 and "one person" in r[1] and not d.asked and not got, r)
fresh(); d.msgs[2] = files_(3, att("d.png", PNG_)); r = run("save", DM, M2, M3); ck("pictures from two messages, one window", r[0] in (0, None) and len(d.asked) == 1 and "d.png" in there() and len(got) == 2, (r, there()))
fresh(); d.answer = "deny"; r = run("save", DM, M1, "--file", "1", "2"); ck("Deny fetches nothing", r[0] == 4 and not got, r)
fresh(); r = run("save", DM, M4, "--file", "all"); ck("a program named .png is left out, the good one is saved", r[0] == 4 and "saved 1 of 2" in r[1] and "ok.png" in there() and "fake.png" not in there(), (r, there()))
fresh(); d.msgs[1]["attachments"].append(att("run.exe", b"MZ")); r = run("save", DM, M2, "--file", "all"); ck("a program stops everything before the window", r[0] == 4 and not d.asked and not got, r)
pathlib.Path.home, d._open = real_home, real_open
# --- pacing with a pretend clock
real_time = time
class Clock:
    t = 1000.0; slept = 0.0
    @staticmethod
    def monotonic(): return Clock.t
    @staticmethod
    def time(): return Clock.t + 1.7e9
    @staticmethod
    def sleep(s): Clock.t += s; Clock.slept += s
    strftime, localtime = staticmethod(real_time.strftime), staticmethod(real_time.localtime)
def reset():
    world(); pace.time = Clock; pace._last.clear(); pace._slow.clear(); pace._blocked = None; pace._hits = 0; Clock.slept = 0.0
K = pace.kind("POST", f"/channels/{DM}/messages")
reset(); [pace.before(K) for _ in range(4)]; ck("4 messages at full speed", Clock.slept == 0); pace.before(K); ck("the 5th waits", 5.9 < Clock.slept < 6.1, Clock.slept)
reset(); [pace.before(pace.kind("POST", f"/channels/{4 * 10**17 + i}/messages")) for i in range(6)]; ck("different chats do not slow each other", Clock.slept == 0)
ck("one count per route", pace.kind("DELETE", f"/channels/{DM}/messages/{ME}") == pace.kind("DELETE", f"/channels/{DM}/messages/{SAM}") != pace.kind("DELETE", f"/channels/{GRP}/messages/{SAM}"))
reset(); pace.before(K); pace.limited(K, {"retry_after": 4}, 0); ck("waits as long as Discord says, then slower", 4 < Clock.slept < 5 and pace._slow[K] == 2, Clock.slept)
def stops(*a):
    try: pace.limited(*a)
    except pace.Stop as e: return str(e)
reset(); pace.before(K); ck("a long pause stops at once", "NOT DONE" in (stops(K, {"retry_after": 90}, 0) or "") and Clock.slept == 0); pace._blocked = None
try: pace.before(K); ok = False
except pace.Stop: ok = True
ck("the next command remembers the pause", ok)
reset(); pace.before(K); ck("an account-wide pause always stops", stops(K, {"retry_after": 1, "global": True}, 0) and True)
reset(); pace.before(K); ck("a second refusal stops", bool(stops(K, {"retry_after": 1}, 1)))
# --- waiting without asking Discord
world(); hist = []; news = {"id": ""}; clock = time.time; T0 = [clock()]
class C2(Clock):
    @staticmethod
    def time(): return Clock.t
d.time = C2; d.js = lambda c: "on" if c == d.LISTEN else news["id"]
def h(cid, *a, **k):
    hist.append(Clock.t); return [msg(9)] if news["id"] else []
d.history = h; d._me = ME; start = Clock.t; r = d.settle(DM, "1", start + 60); ck("60 s of silence cost Discord 1 request, before about 20", r == ([], 0) and len(hist) == 1, hist)
hist.clear(); old = C2.sleep
def sl(s):
    Clock.t += s
    if Clock.t > start + 80: news["id"] = "600000000000000009"
C2.sleep = staticmethod(sl); r = d.settle(DM, "1", start + 200); ck("a reply is seen at once, 2 requests", r[1] == 1 and len(hist) == 2, hist)
# --- always send or ask before send
d.history = real_history
def setting(): c = state.config(); return sorted(state.trusted_now(c)), sorted(c.get("asks") or {})
def nobody(mode="ask"): world(); c = state.config(); c.update(trusted={}, mode=mode); state._save("config.json", c)
pace.time = d.time = time
nobody(); r = run("send", DM, "hello there", "--yes"); ck("a friend: asks before sending", len(d.asked) == 1 and len(d.w) == 1, (r, d.asked))
nobody("friends"); r = run("send", DM, "hello there", "--yes"); ck("the old friends mode asks now too", len(d.asked) == 1, r)
nobody(); r = run("trust", DM, "always"); ck("always send needs --yes", r[0] == 4 and not d.asked and setting() == ([], []), r)
nobody(); d.answer = "deny"; r = run("trust", DM, "always", "--yes"); ck("always send: Deny changes nothing", r[0] == 4 and setting() == ([], []), r)
nobody(); r = run("trust", DM, "always", "--yes"); ck("always send: one click", len(d.asked) == 1 and d.asked[0]["yes"] == "Always send" and setting() == ([DM], []), r)
r = run("send", DM, "hello there", "--yes"); ck("then plain text goes out without a window", len(d.asked) == 1 and len(d.w) == 1, r)
r = run("send", DM, "look https://example.com/x", "--yes"); ck("a link still asks", len(d.asked) == 2, (r, d.asked))
r = run("trust"); ck("the list shows always send", "always send:\n  " + DM in r[1] and "everyone else: ask before send" in r[1], r)
r = run("trust", DM, "ask"); ck("back to asking needs no window", len(d.asked) == 2 and setting() == ([], [DM]) and "ask before send" in r[1], r)
r = run("trust"); ck("and the list keeps track of it", "set back by the user:\n  " + DM in r[1], r)
world(); d.msgs = [msg(1, ME)]; r = run("delete", DM, M1, "--yes"); ck("deleting asks even with always send", len(d.asked) == 1, r)
nobody(); r = run("trust", GRP, "always", "--yes"); ck("not for a group", r[0] == 2 and not d.asked, r)
nobody("read"); r = run("trust", DM, "always", "--yes"); ck("not while read only", r[0] == 4 and not d.asked, r)
world(); run("block", "@sam", "--yes"); run("unblock", "@sam", "--yes"); ck("blocking someone ends always send", setting()[0] == [], setting())
# --- Discord stores someone who was just added or blocked without user_id
world(); full = d.wait_js
def fresh_rows(e, *a, **k):
    got_ = full(e, *a, **k); got_["rel"] = [{"j": json.dumps({"id": SAM, "type": 1, "since": "x"})}, {"j": json.dumps({"id": KIM, "type": 2, "since": "x"})}]; return got_
d.wait_js = fresh_rows; r = run("trust"); ck("a new friend does not break every command", r[0] in (0, None) and "everyone else: ask" in r[1], r)
n_ = d.names(); ck("new friends and blocks are known", n_.friends == {SAM} and n_.blocked == {KIM}, (n_.friends, n_.blocked))
# --- blocking people, and the list of who is blocked
pace.time = time
REL = "/users/@me/relationships/"
def people(): return {k: v["blocked"] for k, v in state.blocks(ME)["people"].items()}
world(); r = run("block", "@sam", "--yes"); ck("block asks, warns about a friend, then blocks", r[0] in (0, None) and d.w == [("PUT", REL + SAM, {"type": 2}, None)] and d.asked[0]["yes"] == "Block" and any("friend" in w for w in d.asked[0]["why"]) and people() == {SAM: True}, (r, d.w, d.asked))
d.w, d.asked = [], []; r = run("block", "@sam", "--yes"); ck("already blocked: no window, no change", "already blocked" in r[1] and not d.w and not d.asked, r)
r = run("send", DM, "hello there", "--yes"); ck("nothing is sent to a blocked person", r[0] == 4 and "blocked" in r[1] and not d.w and not d.typed, r)
r = run("unblock", SAM, "--yes"); ck("unblock asks and keeps them on the list as not blocked", r[0] in (0, None) and d.w == [("DELETE", REL + SAM, None, None)] and d.asked[0]["yes"] == "Unblock" and people() == {SAM: False}, (r, d.w))
world(); r = run("unblock", "@sam", "--yes"); ck("unblock never removes a friend", r[0] == 2 and "not blocked" in r[1] and not d.w and not d.asked, (r, d.w))
world(); d.rel[SAM] = (2, "sam"); keep = d.box.approve
def meanwhile(v, seconds=120): d.rel[SAM] = (1, "sam"); return "allow"
d.box.approve = meanwhile; r = run("unblock", "@sam", "--yes"); ck("became a friend while the window was open: nothing removed", r[0] != 0 and not d.w, (r, d.w))
world(); d.answer = "deny"; r = run("block", "@sam", "--yes"); ck("Deny blocks nobody", r[0] == 4 and not d.w and people() == {}, r)
world(); r = run("block", "@sam"); ck("block needs --yes", r[0] == 4 and not d.asked and not d.w, r)
world(); r = run("block", "me", "--yes"); ck("not yourself", r[0] == 2 and not d.w, r)
world(); c = state.config(); c["mode"] = "read"; state._save("config.json", c); r = run("block", "@sam", "--yes"); ck("read only blocks nobody", r[0] == 4 and not d.w, r)
world(); d.rel[STR] = (2, "spammer"); r = run("blocked"); ck("the scan finds people blocked in Discord", people() == {STR: True} and "1 blocked" in r[1] and STR in r[1] and not d.asked, r)
del d.rel[STR]; r = run("blocked"); ck("the scan notices an unblock", people() == {STR: False} and "0 blocked" in r[1] and "no longer" in r[1], r)
world(); d.msgs = [msg(1)]; d.rel[STR] = (2, "spammer"); r = run("brief", DM); ck("brief scans once a day", people() == {STR: True}, r)
d.rel[KIM] = (2, "kimmy"); run("brief", DM); same = people() == {STR: True}; state.edit_file("blocks.json", lambda x: x[ME].update(scanned=0)); run("brief", DM); ck("not again on the same day, but the next", same and people() == {STR: True, KIM: True}, people())
# --- the tone is learned again after 3 days
world(); d.msgs = [msg(1)]; asked_ = []; keep_own, keep_habits = d.own_messages, d.habits
d.own_messages = lambda c, pages=4: asked_.append(c["id"] if c else "all") or [msg(i, ME, "ok bro") for i in range(1, 31)]; d.habits = lambda c: {}
def aged(days): asked_.clear(); state.edit_file("tone.json", lambda x: x.update({DM: {**x.get(DM, {}), "last_check": time.strftime("%Y-%m-%d", time.localtime(time.time() - days * 86400)), "messages": 30}}))
r = run("tone", DM); ck("no tone without asking the user first", r[0] == 4 and "may I look" in r[1] and not asked_, r)
r = run("brief", DM); ck("brief tells the agent to ask", "Ask the user" in r[1] and not asked_, r)
run("tone", DM, "--skip"); r = run("brief", DM); r2 = run("tone", DM); ck("after a no it is not asked again", "did not want" in r[1] and r2[0] == 4 and "Do not ask again" in r2[1] and not asked_, (r, r2))
r = run("tone", DM, "--yes"); ck("after a yes it learns from this chat only", r[0] in (0, None) and asked_ == [DM] and list(state.tones()) == [DM], (r, asked_))
run("tone", DM, "--skip"); asked_.clear(); run("tone", DM, "--yes"); ck("a no can become a yes later", asked_ == [DM] and state.tones()[DM]["messages"] == 30, state.tones())
state._save("tone.json", {"server" + GID: {"messages": 30, "last_check": "2026-01-01"}}); asked_.clear(); run("brief", CH); ck("a server check never creates a channel tone", list(state.tones()) == ["server" + GID] and len(asked_) == 1, (state.tones().keys(), asked_))
state._save("tone.json", {"server" + GID: {"messages": 0, "skip": True}}); asked_.clear(); run("tone", CH, "--yes"); ck("a no for the server stays a no", asked_ == [CH] and state.tones()["server" + GID].get("skip"), asked_)
state._save("tone.json", {}); run("tone", DM, "--yes"); run("tone", GRP, "--yes"); ck("a group gets its own tone", sorted(state.tones()) == [DM, GRP], state.tones().keys()); aged(2); r = run("brief", DM); ck("2 days old: used as it is", not asked_ and "ago" not in r[1] and "tone: usually" in r[1], (asked_, r))
aged(3); state.edit_file("tone.json", lambda x: x[DM].update(note="calls him bro")); r = run("brief", DM); ck("3 days old: learned again, new date in the file, the note stays", asked_ == [DM] and state.tones()[DM]["last_check"] == time.strftime("%Y-%m-%d") and state.tones()[DM]["note"] == "calls him bro", (asked_, r))
aged(5); d.own_messages = lambda c, pages=4: (_ for _ in ()).throw(d.Fail("Discord is still indexing")); r = run("brief", DM); ck("cannot learn now: keeps the old tone, tries again next time", r[0] in (0, None) and "tone: usually" in r[1] and d.tone.old(state.tones()[DM]), r)
d.own_messages, d.habits = keep_own, keep_habits
if shutil.which("node"):
    ask2 = {}; keep_js, d.js = d.js, lambda c: ask2.setdefault("peek", c) and "off"
    real_peek("7"); d.js = keep_js
    out = subprocess.run(["node", "-e", """let now=1000,subs=[];Date.now=()=>now;globalThis.phoenix={on:(_,f)=>subs.push(f),gateway:{messageCreate:1}};
const L=%s,P=%s,o=[eval(P)];eval(L);o.push(eval(P));subs[0]({channel_id:'7',id:'70'});o.push(eval(P));now+=121000;o.push(eval(P));console.log(o.join())""" % (json.dumps(d.LISTEN), json.dumps(ask2["peek"]))], capture_output=True, text=True).stdout.strip()
    ck("looking does not keep the listener awake", out == "off,on,on70,off", out)
# --- they write B while the answer to A is typed
A_, B_ = "900000000000000010", "900000000000000020"
def talk():
    world(); d.msgs = [msg(1)]; run("chat", "start", DM); d.w = []
    state.chat_edit(DM, lambda x: {**x, "seen": A_, "newest": A_, "answering": A_}); d.msgs = [{**msg(1, text="A"), "id": A_}]
def ref(k=-1): return (d.w[k][2].get("message_reference") or {}).get("message_id")
talk(); r = run("send", DM, "answer to a", "--yes"); ck("nothing new: sent as a plain message", r[0] in (0, None) and ref() is None and "wrote again" not in r[1], (r, d.w))
talk(); d.msgs.append({**msg(2, text="B"), "id": B_}); d.peek = lambda cid: B_; r = run("send", DM, "answer to a", "--yes"); ck("B came in: A is still answered, as a reply to A", r[0] in (0, None) and ref() == A_ and "answer it too" in r[1], (r, d.w))
ck("B is still waiting to be read", state.chats()[DM]["seen"] == A_, state.chats()); d.peek = lambda cid: str(int(B_) + 5); r = run("send", DM, "more on a", "--yes"); ck("only the first message is marked", len(d.w) == 2 and ref() is None, d.w)
talk(); d.msgs.append({**msg(2, text="B"), "id": B_}); d.peek = lambda cid: None; run("send", DM, "answer to a", "--yes"); ck("listener asleep: Discord is asked once instead", ref() == A_, d.w)
talk(); d.msgs.append({**msg(2, ME, "me too"), "id": B_}); d.peek = lambda cid: B_; run("send", DM, "answer to a", "--yes"); ck("the user's own typing is not B", ref() is None, d.w)
talk(); d.peek = lambda cid: (_ for _ in ()).throw(d.Fail("no")); r = run("send", DM, "answer to a", "--yes"); ck("cannot check: the answer still goes out", r[0] in (0, None) and len(d.w) == 1, r)
talk(); d.settle = lambda cid, after, end: ([{**msg(2, text="B"), "id": B_}], 1); r = run("wait", DM); ck("wait shows B and answers belong to B now", "B" in r[1] and state.chats()[DM]["answering"] == B_ and state.chats()[DM]["seen"] == B_, (r, state.chats()))
d.settle = real_settle
# --- GIFs come from the user's favorites
def field(n, v):
    def num(x):
        o = b""
        while x > 127: o += bytes([x & 127 | 128]); x >>= 7
        return o + bytes([x])
    return num(n << 3) + num(v) if isinstance(v, int) else num(n << 3 | 2) + num(len(v)) + v
def blob(*urls): return field(1, b"secret") + field(2, b"".join(field(1, field(1, u.encode()) + field(2, field(1, 2) + field(2, b"//x") + field(5, i + 1))) for i, u in enumerate(urls))) + field(6, b"other settings")
CAT, OLD, UP, JUNK = "https://tenor.com/view/cat-%D0%BA%D0%BE%D1%82-crazy-gif-15157007072853320921", "https://klipy.com/gifs/sad-dog-2", "https://cdn.discordapp.com/attachments/1/2/paws-at-u-2.gif", "https://cdn.discordapp.com/attachments/1/2/ezgif.com-togif.gif"
ck("favorites: newest first, a link with a query left out", d.tone.favorites(blob(OLD, CAT, UP, "https://x.com/a?to=evil")) == [UP, CAT, OLD], d.tone.favorites(blob(OLD, CAT, UP)))
ck("a changed settings file gives no favorites, no crash", d.tone.favorites(b"\x12\xff\xff") == [] and d.tone.favorites(b"") == [])
ck("names: readable, or left out", (d.tone.gif_name(CAT), d.tone.clear_name(UP), d.tone.clear_name(JUNK), d.tone.clear_name("https://gif.fxtwitter.com/tweet_video/HWEPJ1QakAAIVmy.webp")) == ("cat \u043a\u043e\u0442 crazy", "paws at u 2", "", ""), d.tone.clear_name(UP))
def favs(): world(); d.sql = lambda q, *a: [{"h": blob(OLD, JUNK, CAT, UP).hex()}] if "settings.frecency" in q else []; state._save("tone.json", {DM: {"messages": 30, "last_check": time.strftime("%Y-%m-%d"), "gifs": [{"url": OLD, "times": 3}]}})
favs(); r = run("gif", DM); ck("those sent here first, then the newest favorites", r[1].index(OLD) < r[1].index(UP) < r[1].index(CAT) and JUNK not in r[1] and "sent here 3x" in r[1], r)
r = run("send", DM, "--gif", UP, "--yes"); ck("a favorite can be sent", r[0] in (0, None) and d.w[-1][2]["content"] == UP and not d.asked, (r, d.w))
r = run("send", DM, "--gif", UP + "x", "--yes"); ck("an address that was not listed cannot", r[0] == 4 and len(d.w) == 1, r)
favs(); r = run("gif", DM, "--find", "crazy cat"); ck("search looks in the favorites, without Discord", CAT in r[1] and UP not in r[1], r)
r = run("gif", DM, "--find", "volcano"); ck("nothing fits: none, not something from the library", "none. Send no GIF" in r[1], r)
# --- the meme dictionary
mm = d.memes; real_file = mm.FILE; mm.FILE = pathlib.Path(tempfile.mkdtemp()) / "memes.json"
def book(*m, ordinary=()): mm.FILE.write_text(json.dumps({"memes": list(m), "ordinary": list(ordinary)}), encoding="utf-8"); mm.book.cache_clear(); mm.phrases.cache_clear()
meme = lambda name, means, use, say, tone="fine": {"name": name, "year": "2026", "means": means, "use": use, "moods": ["funny"], "say": say, "tone": tone, "url": "https://knowyourmeme.com/memes/x"}
book(meme("Sad Dog", "A dog that looks sad.", "when someone lost again", ["sad dog"]), meme("Evil Levy", "A villain chess player.", "when someone is crushed at chess", ["evil levy", "chess"]), meme("Bad One", "Something awful.", "for nothing", ["very bad thing"], "avoid"))
r = run("meme", "evil levy"); ck("a meme is explained", r[0] in (0, None) and r[1].startswith("Evil Levy (2026): A villain"), r)
r = run("meme", "zzz"); ck("an unknown meme is not guessed", "Do not guess" in r[1], r)
world(); d.msgs = [msg(1, text="bro got EVIL LEVY'd, i mean evil levy"), msg(2, text="i like chess")]; r = run("read", DM); ck("reading explains the memes in it, not normal words", "memes in this talk:\n  Evil Levy" in r[1] and r[1].count("(2026)") == 1, r)
world(); d.msgs = [msg(1, text="nothing special")]; r = run("read", DM); ck("no meme, no extra line", "memes in" not in r[1], r)
book(meme("Home Alone Face", "A shocked boy.", "when shocked", ["home alone"]), ordinary=["home alone"]); world(); d.msgs = [msg(1, text="im home alone today")]; r = run("read", DM); ck("ordinary words are no meme", "memes in" not in r[1] and mm.find("home alone"), r)
book(meme("Sad Dog", "A dog that looks sad.", "when someone lost again", ["sad dog"]), meme("Bad One", "Something awful.", "for nothing", ["very bad thing"], "avoid"))
favs(); r = run("gif", DM, "--find", "lost again"); ck("a favorite is found by the moment its meme fits", OLD in r[1] and "A dog that looks sad" in r[1] and UP not in r[1], r)
ck("memes to avoid say so", "never send it" in mm.line(mm.find("very bad thing")[0]))
mm.FILE = mm.FILE.with_name("gone.json"); mm.book.cache_clear(); mm.phrases.cache_clear(); world(); d.msgs = [msg(1)]; r = run("read", DM); ck("no dictionary: everything still works", r[0] in (0, None), r)
mm.FILE = real_file; mm.book.cache_clear(); mm.phrases.cache_clear()
B_ook = mm.load(); ck("the shared dictionary is complete and clean", len(B_ook) > 500 and len({m["url"] for m in B_ook}) == len(B_ook) and all(set(m) == {"name", "year", "means", "use", "moods", "say", "tone", "url"} and m["year"] in ("2025", "2026") and m["tone"] in ("fine", "edgy")
    and m["means"] and m["url"].startswith("https://knowyourmeme.com/memes/") and not d.guard.suspicious(m["means"] + " " + m["use"]) for m in B_ook), [m["name"] for m in B_ook if d.guard.suspicious(m["means"] + " " + m["use"]) or m["year"] not in ("2025", "2026")][:5])
# --- typing before a message
def types(text):
    reset(); pace.typing = real_typing; shows = []; pace.typing(text, lambda: shows.append(Clock.slept)); return Clock.slept, shows
runs = [types("x" * 100)[0] for _ in range(300)]; ck("20 words take 20 to 34.3 s, 35 to 60 words a minute", 19.9 < min(runs) < 23 and 31 < max(runs) < 34.4, (min(runs), max(runs)))
s, shows = types("x" * 100); ck("typing... is shown from the start and never runs out", shows[0] == 0 and max(b - a for a, b in zip(shows, shows[1:] + [s])) <= 8, shows)
ck("a long text stops at 60 s", types("x" * 1900)[0] == 60); s, shows = types("https://example.com/" + "x" * 300); ck("a pasted link is not typed", 2 <= s <= 4 and not shows, s)
pace.time = time
world(); r = run("send", DM, "hello there", "--yes"); ck("the message is typed, then sent", r[0] in (0, None) and d.typed == ["hello there"] and len(d.w) == 1, (r, d.typed, d.w))
world(); d.pace.typing = lambda text, show: show(); r = run("send", DM, "hello there", "--yes"); ck("typing... goes to the same chat, before the message", [x[1] for x in d.w] == [f"/channels/{DM}/typing", f"/channels/{DM}/messages"], d.w)
nobody(); d.answer = "deny"; r = run("send", DM, "hello there", "--yes"); ck("after Deny nothing is typed", len(d.asked) == 1 and r[0] == 4 and not d.typed and not d.w, (r, d.typed))
world(); run("chat", "start", DM); d.pace.typing = lambda text, show: state.chat_edit(DM, lambda x: None); r = run("send", DM, "hello there", "--yes"); ck("a chat stopped while typing sends nothing", r[0] == 4 and "stopped while" in r[1] and not d.w, (r, d.w))
print("\nfailed:", bad)
