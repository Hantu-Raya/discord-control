"""The Discord look for box.py: colors, smooth round corners, buttons, ticks and the title bar.

Tk can only draw hard edges, so every round shape is a small picture with blended edge pixels."""
import sys

BG, PANEL, FIELD, LINE = "#242429", "#1a1a1e", "#1f1f23", "#38383f"
TEXT, HEAD, MUTED, FAINT = "#dfe0e2", "#fbfbfb", "#9b9ca3", "#73747c"
BLUE, GREEN, RED, AMBER, GREY = "#5865f2", "#00863a", "#d22d39", "#f0b232", "#3b3b42"
FONT = "Segoe UI" if sys.platform == "win32" else "Helvetica"


def rgb(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def mix(a, b, part):
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * part) for x, y in zip(rgb(a), rgb(b)))


def art(tk, master, w, h, back, *shapes):
    """A small picture. shapes: (color, test(x, y)), the last one that fits wins. Edges are averaged over 16 points."""
    points = [((i + .5) / 4, (j + .5) / 4) for i in range(4) for j in range(4)]
    shapes, back = [(rgb(c), test) for c, test in shapes], rgb(back)
    rows = []
    for y in range(h):
        row = []
        for x in range(w):
            seen = [next((c for c, test in reversed(shapes) if test(x + i, y + j)), back) for i, j in points]
            row.append("#%02x%02x%02x" % tuple(sum(c[k] for c in seen) // 16 for k in range(3)))
        rows.append("{" + " ".join(row) + "}")
    pic = tk.PhotoImage(master=master, width=w, height=h)
    pic.put(" ".join(rows))
    return pic


def disc(x0, y0, r):
    return lambda x, y: (x - x0) ** 2 + (y - y0) ** 2 <= r * r


def plate(tk, master, w, h, fill, back, line=None, r=8):
    """A filled rectangle with round corners. Only the corners are worked out point by point, so it is quick at any size."""
    pic = tk.PhotoImage(master=master, width=w, height=h)
    pic.put(line or fill, to=(0, 0, w, h))
    if line:
        pic.put(fill, to=(1, 1, w - 1, h - 1))
    tones = [rgb(back), rgb(line or fill), rgb(fill)]
    for x in range(r):
        for y in range(r):
            seen = []
            for i in range(4):
                for j in range(4):
                    d = ((r - x - (i + .5) / 4) ** 2 + (r - y - (j + .5) / 4) ** 2) ** .5
                    seen.append(tones[0 if d > r else 1 if d > r - 1 else 2])
            c = "#%02x%02x%02x" % tuple(sum(s[k] for s in seen) // 16 for k in range(3))
            for px, py in ((x, y), (w - 1 - x, y), (x, h - 1 - y), (w - 1 - x, h - 1 - y)):
                pic.put(c, to=(px, py))
    return pic


def card(tk, parent, fill=PANEL, line=LINE, padx=14, pady=12):
    """-> (frame to place, frame to fill). The round background follows the size of the content."""
    outer = tk.Frame(parent, bg=parent["bg"])
    back = tk.Label(outer, bd=0, padx=0, pady=0, bg=parent["bg"], highlightthickness=0)
    back.place(x=0, y=0, relwidth=1, relheight=1)
    inner = tk.Frame(outer, bg=fill)
    inner.pack(fill="both", expand=True, padx=padx, pady=pady)

    def draw(e):
        if min(e.width, e.height) > 16 and getattr(outer, "size", None) != (e.width, e.height):
            outer.size, outer.pic = (e.width, e.height), plate(tk, outer, e.width, e.height, fill, parent["bg"], line)
            back.config(image=outer.pic)
    outer.bind("<Configure>", draw)
    return outer, inner


class Button:
    """Reacts only to a full mouse click on it. It never takes the keyboard focus, so Enter and Space cannot press it."""

    def __init__(self, tk, box, text, color, command, enabled=True, width=116, height=38):
        self.tk, self.size, self.command, self.down = tk, (width, height), command, False
        self.label = tk.Label(box, text=text, compound="center", font=(FONT, 10, "bold"), bd=0, padx=0, pady=0, bg=box["bg"], takefocus=0)
        self.pack = self.label.pack
        self.set(color, enabled)
        self.label.bind("<Enter>", lambda _: self.enabled and self.label.config(image=self.over))
        self.label.bind("<Leave>", lambda _: self.label.config(image=self.plain))
        self.label.bind("<Button-1>", lambda _: setattr(self, "down", self.enabled))
        self.label.bind("<ButtonRelease-1>", self.up)

    def set(self, color, enabled):
        self.enabled, back = enabled, self.label["bg"]
        fill = color if enabled else mix(back, color, .35)
        self.plain = plate(self.tk, self.label, *self.size, fill, back)
        self.over = plate(self.tk, self.label, *self.size, mix(fill, "#ffffff" if color == GREY else "#000000", .12), back)
        self.label.config(image=self.plain, fg="#ffffff" if enabled else FAINT, cursor="hand2" if enabled else "arrow")

    def up(self, e):
        hit = self.down and self.enabled and 0 <= e.x < self.size[0] and 0 <= e.y < self.size[1]
        self.down = False
        if hit:
            self.command()


def tick(tk, box, text, var, value=None):
    """A check box, or with `value` one choice of several."""
    back = box["bg"]

    def near(x, y, ax, ay, bx, by):
        t = max(0, min(1, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2)))
        return (x - ax - t * (bx - ax)) ** 2 + (y - ay - t * (by - ay)) ** 2 <= 1.2

    def square(inset, r):
        return lambda x, y: max(inset + r - x, x - 20 + inset + r, 0) ** 2 + max(inset + r - y, y - 20 + inset + r, 0) ** 2 <= r * r
    if value is None:
        off = art(tk, box, 20, 20, back, (FAINT, square(1, 5)), (back, square(2, 4)))
        on = art(tk, box, 20, 20, back, (BLUE, square(1, 5)), ("#ffffff", lambda x, y: near(x, y, 5.5, 10.5, 8.6, 13.6) or near(x, y, 8.6, 13.6, 14.6, 6.8)))
    else:
        off = art(tk, box, 20, 20, back, (FAINT, disc(10, 10, 9)), (back, disc(10, 10, 8)))
        on = art(tk, box, 20, 20, back, (BLUE, disc(10, 10, 9)), ("#ffffff", disc(10, 10, 3.6)))
    row = tk.Frame(box, bg=back, cursor="hand2")
    mark = tk.Label(row, bd=0, bg=back)
    words = tk.Label(row, text=text, font=(FONT, 10), fg=TEXT, bg=back, justify="left", anchor="w")
    mark.pack(side="left", padx=(0, 6))
    words.pack(side="left")

    def draw(*_):
        mark.config(image=on if (var.get() if value is None else var.get() == value) else off)
    for part in (row, mark, words):
        part.bind("<Button-1>", lambda _: var.set((0 if var.get() else 1) if value is None else value))
    row.keep = on, off
    var.trace_add("write", draw)
    draw()
    return row


def warning(tk, box, back):
    """The yellow triangle."""
    return art(tk, box, 18, 18, back, (AMBER, lambda x, y: 2 <= y <= 16 and abs(x - 9) <= (y - 1) * .55), (back, lambda x, y: abs(x - 9) <= 1 and (6.5 <= y <= 11 or 12.5 <= y <= 14.5)))


def title_bar(root):
    """The title bar in the color of the window, with only the close button.

    Tk builds a new frame when a window setting changes, so this comes last. Windows 10 knows only dark or light."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        frame, user, dwm = ctypes.c_void_p(int(root.wm_frame(), 16)), ctypes.windll.user32, ctypes.windll.dwmapi
        user.SetWindowLongW(frame, -16, user.GetWindowLongW(frame, -16) & ~0x30000)
        for what, value in ((20, 1), (34, LINE), (35, BG), (36, MUTED)):  # dark, border, bar, words
            number = value if isinstance(value, int) else int.from_bytes(bytes(rgb(value)), "little")
            dwm.DwmSetWindowAttribute(frame, what, ctypes.byref(ctypes.c_int(number)), 4)
        user.SetWindowPos(frame, None, 0, 0, 0, 0, 0x37)  # draw the frame again, same place and size
    except (AttributeError, OSError, ValueError):
        pass  # only the look
