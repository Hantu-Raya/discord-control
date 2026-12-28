"""Windows the user sees: approve one action, and first-time setup. Uses Python's own tkinter.

They look like Discord so the user recognises the chat at once, but run outside it,
so neither a Discord bug nor a message can answer them.
"""
import base64
import sys
import time

BG, PANEL, FIELD, LINE = "#313338", "#2b2d31", "#1e1f22", "#3f4147"
TEXT, HEAD, MUTED = "#dbdee1", "#f2f3f5", "#949ba4"
BLUE, GREEN, RED, AMBER = "#5865f2", "#248046", "#da373c", "#f0b232"
FONT = "Segoe UI" if sys.platform == "win32" else "Helvetica"
WIDE = 520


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
    icon = tk.PhotoImage(master=root, width=32, height=32)  # a plain blue dot instead of Tk's feather
    for y in range(32):
        half = int(max(0, 15.5 ** 2 - (y - 15.5) ** 2) ** .5)
        if half:
            icon.put(BLUE, to=(16 - half, y, 16 + half, y + 1))
    root.iconphoto(True, icon)
    root.icon = icon
    if sys.platform == "win32":
        try:  # dark title bar
            import ctypes
            root.withdraw()  # it only applies to a window that is not drawn yet
            root.update_idletasks()
            on = ctypes.c_int(1)
            root.dark = ctypes.windll.dwmapi.DwmSetWindowAttribute(ctypes.windll.user32.GetParent(root.winfo_id()), 20, ctypes.byref(on), 4) == 0
        except (AttributeError, OSError):
            pass
    root.attributes("-topmost", True)
    root.resizable(False, False)
    return tk, root


def _show(root):
    root.update_idletasks()
    w, h = root.winfo_reqwidth(), root.winfo_reqheight()
    root.geometry(f"+{(root.winfo_screenwidth() - w) // 2}+{max(20, (root.winfo_screenheight() - h) // 3)}")
    root.deiconify()
    root.lift()
    root.mainloop()


def _label(tk, box, text, size=10, color=TEXT, bold=False, **k):
    return tk.Label(box, text=text, font=(FONT, size, "bold" if bold else "normal"), fg=color, bg=box["bg"], justify="left", anchor="w", **k)


def _button(tk, box, text, color, command, **k):
    return tk.Button(box, text=text, command=command, font=(FONT, 10, "bold"), width=14, pady=5, bd=0, relief="flat", takefocus=0, cursor="hand2",
                     bg=color, fg="white", activebackground=color, activeforeground="white", disabledforeground=MUTED, **k)


def _avatar(tk, box, name, png, size=40):
    """The real picture cut to a circle, or the first letter on a coloured circle."""
    c = tk.Canvas(box, width=size, height=size, bg=box["bg"], highlightthickness=0)
    if png:
        try:
            pic = tk.PhotoImage(master=box, data=base64.b64encode(png))
            r, w, h = min(pic.width(), pic.height()) / 2, pic.width(), pic.height()
            for x in range(w):
                for y in range(h):
                    if (x + .5 - w / 2) ** 2 + (y + .5 - h / 2) ** 2 > r * r:
                        pic.tk.call(pic, "transparency", "set", x, y, 1)
            c.create_image(size // 2, size // 2, image=pic)
            c.keep = pic  # Tk drops pictures nobody holds
            return c
        except tk.TclError:
            pass
    color = (BLUE, "#eb459e", "#3ba55c", "#faa61a", "#ed4245")[sum(map(ord, name)) % 5]
    c.create_oval(1, 1, size - 1, size - 1, fill=color, outline="")
    letter = next((x for x in name if x.isalnum()), "#").upper()
    c.create_text(size // 2, size // 2, text=letter, fill="white", font=(FONT, size // 3, "bold"))
    return c


def _body(tk, root, box, text, color=TEXT, lines=12, strike=False):
    """All of the text, wrapped. Returns a test for 'was it seen to the end', so nothing can hide below the edge."""
    frame = tk.Frame(box, bg=box["bg"])
    frame.pack(anchor="w", fill="x")
    t = tk.Text(frame, width=58, height=1, wrap="word", font=(FONT, 11, "overstrike" if strike else "normal"), bg=box["bg"], fg=color, bd=0,
                highlightthickness=0, takefocus=0, cursor="arrow", spacing3=2)
    t.insert("1.0", text)
    t.config(state="disabled")
    t.pack(side="left", fill="x", expand=True)
    t.config(height=min(lines, sum(1 + len(x) // 58 for x in text.split("\n"))))
    seen = []

    def fit():
        """Tk knows the real number of lines only once the window is on screen."""
        n = t.count("1.0", "end", "displaylines")
        n = (n[0] if isinstance(n, tuple) else n) or 1
        t.config(height=min(n, lines))
        if n <= lines:
            seen.append(1)
            return
        bar = tk.Canvas(frame, width=8, height=1, bg=FIELD, highlightthickness=0, cursor="hand2")  # Tk's own bar cannot be dark
        bar.pack(side="right", fill="y", padx=(6, 0))

        def draw(top, end):
            bar.delete("all")
            size = bar.winfo_height()
            bar.create_rectangle(1, float(top) * size, 7, max(float(end) * size, float(top) * size + 20), fill=MUTED, outline="")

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
        film = tk.Canvas(box, width=300, height=120, bg="#000000", highlightthickness=0)
        film.create_oval(126, 36, 174, 84, fill=BLUE, outline="")
        film.create_polygon(143, 48, 143, 72, 162, 60, fill="white")
        film.pack(anchor="w", pady=(6, 0))
    card = tk.Frame(box, bg=PANEL, highlightbackground=LINE, highlightthickness=1)
    card.pack(anchor="w", pady=(4, 0))
    paper = tk.Canvas(card, width=30, height=38, bg=PANEL, highlightthickness=0)
    paper.create_polygon(3, 2, 20, 2, 28, 10, 28, 36, 3, 36, fill="#d3d6fd", outline="")
    paper.create_polygon(20, 2, 28, 10, 20, 10, fill=BLUE, outline="")
    paper.create_text(15, 25, text=name.rsplit(".", 1)[-1][:4].upper(), font=(FONT, 6, "bold"), fill=FIELD)
    paper.pack(side="left", padx=(10, 8), pady=8)
    side = tk.Frame(card, bg=PANEL)
    side.pack(side="left", padx=(0, 14), pady=8)
    _label(tk, side, name, 11, "#00a8fc", wraplength=330).pack(anchor="w")
    _label(tk, side, info, 8, MUTED, wraplength=330).pack(anchor="w")


def _message(tk, root, box, v):
    """One message the way Discord draws it."""
    box = tk.Frame(box, bg=BG)
    box.pack(fill="x", padx=16, pady=(12, 8))
    if v.get("reply"):
        line = tk.Frame(box, bg=BG)
        line.pack(fill="x", padx=(20, 0), pady=(0, 2))
        _label(tk, line, "\u256d\u2500", 10, LINE).pack(side="left")
        _label(tk, line, "@" + v["reply"][0], 9, MUTED, True).pack(side="left", padx=(4, 4))
        _label(tk, line, v["reply"][1][:62] + ("\u2026" if len(v["reply"][1]) > 62 else ""), 9, MUTED).pack(side="left")
    row = tk.Frame(box, bg=BG)
    row.pack(fill="x")
    who, face = v["author"]
    _avatar(tk, row, who, face).pack(side="left", anchor="n", padx=(0, 14))
    col = tk.Frame(row, bg=BG)
    col.pack(side="left", fill="x", expand=True)
    top = tk.Frame(col, bg=BG)
    top.pack(anchor="w")
    _label(tk, top, who, 11, HEAD, True).pack(side="left")
    _label(tk, top, v.get("time") or time.strftime("Today at %H:%M"), 8, MUTED).pack(side="left", padx=(8, 0), pady=(3, 0))
    tests = []
    if v.get("old"):
        _label(tk, col, "Now:", 8, MUTED, True).pack(anchor="w")
        tests.append(_body(tk, root, col, v["old"], MUTED, 5))
        _label(tk, col, "Will become:", 8, MUTED, True).pack(anchor="w", pady=(6, 0))
    if v.get("text"):
        tests.append(_body(tk, root, col, v["text"], strike=v.get("act") == "delete"))
    if v.get("gif"):
        g = tk.Frame(col, bg=PANEL, highlightbackground=LINE, highlightthickness=1)
        g.pack(anchor="w", pady=(4, 0))
        _label(tk, g, "GIF", 8, BLUE, True).pack(anchor="w", padx=10, pady=(8, 0))
        _label(tk, g, v["gif"], 11, HEAD, wraplength=380).pack(anchor="w", padx=10, pady=(0, 8))
    if v.get("image"):
        try:
            pic = tk.PhotoImage(master=root, data=base64.b64encode(v["image"]))
        except tk.TclError:
            root.destroy()
            raise NoWindow("the image cannot be shown for approval")
        shrink = max(1, -(-pic.width() // 420), -(-pic.height() // 320))
        root.preview = pic.subsample(shrink)
        tk.Label(col, image=root.preview, bg=BG, bd=0).pack(anchor="w", pady=(6, 0))
    if v.get("file"):
        _file(tk, col, *v["file"])
    if v.get("emoji"):
        e = tk.Frame(col, bg="#373a53", highlightbackground=BLUE, highlightthickness=1)
        e.pack(anchor="w", pady=(6, 0))
        _label(tk, e, f"{v['emoji']}  1", 11, HEAD).pack(padx=8, pady=2)
    return lambda: all([t() for t in tests])


def approve(v, seconds=120):
    """-> "allow", "remember", "deny", "closed" or "timeout". Only a mouse click on Allow approves.

    v: ask, name, sub, face, why, remember, and for a message: author, text, reply, old, gif, image, emoji, act."""
    tk, root = _root("Discord assistant")
    answer = []
    head = tk.Frame(root, bg=PANEL)
    head.pack(fill="x")
    if v.get("name"):
        _avatar(tk, head, v["name"], v.get("face")).pack(side="left", padx=(16, 12), pady=12)
    names = tk.Frame(head, bg=PANEL)
    names.pack(side="left", fill="x", expand=True, pady=12, padx=(0 if v.get("name") else 16, 16))
    if v.get("name"):
        _label(tk, names, v["name"], 13, HEAD, True, wraplength=WIDE - 90).pack(anchor="w")
        _label(tk, names, v["sub"], 9, MUTED, wraplength=WIDE - 90).pack(anchor="w")
    else:
        _label(tk, names, v["ask"], 13, HEAD, True, wraplength=WIDE - 32).pack(anchor="w")
    tk.Frame(root, bg=FIELD, height=1, width=WIDE).pack(fill="x")
    if v.get("name"):
        _label(tk, root, v["ask"], 10, MUTED, True).pack(anchor="w", padx=16, pady=(10, 0))
    if v.get("author"):
        read = _message(tk, root, root, v)
    else:
        card = tk.Frame(root, bg=PANEL)
        card.pack(fill="x", padx=16, pady=12)
        pad = tk.Frame(card, bg=PANEL)
        pad.pack(fill="x", padx=12, pady=10)
        read = _body(tk, root, pad, v["text"])
        if v.get("file"):
            _file(tk, pad, *v["file"])
        if v.get("detail"):
            _label(tk, pad, "TECHNICAL DETAILS", 7, MUTED, True).pack(anchor="w", pady=(10, 2))
            first, more = read, _body(tk, root, pad, v["detail"], MUTED, 6)
            read = lambda: first() and more()
    if v.get("note"):
        _label(tk, root, v["note"], 9, MUTED, wraplength=WIDE - 32).pack(anchor="w", padx=16, pady=(0, 8))
    for w in v.get("why") or ():
        strip = tk.Frame(root, bg="#3d3827")
        strip.pack(fill="x", padx=16, pady=(0, 6))
        tk.Frame(strip, bg=AMBER, width=4).pack(side="left", fill="y")
        _label(tk, strip, w if "." in w.split(" ")[0] else w[:1].upper() + w[1:], 10, "#f7e3b5", wraplength=WIDE - 60).pack(anchor="w", padx=10, pady=6)
    keep = tk.IntVar(root, 0)
    if v.get("remember"):
        tk.Checkbutton(root, text=v["remember"], variable=keep, takefocus=0, font=(FONT, 10), bg=BG, fg=TEXT, selectcolor=FIELD, activebackground=BG,
                       activeforeground=HEAD, bd=0, highlightthickness=0, cursor="hand2").pack(anchor="w", padx=12, pady=(4, 0))
        _label(tk, root, "Links, private words and other warnings still ask.", 8, MUTED).pack(anchor="w", padx=36)
    foot = tk.Frame(root, bg=PANEL)
    foot.pack(fill="x", pady=(12, 0))
    left = _label(tk, foot, "", 8, MUTED)
    left.pack(side="left", padx=16)

    def done(how):
        answer.append("remember" if how == "allow" and keep.get() else how)
        root.destroy()

    # No button takes the keyboard focus, so Enter and Space cannot press one.
    allow = _button(tk, foot, "Allow", FIELD, lambda: done("allow"), state="disabled")
    allow.pack(side="right", padx=(8, 16), pady=14)
    _button(tk, foot, "Deny", "#4e5058", lambda: done("deny")).pack(side="right", pady=14)
    root.bind("<Escape>", lambda _: done("closed"))
    root.protocol("WM_DELETE_WINDOW", lambda: done("closed"))
    start = time.time()

    def tick():
        n = int(seconds - (time.time() - start))
        if n <= 0:
            return done("timeout")
        full = read()
        # A short delay, so a click meant for another window cannot approve this one.
        if full and time.time() - start >= 1 and str(allow["state"]) == "disabled":
            color = RED if v.get("act") == "delete" else GREEN
            allow.config(state="normal", bg=color, activebackground=color)
        left.config(text=f"Closes in {n}s" if full or time.time() - start < 1 else "Scroll to the end to allow")
        root.after(200, tick)

    tick()
    _show(root)
    return answer[0] if answer else "closed"


def setup(user, modes, current, has_private, excluded="", trusted=(), seconds=600, wrong=lambda got: ""):
    """-> {mode, private, exclude, forget} or None. The agent never sees the private words.

    trusted: [(id, text)] the user chose not to be asked about."""
    tk, root = _root("Set up the Discord assistant")
    result, pad = {}, {"anchor": "w", "padx": 20}
    _label(tk, root, f"Let an AI agent use the account {user}?", 14, HEAD, True).pack(pady=(16, 4), **pad)
    _label(tk, root, "\u2022 Chats the agent reads are sent to its AI provider.\n"
           "\u2022 Discord forbids automating a personal account and modded clients. It can ban you.\n"
           "\u2022 Messages can contain tricks aimed at the agent. The checks here do not catch all of them.", 10, TEXT, wraplength=WIDE).pack(**pad)

    def title(text, hint=""):
        _label(tk, root, text.upper(), 8, MUTED, True).pack(pady=(14, 2), **pad)
        if hint:
            _label(tk, root, hint, 9, MUTED, wraplength=WIDE).pack(pady=(0, 4), **pad)

    def field(value=""):
        e = tk.Entry(root, width=64, font=(FONT, 11), bg=FIELD, fg=HEAD, insertbackground=HEAD, relief="flat", bd=8)
        e.insert(0, value)
        e.pack(**pad)
        return e

    def tick(kind, text, var, **k):
        kind(root, text=text, variable=var, takefocus=0, font=(FONT, 10), bg=BG, fg=TEXT, selectcolor=FIELD, activebackground=BG,
             activeforeground=HEAD, bd=0, highlightthickness=0, cursor="hand2", **k).pack(anchor="w", padx=16)

    title("What may the agent do?")
    mode = tk.StringVar(root, current or "read")
    for key, label in modes.items():
        tick(tk.Radiobutton, label, mode, value=key)
    title("Words it must never send without asking", "For example your real name, street, school or workplace, separated by commas. Stored scrambled and not shown to the agent."
          + (" You already saved some. New ones are added." if has_private else ""))
    private = field()
    title("Chats it must never read", "Names or ids, separated by commas.")
    exclude = field(excluded)
    keep = {}
    if trusted:
        title("Does not ask you again for", "Untick to be asked again.")
        for key, text in list(trusted)[:12]:
            keep[key] = tk.IntVar(root, 1)
            tick(tk.Checkbutton, text, keep[key])
    row = tk.Frame(root, bg=PANEL)
    row.pack(fill="x", pady=(18, 0))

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

    _button(tk, row, "Save", GREEN, save).pack(side="right", padx=(8, 20), pady=14)
    _button(tk, row, "Cancel", "#4e5058", root.destroy).pack(side="right", pady=14)
    root.after(seconds * 1000, root.destroy)
    _show(root)
    return result or None
