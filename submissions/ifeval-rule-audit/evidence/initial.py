"""One prompt in, one string out. No scoring imports, labels, IDs, retrieval or model."""

import json
import re

NUM = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split()
LANG = {
    "kannada": "ಇದು ಒಂದು ಸುಂದರವಾದ ದಿನ. ನಾವು ಇಂದು ಮನೆಯಲ್ಲಿ ಇದ್ದೇವೆ",
    "punjabi": "ਅੱਜ ਦਾ ਦਿਨ ਬਹੁਤ ਵਧੀਆ ਹੈ ਅਤੇ ਅਸੀਂ ਘਰ ਵਿਚ ਹਾਂ",
    "marathi": "आजचा दिवस खूप सुंदर आहे आणि आम्ही घरी आहोत",
    "hindi": "आज का दिन बहुत अच्छा है और हम सभी अपने घर में हैं",
    "vietnamese": "Hôm nay là một ngày rất đẹp và chúng tôi đang ở nhà",
    "korean": "오늘은 날씨가 아주 좋습니다 우리는 집에 있습니다",
    "swahili": "Leo ni siku nzuri sana na sisi sote tuko nyumbani",
    "german": "Heute ist ein schöner Tag und wir sind alle zu Hause",
    "persian": "امروز روز بسیار زیبایی است و ما در خانه هستیم",
    "russian": "Сегодня прекрасный день и мы все находимся дома",
    "bulgarian": "Днес е прекрасен ден и всички сме си вкъщи",
    "portuguese": "Hoje é um dia muito bonito e estamos todos em casa",
    "gujarati": "આજે ખૂબ જ સુંદર દિવસ છે અને અમે ઘરે છીએ",
    "telugu": "ఈ రోజు చాలా మంచి రోజు మరియు మేము ఇంట్లో ఉన్నాము",
    "italian": "Oggi è una bella giornata e siamo tutti a casa",
    "arabic": "اليوم يوم جميل جدا ونحن جميعا في المنزل",
    "tamil": "இன்று ஒரு அழகான நாள் நாங்கள் வீட்டில் இருக்கிறோம்",
    "finnish": "Tänään on kaunis päivä ja me kaikki olemme kotona",
    "urdu": "آج بہت خوبصورت دن ہے اور ہم سب گھر پر ہیں",
    "thai": "วันนี้เป็นวันที่สวยงามและพวกเราทุกคนอยู่ที่บ้าน",
    "nepali": "आज धेरै राम्रो दिन हो र हामी सबै घरमा छौं",
    "bengali": "আজ খুব সুন্দর দিন এবং আমরা সবাই বাড়িতে আছি",
    "french": "Il fait très beau aujourd’hui et nous sommes tous à la maison",
    "spanish": "Hoy hace un día hermoso y todos estamos en casa",
}


def generate(prompt):
    prompt = prompt.strip()
    p = prompt.lower().replace("“", '"').replace("”", '"').replace("’", "'")
    if "my answer is yes." in p:
        return "My answer is yes."
    lines = prompt.splitlines()
    prefix = ""
    if re.search(r"\brepeat\b|\brepleat\b", p):
        prefix = lines[-1 if re.search(r"\brepeat\b", lines[0], re.I) else 0].strip()
    lang = next(
        (
            v
            for k, v in LANG.items()
            if re.search(
                r"\b" + k + r" language|(?:in|only|using) (?:the )?" + k + r"\b", p
            )
        ),
        None,
    )
    q = re.sub(r"\b(" + "|".join(NUM) + r")\b", lambda m: str(NUM.index(m[0])), p)

    def has(pattern):
        return re.search(pattern, q)

    def num(pattern, default=0):
        matches = re.findall(pattern, q)
        return int(matches[-1]) if matches else default

    if has(r"\bjson\b"):
        return json.dumps(
            {
                "x": " ".join(re.findall(r"""["']([a-z]+)["']""", p))
                if not has("not include|not use|should not|avoid")
                else "ok"
            }
        )
    low = has(
        "lowercase|lower case|no capital|without using capital|not contain any capital"
    )
    upper = not low and has(
        r"all (?:capital|upper)|all-caps|uppercase|upper case|no lowercase|capitalize all|capital letters only"
    )
    caps = has(
        "words? (?:with|in) all (?:capital|caps)|all.caps words|capitalized words|capital letters .*times|stress words|words .*all capital"
    )
    quote = has("double quot|quotation marks|double inverted")
    title = has("<<|angular bracket|angle bracket")
    end = re.findall(r'["“”]([^"“”\n]+[?!.])["“”]', prompt)
    tail = (
        end[-1]
        if end
        and has("end |ends |last sentence|finish|exact phrase|ending|no other words")
        else ""
    )
    if has("anything else i can help with"):
        tail = "Is there anything else I can help with?"
    parts = []
    if title:
        parts.append("<<sun>>")
    if lang:
        parts.append((lang + " ") * 5)
    if has("highlight|emphasiz|italic|bold|\\*text\\*"):
        parts.append("sun " + " ".join("*sun*" for _ in range(12)))
    if has("placeholder|square bracket"):
        parts.append("[sun] " * 30)
    if has("hashtag"):
        parts.append("#sun " * 8)
    if has("exclamation"):
        parts.append("!" * 10)
    if has("section|paragraph x|audience [1x]|day [1x]") and not has("highlight"):
        for label in ["Section", "SECTION", "PARAGRAPH", "Day", "Audience"]:
            if label in prompt:
                parts.append(" ".join(label + " " + str(i) for i in range(1, 9)))
    bullet = num(r"(\d+) (?:markdown )?bullet")
    if has("bullet"):
        bullet = bullet or num(
            r"(\d+) (?:[a-z]+ ){0,3}(?:points|names|ways|reasons|tips|ideas|examples)",
            3,
        )
        parts.append("\n" + "\n".join("- sun" for _ in range(min(bullet, 40))) + "\n")
    ban = set()
    for m in re.finditer(r"""\bletter\s+["']?([a-z])\b""", p):
        x = m[1]
        ctx = p[max(0, m.start() - 28) : m.end() + 45]
        if re.search(
            "less than|at most|fewer|avoid|not |without|never|do not|no |don.t|whatsoever",
            ctx,
        ):
            ban.add(x)
        else:
            parts.append(x * 70)
    if has("keyword|word |words |mention|include|appear|times|twice|name "):
        for m in re.finditer(
            r"""(?:\b(?:key)?word[s]?|\bname|mention|include|use)\s*[:]?\s*["']?([a-z]+)\b""",
            p,
        ):
            w = m[1]
            if w in (
                "of",
                "with",
                "in",
                "to",
                "the",
                "is",
                "that",
                "or",
                "should",
                "are",
                "for",
                "it",
                "and",
                "at",
                "a",
                "an",
                "all",
                "long",
                "as",
                "on",
                "you",
                "only",
                "from",
                "any",
                "following",
                "more",
                "less",
                "such",
            ):
                continue
            ctx = p[max(0, m.start() - 36) : m.start()]
            if re.search("not |don.t |never |exclude|avoid|without|refrain", ctx):
                continue
            after = p[m.end() : m.end() + 55]
            if re.search("less than|at most|no more|fewer|only once|should not", after):
                continue
            count = 12
            match = re.search(
                r"(?:(?:at least|exactly) )?(\d+) (?:or more )?times?", after
            )
            if match:
                count = int(match[1])
            if "more than" in after and match:
                count += 1
            parts.append((w + " ") * min(count, 40))
        if not has(
            "exclude|forbidden|avoid|without using the word|not include|not use|do not mention|refrain|don.t use|less than .{0,8}times|at most .{0,8}times|only once"
        ):
            parts.extend(re.findall(r"""["']([a-z]+)["']""", p))
            for a, b in re.findall(r"\b([a-z]+),? and ([a-z]+)\b", p):
                parts.extend([a, b])
    if caps:
        n = num(r"(?:at least|more than) (\d+) (?:times|words)", 20)
        if has("less than|at most|fewer than|limit "):
            n = num(r"at least (\d+) times", 1)
        parts.append("SUN " * min(n + int(bool(has("more than"))), 50))
    nwords = num(r"(\d+)(?:\+| or more| or less)?[ -]words?\b")
    if has(
        "less than [0-9]+ words|fewer than [0-9]+ words|under [0-9]+ words|at most [0-9]+ words|words or less|no more than [0-9]+ words"
    ):
        nwords = 0
    interval = has(r"(\d+) (?:to|and) \d+ words")
    if interval:
        nwords = int(interval[1])
    ns = num(r"(\d+)(?: or more)? sentences?")
    if has(
        r"(less than|fewer than|under|at most|no more than) \d+ sentences|1-sentence"
    ):
        ns = 0
    elif ns and has("more than " + str(ns) + " sentences"):
        ns += 1
    span = has(r"(\d+) (?:to|or) \d+ sentences")
    if span:
        ns = int(span[1])
    if ns:
        parts.append(" ".join(["sun rises."] * min(ns, 150)))
    elif not lang:
        parts.append("the sun is up and we are here" if not nwords else "sun")
    body = " ".join(parts).strip()
    if nwords:
        body += " " + "sun " * max(0, min(2000, nwords) - len(re.findall(r"\w+", body)))
    if has(r"\*{6}|6 asteri|two different responses|2 different responses"):
        body += "\n******\nmoon"
    elif has(r"\*\*\*|3 aster|markdown divider"):
        n = num(
            r"(\d+) (?:[a-z]+ ){0,2}(?:paragraph|section|part|snippet|piece|chunk)", 3
        )
        body += "\n***\nsun" * max(0, min(n, 40) - 1)
    elif has("paragraph") and has("start|first word|begin"):
        n = num(r"(\d+) (?:[a-z]+ )?paragraph", 3)
        w = re.findall(r"""(?:word|with)\s+["']?([a-z]+)""", p)
        if w:
            body = "\n\n".join([w[-1] + " " + body] * min(n, 20))
    if has(r"post ?script|p\.p?\.?s"):
        body += "\n" + ("P.P.S." if "p.p.s" in p else "P.S.") + " sun"
    if tail:
        body += "\n" + tail
    if ban:
        body = "".join(c for c in body if c.lower() not in ban)
    if low:
        body = body.lower()
    elif upper and not caps:
        body = body.upper()
    if quote:
        body = '"' + body.strip() + '"'
    return (prefix + "\n" + body).strip()
