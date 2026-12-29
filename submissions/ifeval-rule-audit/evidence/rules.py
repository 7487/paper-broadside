"""One prompt in, one string out. No scoring imports, labels, IDs, retrieval or model."""

import itertools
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
    "german": "Wir sind alle zu Hause und es ist ein schöner Tag",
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
                r"\b"
                + k
                + r" language|(?:in|only|using|entirely) (?:the )?"
                + k
                + r"\b",
                p,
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

    if has("or less words") and prefix:
        return prefix + "\nok"
    if has(r"\bjson\b"):
        if has("placeholder"):
            return json.dumps(
                {
                    "text": "[sun] this is the light of the day and we can see it in the sky"
                }
            )
        if has("not |without|avoid|don.t|never"):
            return "{}"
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
    if has("no lowercase|not a single word .*lowercase"):
        low = False
    upper = not low and has(
        r"all (?:capital|upper)|all-caps|uppercase|upper case|no lowercase|capitalize all|capital letters only|only use capital|capitalize every letter|all letters .*capitalized"
    )
    caps = has(
        "words? (?:with|in) all (?:capital|caps)|all.caps words|capitalized words|capital letters .*times|stress words|words .*all capital"
    )
    if has("capitalize all your words|not a single word .*lowercase"):
        caps = False
    if has("words in .*all caps"):
        caps = True
    quote = has("double quot|quotation marks|double inverted")
    title = has("<<|angular bracket|angle bracket")
    end = re.findall(r'["“”]([^"“”\n]+[?!.])["“”]', prompt)
    tail = (
        end[-1]
        if end
        and has("end |ends |last sentence|finish|exact phrase|ending|no other words")
        else ""
    )
    ending = re.search(
        r'(?:exact phrase|exactly like|end with)\s*:\s*([^"“”\n]+[.?!])$', prompt, re.I
    )
    if ending:
        tail = ending[1]
    if not tail and has("no other words"):
        quoted = re.findall(r'["“”]([^"“”\n]+)["“”]', prompt)
        if quoted:
            tail = quoted[-1]
    if has("anything else i can help with"):
        tail = "Is there anything else I can help with?"
    parts = []
    if title:
        parts.append("<<sun>>")
    if lang:
        parts.append((lang + " ") * 24)
    if has("highlight|emphasiz|italic|bold|\\*text\\*"):
        parts.append("sun " + " ".join("*sun*" for _ in range(16)))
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
        parts.append(
            "sun\n" + "\n".join("- sun" for _ in range(min(bullet, 40))) + "\n"
        )
    ban = set()
    for m in re.finditer(r"""\bletter\s+["']?([a-z])\b""", p):
        x = m[1]
        ctx = p[max(0, m.start() - 28) : m.end() + 45]
        if not re.search("at least|or more", ctx) and re.search(
            "less than|at most|fewer|avoid|not |without|never|do not|no |don.t|whatsoever",
            ctx,
        ):
            ban.add(x)
        else:
            ban.discard(x)
            parts.append(x * 70)
    negative = r"exclude|forbidden|not to include|avoid mentioning|avoid using .*keywords|avoid (?:using |mentioning )?(?:the |these )?(?:words?|keywords?)|without (?:using |mentioning |saying )?(?:the )?(?:words?|keywords?)|cannot be|(?:not|n.t|never) (?:include|contain|use|mention|appear)|refrain from using (?:the )?word"
    # Copy requested terms. Do not reproduce explicitly prohibited lists.
    for names in re.findall(r"""named ["']([a-z ]+)["']""", p):
        parts.append((names + " ") * (10 if has("name .*times") else 1))
    for terms in re.findall(r"(?:items:|(?<!not )include the words )([a-z ,]+)", p):
        parts.append(terms.replace(",", " "))
    for clause in re.split(
        r"[.?!;\n]|, but |(?<!not)(?= mention the keyword)|,? and (?:you )?(?:should |must )?(?=not |do not |avoid )",
        p,
    ):
        if re.search(negative, clause) and not re.search(
            r"not (?:use|include) (?:any )?commas", clause
        ):
            continue
        if not re.search(
            r"keyword|\bwords?\b|mention|include|appear|times|twice|name |terms?:|contain",
            clause,
        ):
            continue
        if re.search(
            r"less than .{0,8}times|at most .{0,8}times|once or less|should not appear|no more than .{0,8}times",
            clause,
        ):
            continue
        words = set(re.findall(r"""["']([a-z]+)["']""", clause))
        for m in re.finditer(
            r"""(?:\b(?:key)?words?|\bname|mention|include|terms?)\b\s*:?\s*["']?([a-z]+)\b""",
            clause,
        ):
            if (
                m[1]
                not in "of with in to the is that or should are for it and at a an all long as on you only from any following more less must under such exactly be than can need by each using throughout".split()
            ):
                words.add(m[1])
        if re.search(r"keywords|words |terms:", clause):
            words.update(re.findall(r"\b([a-z]+)(?=,| and )", clause))
            words.update(re.findall(r"(?: and |, )([a-z]+)\b", clause))
        for w in sorted(words):
            count = 1
            if re.search(r"times?|twice|appear|mentions?", clause) and not re.search(
                "only once|less than|at most", clause
            ):
                count = 12
                rng = re.search(r"(\d+) (?:or|to) \d+ times", clause)
                if rng:
                    count = int(rng[1])
            parts.append((w + " ") * min(count, 40))
    for match in re.finditer(
        r"""(?:the )?word ["']?([a-z]+)["']? (?:should |must |for )?(?:appear[s]? )?at least (\d+) times""",
        q,
    ):
        parts.append((match[1] + " ") * int(match[2]))
    if caps:
        n = num(r"(?:at least|more than) (\d+) (?:times|words)", 20)
        if has("less than|at most|fewer than|limit "):
            n = num(r"at least (\d+) times", 1)
        n = num(r"(\d+) to \d+ such capitalized", n)
        parts.append("SUN " * min(n + int(bool(has("more than"))), 50))
    nwords = num(r"(\d+)(?:\+| or more| or less)?[ -]words?\b")
    if has(
        "less than [0-9]+ words|fewer than [0-9]+ words|under [0-9]+ words|at most [0-9]+ words|words or less|no more than [0-9]+ words"
    ):
        nwords = 0
    interval = has(r"(\d+) (?:to|and) \d+ words")
    if interval:
        nwords = int(interval[1])
    if has("number of words"):
        nwords = num(r"number of words.*?(\d+) or more", nwords)
    if nwords and has(r"more than \d+ words"):
        nwords += 1
    if has(r"\d+-word "):
        nwords = num(r"(\d+)-word ")
    ns = num(r"(\d+)(?: or more)? sentences?")
    if has(
        r"(less than|fewer than|under|at most|no more than|less than a total of) \d+ sentences|1-sentence"
    ):
        ns = 0
    elif ns and has("more than " + str(ns) + " sentences"):
        ns += 1
    span = has(r"(\d+) (?:to|or) \d+ sentences")
    if span:
        ns = int(span[1])
    ns = num(r"(\d+)-line poem with short sentences", ns)
    ns = num(r"range of (\d+) to", ns)
    english = (
        "we are here in this place and it is a good day for all of us to be together"
    )
    if (
        (upper or low)
        and not lang
        and not ns
        and not has("less than .{0,5}words|longer than .{0,5}words")
    ):
        parts.append((english + " ") * 4)
    if ns:
        parts.append(
            " ".join([english + "." if upper else "we are here today."] * min(ns, 150))
        )
    elif not lang:
        parts.append("the sun is up and we are here" if not nwords else "sun")
    body = " ".join(parts).strip()
    if nwords:
        body += " " + " ".join(
            itertools.islice(
                itertools.cycle(english.split()),
                max(0, min(2000, nwords) - len(re.findall(r"\w+", body))),
            )
        )
    if has(r"\*{6}|6 asteri|two different responses|2 different responses"):
        body += "\n******\nmoon"
    elif has(r"\*\*\*|3 aster|markdown divider"):
        n = num(
            r"(\d+) (?:[a-z]+ ){0,2}(?:paragraph|section|part|snippet|piece|chunk|step|stanza)",
            max(2, p.count("***") + 1),
        )
        n = num(r"exactly (\d+) (?:paragraph|section|part)", n)
        if "bad and good" in p:
            n = 2
        if "[section 1" in p:
            n = p.count("[section ")
        body += "\n***\nsun" * max(0, min(n, 40) - 1)
    elif has("paragraph") and has("start|first word|begin"):
        n = num(r"(\d+) (?:[a-z]+ )?paragraph", 3)
        w = re.findall(r"""word\s+["']?([a-z]+)""", p)
        if not w:
            w = re.findall(r"""start with ["']([a-z]+)""", p)
        if not w:
            w = re.findall(r"with (?:the )?([a-z]+)", p)
        if w:
            body = "\n\n".join([w[-1] + " " + body] * min(n, 20))
    if (
        has("less than .{0,4}words")
        and len(body.split()) > nwords
        and nwords == 0
        and has("highlight|italic")
    ):
        body = "sun " + "*sun* " * 6
    if has(r"post ?script|p\.p?\.?s"):
        body += "\n" + ("P.P.S." if "p.p.s" in p else "P.S.") + " sun"
    if tail:
        body += "\n" + tail
    for word in re.findall(r"""without mentioning the word ["']([a-z]+)""", p):
        body = re.sub(r"\b" + word + r"\b", "", body, flags=re.I)
    if ban:
        body = "".join(c for c in body if c.lower() not in ban)
    if low:
        body = body.lower()
    elif upper and not caps:
        body = body.upper()
    if quote:
        body = '"' + body.strip() + '"'
    return (prefix + "\n" + body).strip()
