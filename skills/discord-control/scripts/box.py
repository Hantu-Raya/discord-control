"""Windows the user sees: approve one action, and first-time setup. Uses Python's own tkinter.

They look like Discord so the user recognises the chat at once, but run outside it,
so neither a Discord bug nor a message can answer them.
"""
import base64
import sys
import time

import look
from look import AMBER, BG, BLUE, FAINT, FIELD, FONT, GREEN, GREY, HEAD, LINE, MUTED, PANEL, RED, TEXT

WIDE = 540


class NoWindow(Exception):
    pass


def _root(title):
    try:
        import tkinter as tk
    except ImportError:
        raise NoWindow("Python has no tkinter. On Linux install python3-tk. On Windows or macOS use Python from python.org.")
    try:
        root = tk.Tk()
    except tk.TclError as e:
        raise NoWindow(f"no window can be opened here ({e})")
    root.title(title)
    root.configure(bg=BG)
    root.icon = look.art(tk, root, 32, 32, BG, (BLUE, look.disc(16, 16, 15)))  # a plain blue dot instead of Tk's feather
    root.iconphoto(True, root.icon)
    root.withdraw()  # shown when it is complete
    root.attributes("-topmost", True)
    root.resizable(False, False)
    return tk, root


def _show(root):
    root.update_idletasks()
    w, h = root.winfo_reqwidth(), root.winfo_reqheight()
    root.geometry(f"+{(root.winfo_screenwidth() - w) // 2}+{max(20, (root.winfo_screenheight() - h) // 3)}")
    look.title_bar(root)
    root.deiconify()
    root.update_idletasks()
    look.title_bar(root)  # once more, in case showing it made a new frame
    root.lift()
    root.mainloop()


def _label(tk, box, text, size=10, color=TEXT, bold=False, **k):
    return tk.Label(box, text=text, font=(FONT, size, "bold" if bold else "normal"), fg=color, bg=box["bg"], justify="left", anchor="w", **k)


def _avatar(tk, box, name, png, size=40):
    """The real picture cut to a circle, or the first letter on a coloured circle."""
    back = box["bg"]
    if png:
        try:
            pic = tk.PhotoImage(master=box, data=base64.b64encode(png))
            w, h = pic.width(), pic.height()
            r = min(w, h) / 2
            for x in range(w):
                for y in range(h):
                    out = ((x + .5 - w / 2) ** 2 + (y + .5 - h / 2) ** 2) ** .5 - r + .5
                    if out > 0:  # the edge is blended with the background, so the circle is smooth
                        pic.put(look.mix("#%02x%02x%02x" % tuple(pic.get(x, y)[:3]), back, min(1, out)), to=(x, y))
            c = tk.Label(box, image=pic, bg=back, bd=0)
            c.keep = pic  # Tk drops pictures nobody holds
            return c
        except tk.TclError:
            pass
    color = (BLUE, "#eb459e", "#3ba55c", "#faa61a", "#ed4245")[sum(map(ord, name)) % 5]
    pic = look.art(tk, box, size, size, back, (color, look.disc(size / 2, size / 2, size / 2)))
    letter = next((x for x in name if x.isalnum()), "#").upper()
    c = tk.Label(box, image=pic, text=letter, compound="center", fg="white", bg=back, bd=0, font=(FONT, size // 3, "bold"))
    c.keep = pic
    return c


def _body(tk, root, box, text, color=TEXT, lines=12, strike=False, wide=54):
    """All of the text, wrapped. Returns a test for 'was it seen to the end', so nothing can hide below the edge."""
    frame = tk.Frame(box, bg=box["bg"])
    frame.pack(anchor="w", fill="x")
    t = tk.Text(frame, width=wide, height=1, wrap="word", font=(FONT, 11, "overstrike" if strike else "normal"), bg=box["bg"], fg=color, bd=0,
                highlightthickness=0, takefocus=0, cursor="arrow", spacing3=2)
    t.insert("1.0", text)
    t.config(state="disabled")
    t.pack(side="left", fill="x", expand=True)
    t.config(height=min(lines, sum(1 + len(x) // wide for x in text.split("\n"))))
    seen = []

    def fit():
        """Tk knows the real number of lines only once the window is on screen."""
        n = t.count("1.0", "end", "displaylines")
        n = (n[0] if isinstance(n, tuple) else n) or 1
        t.config(height=min(n, lines))
        if n <= lines:
            seen.append(1)
            return
        bar = tk.Canvas(frame, width=8, height=1, bg=box["bg"], highlightthickness=0, cursor="hand2")  # Tk's own bar cannot be dark
        bar.pack(side="right", fill="y", padx=(6, 0))

        def draw(top, end):
            bar.delete("all")
            size = bar.winfo_height()
            a, b = float(top) * size + 4, max(float(end) * size, float(top) * size + 24) - 4
            bar.create_line(4, a, 4, b, width=7, capstyle="round", fill=FAINT)

        def drag(e):
            top, end = t.yview()
            t.yview_moveto(e.y / max(1, bar.winfo_height()) - (end - top) / 2)

        bar.bind("<Button-1>", drag)
        bar.bind("<B1-Motion>", drag)
        bar.bind("<Configure>", lambda _: draw(*t.yview()))
        t.config(yscrollcommand=draw)
        t.scrollable = True

    t.bind("<Map>", lambda _: (t.unbind("<Map>"), root.after(60, fit)))

    def at_end():
        if getattr(t, "scrollable", False) and t.yview()[1] >= 0.999:
            seen.append(1)
        return bool(seen)
    return at_end


def _file(tk, box, name, info, kind):
    """An attachment card: symbol, name, size. Videos get a dark preview box with a play sign."""
    if kind == "video":
        film, inside = look.card(tk, box, "#000000", None, 126, 36)
        film.pack(anchor="w", pady=(6, 0))
        sign = tk.Label(inside, bd=0, bg="#000000")
        sign.pic = look.art(tk, sign, 48, 48, "#000000", (BLUE, look.disc(24, 24, 24)), ("#ffffff", lambda x, y: 18 <= x <= 35 and abs(y - 24) <= (35 - x) * .6))
        sign.config(image=sign.pic)
        sign.pack()
    out, card = look.card(tk, box, BG, LINE, 10, 8)
    out.pack(anchor="w", pady=(6, 0))
    paper = tk.Canvas(card, width=30, height=38, bg=BG, highlightthickness=0)
    paper.create_polygon(3, 2, 20, 2, 28, 10, 28, 36, 3, 36, fill="#d3d6fd", outline="")
    paper.create_polygon(20, 2, 28, 10, 20, 10, fill=BLUE, outline="")
    paper.create_text(15, 25, text=name.rsplit(".", 1)[-1][:4].upper(), font=(FONT, 6, "bold"), fill=PANEL)
    paper.pack(side="left", padx=(0, 8))
    side = tk.Frame(card, bg=BG)
    side.pack(side="left", padx=(0, 4))
    _label(tk, side, name, 11, "#5197ed", wraplength=310).pack(anchor="w")
    _label(tk, side, info, 9, MUTED, wraplength=310).pack(anchor="w")


def _message(tk, root, box, v):
    """One message the way Discord draws it."""
    back = box["bg"]
    if v.get("reply"):
        line = tk.Frame(box, bg=back)
        line.pack(fill="x", padx=(19, 0), pady=(0, 2))
        curve = tk.Label(line, bd=0, bg=back)  # from the picture up to the message it answers
        curve.pic = look.art(tk, curve, 32, 13, back, ("#4e4f57", lambda x, y: y <= 2 if x >= 7 else x <= 2 if y >= 7 else 25 <= (7 - x) ** 2 + (7 - y) ** 2 <= 49))
        curve.config(image=curve.pic)
        curve.pack(side="left", anchor="s")
        _label(tk, line, "@" + v["reply"][0], 9, MUTED, True).pack(side="left", padx=(4, 4))
        _label(tk, line, v["reply"][1][:62] + ("\u2026" if len(v["reply"][1]) > 62 else ""), 9, MUTED).pack(side="left")
    row = tk.Frame(box, bg=back)
    row.pack(fill="x")
    who, face = v["author"]
    _avatar(tk, row, who, face).pack(side="left", anchor="n", padx=(0, 14))
    col = tk.Frame(row, bg=back)
    col.pack(side="left", fill="x", expand=True)
    top = tk.Frame(col, bg=back)
    top.pack(anchor="w")
    _label(tk, top, who, 11, HEAD, True).pack(side="left")
    _label(tk, top, v.get("time") or time.strftime("Today at %H:%M"), 9, MUTED).pack(side="left", padx=(8, 0), pady=(3, 0))
    tests = []
    if v.get("old"):
        _label(tk, col, "Now:", 8, MUTED, True).pack(anchor="w")
        tests.append(_body(tk, root, col, v["old"], MUTED, 5, wide=50))
        _label(tk, col, "Will become:", 8, MUTED, True).pack(anchor="w", pady=(6, 0))
    if v.get("text"):
        tests.append(_body(tk, root, col, v["text"], strike=v.get("act") == "delete", wide=50))
    if v.get("gif"):
        out, g = look.card(tk, col, BG, LINE, 12, 8)
        out.pack(anchor="w", pady=(4, 0))
        _label(tk, g, "GIF", 8, BLUE, True).pack(anchor="w")
        _label(tk, g, v["gif"], 11, HEAD, wraplength=380).pack(anchor="w")
    if v.get("image"):
        try:
            pic = tk.PhotoImage(master=root, data=base64.b64encode(v["image"]))
        except tk.TclError:
            root.destroy()
            raise NoWindow("the image cannot be shown for approval")
        shrink = max(1, -(-pic.width() // 420), -(-pic.height() // 320))
        root.preview = pic.subsample(shrink)
        tk.Label(col, image=root.preview, bg=back, bd=0).pack(anchor="w", pady=(6, 0))
    if v.get("file"):
        _file(tk, col, *v["file"])
    if v.get("files"):  # several at once: every name can be read before the button works
        title, rows = v["files"]
        out, card = look.card(tk, col, BG, LINE, 12, 8)
        out.pack(anchor="w", pady=(6, 0))
        _label(tk, card, title, 11, HEAD, True).pack(anchor="w", pady=(0, 4))
        tests.append(_body(tk, root, card, "\n".join(f"{name}  \u00b7  {info}" for name, info in rows), "#5197ed", 10, wide=46))
    if v.get("emoji"):
        out, e = look.card(tk, col, "#2b2e52", BLUE, 8, 3)
        out.pack(anchor="w", pady=(6, 0))
        _label(tk, e, f"{v['emoji']}  1", 11, HEAD).pack()
    return lambda: all([t() for t in tests])


def approve(v, seconds=120):
    """-> "allow", "remember", "deny", "closed" or "timeout". Only a mouse click on the approving button approves.

    v: ask, yes (the approving button, "Allow" if missing), name, sub, face, why, remember, and for a message: author, text, reply, old, gif, image, emoji, act."""
    tk, root = _root("Discord assistant")
    answer = []
    tk.Frame(root, bg=BG, width=WIDE, height=1).pack()  # every window has at least this width
    _label(tk, root, v["ask"], 15, HEAD, True, wraplength=WIDE - 40).pack(anchor="w", padx=20, pady=(14, 0))
    if v.get("name"):
        head = tk.Frame(root, bg=BG)
        head.pack(fill="x", padx=20, pady=(10, 0))
        _avatar(tk, head, v["name"], v.get("face")).pack(side="left", padx=(0, 12))
        names = tk.Frame(head, bg=BG)
        names.pack(side="left", fill="x", expand=True)
        _label(tk, names, v["name"], 11, HEAD, True, wraplength=WIDE - 100).pack(anchor="w")
        _label(tk, names, v["sub"], 9, MUTED, wraplength=WIDE - 100).pack(anchor="w")
    out, pad = look.card(tk, root)
    out.pack(fill="x", padx=20, pady=(14, 10))
    if v.get("author"):
        read = _message(tk, root, pad, v)
    else:
        read = _body(tk, root, pad, v["text"])
        if v.get("file"):
            _file(tk, pad, *v["file"])
        if v.get("detail"):
            _label(tk, pad, "Technical details", 9, MUTED, True).pack(anchor="w", pady=(10, 2))
            first, more = read, _body(tk, root, pad, v["detail"], MUTED, 6)
            read = lambda: first() and more()
    if v.get("note"):
        _label(tk, root, v["note"], 9, MUTED, wraplength=WIDE - 40).pack(anchor="w", padx=20, pady=(0, 10))
    for w in v.get("why") or ():
        fill = look.mix(BG, AMBER, .1)
        out, strip = look.card(tk, root, fill, look.mix(BG, AMBER, .35), 12, 8)
        out.pack(fill="x", padx=20, pady=(0, 8))
        sign = tk.Label(strip, bd=0, bg=fill)
        sign.pic = look.warning(tk, sign, fill)
        sign.config(image=sign.pic)
        sign.pack(side="left", anchor="n", padx=(0, 10), pady=1)
        _label(tk, strip, w if "." in w.split(" ")[0] else w[:1].upper() + w[1:], 10, TEXT, wraplength=WIDE - 110).pack(anchor="w")
    keep = tk.IntVar(root, 0)
    if v.get("remember"):
        look.tick(tk, root, v["remember"], keep).pack(anchor="w", padx=20, pady=(4, 0))
        _label(tk, root, "Links, private words and other warnings still ask.", 9, MUTED).pack(anchor="w", padx=46)
    foot = tk.Frame(root, bg=BG)
    foot.pack(fill="x", padx=20, pady=(12, 18))
    left = _label(tk, foot, "", 9, MUTED)
    left.pack(side="left")

    def done(how):
        answer.append("remember" if how == "allow" and keep.get() else how)
        root.destroy()

    color = RED if v.get("act") == "delete" else GREEN
    yes = v.get("yes") or "Allow"
    allow = look.Button(tk, foot, yes, color, lambda: done("allow"), enabled=False)
    allow.pack(side="right", padx=(8, 0))
    look.Button(tk, foot, "Deny", GREY, lambda: done("deny")).pack(side="right")
    root.bind("<Escape>", lambda _: done("closed"))
    root.protocol("WM_DELETE_WINDOW", lambda: done("closed"))
    start = time.time()

    def tick():
        n = int(seconds - (time.time() - start))
        if n <= 0:
            return done("timeout")
        full = read()
        # A short delay, so a click meant for another window cannot approve this one.
        if full and time.time() - start >= 1 and not allow.enabled:
            allow.set(color, True)
        left.config(text=f"Closes in {n}s" if full or time.time() - start < 1 else f"Scroll to the end to {yes.lower()}")
        root.after(200, tick)

    tick()
    _show(root)
    return answer[0] if answer else "closed"


def setup(user, modes, current, has_private, excluded="", trusted=(), seconds=600, wrong=lambda got: ""):
    """-> {mode, private, exclude, forget} or None. The agent never sees the private words.

    trusted: [(id, text)] the user chose not to be asked about."""
    tk, root = _root("Set up the Discord assistant")
    result, pad = {}, {"anchor": "w", "padx": 20}
    _label(tk, root, f"Let an AI agent use the account {user}?", 15, HEAD, True).pack(pady=(14, 6), **pad)
    _label(tk, root, "\u2022 Chats the agent reads are sent to its AI provider.\n"
           "\u2022 Discord forbids automating a personal account and modded clients. It can ban you.\n"
           "\u2022 Messages can contain tricks aimed at the agent. The checks here do not catch all of them.\n"
           "\u2022 While it waits for a reply, it listens in the Discord app for new messages. It notes only their ids.", 10, TEXT, wraplength=WIDE).pack(**pad)

    def title(text, hint=""):
        _label(tk, root, text, 10, HEAD, True).pack(pady=(16, 2), **pad)
        if hint:
            _label(tk, root, hint, 9, MUTED, wraplength=WIDE).pack(pady=(0, 4), **pad)

    def field(value=""):
        out, inside = look.card(tk, root, FIELD, LINE, 10, 8)
        out.pack(fill="x", padx=20, pady=(2, 0))
        e = tk.Entry(inside, font=(FONT, 11), bg=FIELD, fg=TEXT, insertbackground=HEAD, relief="flat", bd=0, highlightthickness=0)
        e.insert(0, value)
        e.pack(fill="x")
        return e

    def tick(text, var, value=None):
        look.tick(tk, root, text, var, value).pack(anchor="w", padx=20, pady=2)

    title("What may the agent do?")
    mode = tk.StringVar(root, current or "read")
    for key, label in modes.items():
        tick(label, mode, key)
    title("Words it must never send without asking", "For example your real name, street, school or workplace, separated by commas. Stored scrambled and not shown to the agent."
          + (" You already saved some. New ones are added." if has_private else ""))
    private = field()
    title("Chats it must never read", "Names or ids, separated by commas.")
    exclude = field(excluded)
    keep = {}
    if trusted:
        title("Always send without asking", "Untick to be asked again.")
        for key, text in list(trusted)[:12]:
            keep[key] = tk.IntVar(root, 1)
            tick(text, keep[key])
    row = tk.Frame(root, bg=BG)
    row.pack(fill="x", padx=20, pady=(18, 18))

    trouble = _label(tk, root, "", 10, "#fa777c", wraplength=WIDE - 40)

    def save():
        got = {"mode": mode.get(), "private": [x.strip() for x in private.get().split(",") if x.strip()],
               "exclude": [x.strip() for x in exclude.get().split(",") if x.strip()], "forget": [k for k, x in keep.items() if not x.get()]}
        text = wrong(got)
        if text:
            trouble.config(text=text)
            trouble.pack(anchor="w", padx=20, pady=(8, 0), before=row)
            return
        result.update(got)
        root.destroy()

    look.Button(tk, row, "Save", BLUE, save).pack(side="right", padx=(8, 0))
    look.Button(tk, row, "Cancel", GREY, root.destroy).pack(side="right")
    root.after(seconds * 1000, root.destroy)
    _show(root)
    return result or None
