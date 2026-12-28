"""Makes the README pictures from the real approval windows, with made-up people. Windows only, needs Pillow.

python tests/make_images.py            all pictures
Nothing is sent and Discord is never contacted."""
import ctypes
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS, OUT = os.path.join(HERE, "../skills/discord-control/scripts"), os.environ.get("OUT") or os.path.join(HERE, "../images")
SAM = {"name": "Sam", "sub": "@sam_dev \u00b7 Direct message", "face": None, "author": ("Alex", None), "time": "Today at 14:12"}
SERVER = {"name": "Pixel Café", "sub": "Server \u00b7 you own it", "face": None}
VIEWS = {
    "reply": {**SAM, "ask": "Send this reply?", "reply": ("Sam", "does friday still work for you?"), "text": "friday works, 7 at the usual place?",
              "why": ["this person is not on your friends list"], "remember": "Don't ask me again for Sam"},
    "file": {**SAM, "ask": "Send this video?", "text": "here is the new intro", "file": ("intro-v2.mp4", "14.8 MB", "video"), "why": ["the file comes from C:\\Users\\Alex\\Videos"]},
    "server": {"ask": "Create this server?", "name": "Pixel Café", "sub": "New server \u00b7 you will own it", "face": None,
               "text": "START HERE\n   # welcome  (read only)\n   # rules  (read only)\nCHAT\n   # general\n   # media  (slow mode 5s)\nVOICE\n   \U0001f50a Lounge\nSTAFF (only Moderator)\n   # mod-log\n\nROLES\n   @Moderator: kick, ban, timeout"},
    "bot": {"ask": "Open the page to add this bot?", "name": "Example Music", "sub": "Bot \u00b7 in about 52000 servers \u00b7 verified by Discord", "face": None,
            "text": "To Pixel Café\nCan: view, send, links, connect, speak", "note": "Your browser opens Discord's own page. The bot is only added when you press Authorize there.",
            "why": ["the bot asks for full control, that was left out"]},
    "ban": {"ask": "Ban this person?", "name": "free_nitro_4u", "sub": "@free_nitro_4u \u00b7 in Pixel Café", "face": None,
            "text": "They are removed and cannot come back until the ban is lifted.\nReason: posted scam links in #general", "why": ["it also deletes their messages, up to 1 day back"]},
    "poll": {"name": "Game night", "sub": "Group chat \u00b7 5 people", "face": None, "author": ("Alex", None), "time": "Today at 18:30", "ask": "Send this poll?",
             "text": "Which day?\n\n\u25cb  Friday\n\u25cb  Saturday\n\nOpen for 1 day", "why": ["everyone in this group will see it"], "remember": "Don't ask me again here for 1 hour"},
}


def one(name):
    sys.path.insert(0, SCRIPTS)
    sys.dont_write_bytecode = True
    from PIL import Image, ImageDraw, ImageGrab
    import box
    real = box._show

    def show(root):
        def grab():
            root.update()
            top = root.winfo_toplevel()
            edge = ctypes.wintypes.RECT()  # the visible frame with its title bar, without the shadow
            ctypes.windll.dwmapi.DwmGetWindowAttribute(int(top.wm_frame(), 16), 9, ctypes.byref(edge), 16)
            x, y, w, h = edge.left, edge.top, edge.right - edge.left, edge.bottom - edge.top
            under = ctypes.windll.user32.WindowFromPoint(ctypes.wintypes.POINT(x + w // 2, y + h // 2))
            mine = ctypes.windll.user32.GetAncestor(under, 2) == ctypes.windll.user32.GetAncestor(root.winfo_id(), 2)
            if not mine:  # another window is on top, its content must never end up in a public picture
                print(name, "COVERED")
            else:
                pic = ImageGrab.grab((x, y, x + w, y + h), all_screens=True).convert("RGBA")
                mask = Image.new("L", (w * 4, h * 4), 0)  # cut the round corners, so nothing of the desktop is in the picture
                ImageDraw.Draw(mask).rounded_rectangle((4, 4, w * 4 - 5, h * 4 - 5), 36, fill=255)
                pic.putalpha(mask.resize((w, h), Image.LANCZOS))
                pic.save(os.path.join(OUT, name + ".png"), optimize=True)
                print(name, w, h)
            root.destroy()
        root.after(2600, grab)
        real(root)
    box._show = show
    if name == "setup":
        modes = {"read": "Read only", "ask": "Ask me before every message or change", "friends": "Plain text to friends without asking, everything else asks"}
        box.setup("alex", modes, "friends", False, "work-chat", [("1", "@Sam"), ("2", "#general (1 hour)")])
    else:
        box.approve(VIEWS[name])


if __name__ == "__main__":
    import ctypes.wintypes
    os.makedirs(OUT, exist_ok=True)
    if len(sys.argv) > 1:
        one(sys.argv[1])
    else:
        for n in [*VIEWS, "setup"]:
            subprocess.run([sys.executable, "-B", __file__, n], timeout=30)
