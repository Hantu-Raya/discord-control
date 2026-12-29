"""The approval windows must only react to a deliberate mouse click. Opens real windows for a moment, never contacts Discord.

python tests/test_windows.py skills/discord-control/scripts"""
import sys
import tkinter as tk

sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
import box

SHORT = {"ask": "Send this message?", "name": "Sam", "sub": "@sam_dev", "face": None, "author": ("Alex", None), "text": "hi", "remember": "Don't ask me again for Sam"}
LONG = {"ask": "Create this server?", "text": "\n".join(f"line {i}" for i in range(40))}
bad = []


def walk(w):
    yield w
    for c in w.winfo_children():
        yield from walk(c)


def find(root, text):
    return next(w for w in walk(root) if isinstance(w, tk.Label) and w["text"] == text)


def click(w, inside=True):
    w.event_generate("<Button-1>", x=5, y=5)
    w.event_generate("<ButtonRelease-1>", x=5 if inside else -40, y=5)


def play(steps, view=SHORT, call=None):
    """steps: [(milliseconds, function(root))]. Without an answer the window is closed after 3 s."""
    def show(root):
        for ms, step in steps:
            root.after(ms, lambda s=step: s(root))
        root.after(3000, lambda: root.winfo_exists() and root.destroy())
        real(root)
    real, box._show = box._show, show
    try:
        return call() if call else box.approve(view)
    finally:
        box._show = real


def ck(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"   {info}"))
    if not ok:
        bad.append(name)


def keys(root):
    root.focus_force()
    for w in (root, find(root, "Allow")):
        for k in ("<Return>", "<space>"):
            w.event_generate(k)


r = play([(1600, lambda w: click(find(w, "Allow")))]); ck("a click on Allow allows", r == "allow", r)
r = play([(1600, lambda w: click(find(w, "Save")))], {**SHORT, "yes": "Save"}); ck("a window can name its button Save", r == "allow", r)
r = play([(300, lambda w: click(find(w, "Save")))], {**SHORT, "yes": "Save"}); ck("Save also does nothing in the first second", r == "closed", r)
MANY = {**SHORT, "yes": "Save", "files": ("40 pictures", [(f"photo{i}.png", "1.0 MB") for i in range(40)])}
r = play([(1600, lambda w: click(find(w, "Save")))], MANY); ck("a long file list blocks Save until the end was seen", r == "closed", r)
r = play([(1600, lambda w: click(find(w, "Save")))], {**MANY, "files": ("2 pictures", MANY["files"][1][:2])}); ck("a short file list can be saved", r == "allow", r)
r = play([(1600, lambda w: click(find(w, "Deny")))]); ck("a click on Deny denies", r == "deny", r)
r = play([(300, lambda w: click(find(w, "Allow")))]); ck("Allow does nothing in the first second", r == "closed", r)
r = play([(1600, keys)]); ck("Enter and Space press nothing", r == "closed", r)
r = play([(1600, lambda w: click(find(w, "Allow"), inside=False))]); ck("letting go outside the button cancels the click", r == "closed", r)
r = play([(1600, lambda w: find(w, "Allow").event_generate("<ButtonRelease-1>", x=5, y=5))]); ck("only letting go is not a click", r == "closed", r)
r = play([(1500, lambda w: click(find(w, SHORT["remember"]))), (1700, lambda w: click(find(w, "Allow")))]); ck("the tick is remembered", r == "remember", r)
r = play([(1400, lambda w: click(find(w, SHORT["remember"]))), (1500, lambda w: click(find(w, SHORT["remember"]))), (1700, lambda w: click(find(w, "Allow")))]); ck("a second click takes the tick away", r == "allow", r)
r = play([(1600, lambda w: click(find(w, "Allow")))], LONG); ck("a long text blocks Allow until the end was seen", r == "closed", r)
r = play([(1400, lambda w: next(t for t in walk(w) if isinstance(t, tk.Text)).yview_moveto(1)), (2000, lambda w: click(find(w, "Allow")))], LONG); ck("and frees it afterwards", r == "allow", r)

wrong = lambda g: "cannot be protected" if "Li" in g["private"] else ""
modes = {"read": "Read only", "friends": "Friends"}
entry = lambda w: next(e for e in walk(w) if isinstance(e, tk.Entry))
r = play([(500, lambda w: entry(w).insert(0, "Li")), (700, lambda w: click(find(w, "Save"))), (900, lambda w: ck("a useless entry keeps setup open and says why", bool(find(w, "cannot be protected")))),
          (1000, lambda w: entry(w).delete(0, "end")), (1100, lambda w: entry(w).insert(0, "Elm Street")), (1200, lambda w: click(find(w, "Friends"))), (1300, lambda w: click(find(w, "@Sam"))), (1500, lambda w: click(find(w, "Save")))],
         call=lambda: box.setup("alex", modes, "read", False, "work", [("1", "@Sam")], wrong=wrong))
ck("setup returns what was chosen", r == {"mode": "friends", "private": ["Elm Street"], "exclude": ["work"], "forget": ["1"]}, r)
print("\nfailed:", bad)
sys.exit(bool(bad))
