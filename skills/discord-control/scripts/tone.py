"""How the user writes in one chat. Only patterns are kept, never their messages."""
import re
import statistics
import time
import urllib.parse
from collections import Counter

# Only these words may be stored, so no names, places or topics end up in the file.
CASUAL = set("""lol lmao lmfao rofl haha hahaha hehe bruh bro bruv dude man mate fam yo hey hi hello sup heya morning gn
idk idc tbh ngl fr imo imho btw rn atm brb afk asap omg omfg wtf wth smh fyi ikr nvm np gg wp ez
yeah yea yep yup ye ya yes nah nope no ok okay okie okey kk alr alright aight bet sure cool nice damn dang sheesh oof oop eh ah uh um hmm hm
thanks thank thx tks tq ty tysm please pls plz sorry sry mb welcome yw
u ur r im ive id dont cant wont didnt doesnt isnt gonna wanna gotta kinda sorta lemme gimme cuz cause coz bc tho thru w smtg sth smth ppl
lah la leh lor weh wei je kan nak tak dah pun ye apa kau aku awak saya boleh jom terima kasih baik betul
gak nggak iya udah aja dong sih banget wkwk wkwkwk
hola gracias jaja jajaja vale merci mdr ptdr ouais danke ja nein obrigado kkk""".split())
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]")
CUSTOM = re.compile(r"<a?:(\w+):\d+>")
_WHO = r"\b(i'?m|i am|this is) (just |actually |really )?"
_END = r"(?=\s*(?:[.,!?)]|$|and\b|here\b|answering\b|replying\b|writing\b|speaking\b|helping\b|using\b))"
SELF_AI = re.compile(
    _WHO + r"(claude|chatgpt|gpt|gemini)\b" + "|" + _WHO + r"(an? |the |\w+'?s )?(ai (agent|assistant|model|bot)|language model|llm|chatbot|virtual assistant)\b"
    "|" + _WHO + r"(an? |the |\w+'?s )?(ai|bot|assistant)\b" + _END + r"|\bas an? (ai|language model|assistant|bot)\b"
    r"|\b(claude|ai|agent|bot) (here|speaking|replying)\b|^\W*claude again\b"
    r"|\b(sent|written|answered|answering|drafted) (by|with|via) (claude|chatgpt|gpt|gemini|an? (ai|bot|assistant)|ai)\b", re.I)
DENIES_AI = re.compile(
    r"\b(i'?m|i am|this is|it'?s) (really |definitely |literally )?(not|no) (an? |the )?(ai|bot|claude|chatgpt|gpt|robot|chatbot)\b" + _END +
    r"|\b(i'?m|i am|this is|it'?s) not (an? )?(ai|bot|claude|chatgpt|robot|chatbot)( lol| lmao| bro| bruh|\W|$)"
    r"|\b(no|not) (ai|bot)\b.{0,20}\b(here|involved|used|writing)\b|\b(i'?m|i am) (a )?(real|actual) (person|human)\b|\b(i'?m|i am) (a )?human\b(?!\s+\w)", re.I)
# Only whole GIF pages, no query: nothing can be hidden in the address.
GIF = re.compile(r"https://(?:www\.)?(?:klipy\.com/gifs|tenor\.com/view|giphy\.com/gifs)/[\w-]{1,200}(?![\w/?#%])", re.I)


# An address from the user's own favorites: a plain file or page, no query, so nothing can be hidden in it.
FAVORITE = re.compile(r"https://[\w.-]+/[\w./%~+-]{1,250}")
_JUNK = re.compile(r"(?i)\b(ezgif|togif|com|gif|gifs|maker|converter|convert|video|to|image|img|optimi[sz]e|resize|crop|download|untitled|output|final|unknown|medium|tenor|\d+)\b")


def favorites(blob):
    """The addresses of the user's favorite GIFs, newest first, out of Discord's settings file. Every other setting in it is skipped."""
    def fields(b):
        at = 0

        def number():
            nonlocal at
            n = shift = 0
            while True:
                x = b[at]
                at += 1
                n |= (x & 127) << shift
                if x < 128:
                    return n
                shift += 7
        while at < len(b):
            tag = number()
            kind = tag & 7
            if kind == 0:
                yield tag >> 3, number()
                continue
            size = number() if kind == 2 else {1: 8, 5: 4}[kind]
            yield tag >> 3, b[at:at + size]
            at += size
    out = {}
    try:
        for part in (v for n, v in fields(blob) if n == 2):
            for entry in (dict(fields(v)) for n, v in fields(part) if n == 1):
                out[entry[1].decode()] = dict(fields(entry.get(2, b""))).get(5, 0)
    except (IndexError, KeyError, ValueError, TypeError, AttributeError):
        return []  # Discord changed the file
    return [u for u in sorted(out, key=lambda u: -out[u]) if FAVORITE.fullmatch(u)]


def clear_name(url):
    """The name if it says something, else "". An agent cannot see the picture, so a name like togif tells it nothing."""
    name = gif_name(url)
    rest = [w for w in _JUNK.sub(" ", name).split() if len(w) > 2 and w.isalpha() and re.search("[aeiouy]", w, re.I) and not re.search("[a-z][A-Z].*[A-Z]", w)]
    return name if rest else ""


DAYS = 3  # people change how they write, so a profile is learned again after this


def today():
    return time.strftime("%Y-%m-%d")


def old(p):
    """The date is in the file and compared here, so no agent has to work it out. No date means an older file: learn again."""
    return not p.get("skip") and p.get("last_check", "") <= time.strftime("%Y-%m-%d", time.localtime(time.time() - DAYS * 86400))


def gif_name(url):
    return re.sub(r"[-_]+", " ", re.sub(r"(?i)\.(gif|webp|png|mp4|avif)$|-gif-\d+$|-\d{6,}$", "", urllib.parse.unquote(url.rsplit("/", 1)[-1]))).strip()[:60]


def habits(gifs, reactions, others):
    """gifs: addresses the user sent. reactions: emoji the user put on others' messages, out of `others` messages."""
    g = Counter(gifs)
    return {"gifs": [{"url": u, "times": n} for u, n in g.most_common(12)], "gifs_seen": len(gifs),
            "reactions": dict(Counter(reactions).most_common(8)), "reaction_share": round(len(reactions) / others, 2) if others else 0}


def learn(messages):
    """messages: [(unix time, text)] by the user, oldest first -> profile"""
    rows = [(t, CUSTOM.sub(r":\1:", x).strip()) for t, x in messages]
    rows = [(t, re.sub(r"https?://\S+|<[@#]\S+>", "", x).strip()) for t, x in rows if "```" not in x]
    rows = [(t, x) for t, x in rows if x]
    posts = [x for _, x in rows if x.startswith("#") or len(x.split()) > 60]  # announcements are not how someone chats
    rows = [(t, x) for t, x in rows if x not in posts]
    if not rows:
        return None
    texts = [x for _, x in rows]
    part = lambda f: round(sum(map(bool, map(f, texts))) / len(texts), 2)
    words = [re.findall(r"[^\W_]+(?:['\u2019][^\W_]+)?", x) for x in texts]
    count = Counter(w.lower() for ws in words for w in ws)
    sizes = sorted(len(w) for w in words)
    bursts, run = [], 1
    for (a, _), (b, _) in zip(rows, rows[1:]):
        if b - a <= 60:
            run += 1
        else:
            bursts.append(run)
            run = 1
    bursts.append(run)
    letters = [x for x in texts if x[0].isalpha()]
    bare = sum(count[w] for w in ("im", "ive", "dont", "cant", "wont", "didnt", "doesnt", "isnt", "thats", "whats"))
    full = sum(n for w, n in count.items() if re.fullmatch(r"(i|don|can|won|didn|doesn|isn|that|what)['\u2019](m|ve|t|s)", w))
    faces = Counter(e for x in texts for e in EMOJI.findall(x))
    return {
        "messages": len(texts),
        "posts": len(posts),
        "post_words": int(statistics.median(len(x.split()) for x in posts)) if posts else 0,
        "posts_with_heading": sum(x.startswith("#") for x in posts),
        "words_typical": int(statistics.median(sizes)),
        "words_long": sizes[min(len(sizes) - 1, int(len(sizes) * 0.9))],
        "in_a_row": round(statistics.mean(bursts), 1),
        "starts_lowercase": round(sum(x[0].islower() for x in letters) / len(letters), 2) if letters else 0,
        "ends_with_period": part(lambda x: x.endswith(".") and not x.endswith("..")),
        "exclamation": part(lambda x: "!" in x),
        "emoji": part(EMOJI.search),
        "top_emoji": [e for e, n in faces.most_common(5) if n > 1],
        "no_apostrophe": round(bare / (bare + full), 2) if bare + full >= 3 else None,
        "casual_words": [w for w, n in count.most_common(400) if w in CASUAL and n > 1][:18],
    }


def describe(p):
    out = [f"usually {p['words_typical']} words, rarely over {p['words_long']}"]
    if p["in_a_row"] >= 1.6:
        out.append(f"often {round(p['in_a_row'])} short messages in a row")
    out.append("starts lowercase" if p["starts_lowercase"] >= 0.65 else "starts with a capital" if p["starts_lowercase"] <= 0.35 else "mixes capitals and lowercase")
    out.append("almost never ends with a period" if p["ends_with_period"] <= 0.12 else "often ends with a period" if p["ends_with_period"] >= 0.4 else "sometimes ends with a period")
    if p["exclamation"] <= 0.04:
        out.append("no exclamation marks")
    elif p["exclamation"] >= 0.25:
        out.append("many exclamation marks")
    out.append("almost no emoji" if p["emoji"] <= 0.03 else "uses emoji " + " ".join(p["top_emoji"]))
    if p["no_apostrophe"] is not None and p["no_apostrophe"] >= 0.6:
        out.append("writes dont, cant, im")
    if p["casual_words"]:
        out.append("words: " + " ".join(p["casual_words"]))
    if p.get("posts", 0) >= 3:
        out.append(f"also writes longer posts, about {p['post_words']} words" + (", with a # heading" if p["posts_with_heading"] > p["posts"] / 2 else "") + ": read their last one before you draft one")
    if p.get("reactions"):
        out.append("reacts with " + " ".join(e.split(":")[0] for e in p["reactions"]) + (" (rarely)" if p["reaction_share"] < 0.05 else ""))
    if p.get("gifs_seen", 0) >= 3:
        out.append(f"sends GIFs ({p['gifs_seen']} seen), see: gif TARGET")
    return "; ".join(out)


def differs(p, text):
    """Where a draft does not sound like the user."""
    out, n = [], len(re.findall(r"\w+", text))
    longest = max(len(re.findall(r"\w+", x)) for x in text.split("\n")) if text else 0
    if longest > max(p["words_long"], 2 * p["words_typical"] + 4):
        out.append(f"too long: {n} words, they rarely pass {p['words_long']} in one message. Shorten it or split it")
    if text[:1].isupper() and p["starts_lowercase"] >= 0.65 and not re.match(r"I\b", text):
        out.append("starts with a capital, they usually do not")
    if text.rstrip().endswith(".") and not text.rstrip().endswith("..") and p["ends_with_period"] <= 0.12:
        out.append("ends with a period, they almost never do")
    if "!" in text and p["exclamation"] <= 0.04:
        out.append("has an exclamation mark, they do not use them")
    if EMOJI.search(text) and p["emoji"] <= 0.03:
        out.append("has an emoji, they almost never use them")
    if re.search(r"\b\w+['\u2019](m|t|s|re|ve|ll)\b", text) and (p["no_apostrophe"] or 0) >= 0.6:
        out.append("has apostrophes, they write dont, cant, im")
    if re.search(r"[\u2013\u2014;\u201c\u201d]|^\s*[-*\u2022] ", text, re.M):
        out.append("has dashes, semicolons, curly quotes or bullets, which look machine-written")
    return out
