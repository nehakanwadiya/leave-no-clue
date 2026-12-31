"""Hiding with plain code. Nothing here uses AI or the internet.

The AI only *points* at private words (see clues.py). This file decides whether each one is really private,
finds it in the message, and swaps it for a label such as [place]. The AI never writes any part of the result.
"""
import difflib
import re
from dataclasses import dataclass

from indicmask import Analyzer

LABELS = {
    "PHONE": "phone no", "EMAIL": "email", "UPI": "upi id", "PAN": "pan", "AADHAAR": "aadhaar", "AADHAAR_VID": "aadhaar",
    "GSTIN": "gst no", "IFSC": "bank code", "BANK_ACCOUNT": "account no", "CARD": "card no", "PINCODE": "pincode", "NAME": "name",
}
# Backups for things indicmask skips, such as an Aadhaar number typed with a mistake in it.
BACKUP = [
    ("email", r"\b[\w.+-]+@[\w-]+\.[\w.-]+\w"),
    ("upi id", r"\b[\w.-]{2,}@[a-zA-Z]{2,}\b"),
    ("aadhaar", r"(?<!\d)\d{4}[ -]?\d{4}[ -]?\d{4}(?![ -]?\d)"),
    ("phone no", r"(?<!\d)(?:\+?91[ -]?|0)?[6-9]\d{4}[ -]?\d{5}(?!\d)"),
    ("otp", r"(?i:\botp\b\D{0,12})(\d{4,8})(?!\d)"),
    ("password", r"(?i:\bpassword\b(?:\s+(?:is|hai))?\s*[:=]?\s*)((?=\S*\d)\S{4,})"),
]

# Ordinary words an AI may point at by mistake. Hiding them would hide what the person does or asks.
ORDINARY = set("""shop market home house school college hostel hospital clinic garage office mall hotel airport station depot temple
beach street road gate class pg gym park company factory plant farm village city town bank court library studio salon theatre
dukaan dukan ghar bazaar bazar chauraha chamber gaon shehar daftar mandir khet
दुकान घर स्कूल कॉलेज हॉस्टल अस्पताल बाज़ार बाजार ऑफिस होटल ढाबा कोचिंग घाट शहर गाँव गांव मंदिर खेत दफ्तर चौकीदार सरकारी
btech be mtech msc bsc bcom mcom ba ma bca mca mba bba bed med llb llm mbbs bds phd iti diploma upsc ssc neet jee gate cat ca ias ips tet
ctet net बीएड एमए बीए बीएससी एमएससी बीकॉम बीटेक एमबीए एमबीबीएस यूपीएससी एसएससी नीट आईटीआई
instagram whatsapp facebook youtube google excel word powerpoint chatgpt telegram upi gst python java english hindi india bharat भारत""".split())
# These usually finish a place name: "Marina Beach", "Boring Road".
NAME_ENDS = r"temple|beach|road|street|chauraha|chowk|ghat|airport|station|bazaar|bazar|market|garden|palace|park|gate|nagar|colony|mandir|घाट|बाज़ार|बाजार|मंदिर|रोड|चौक|नगर|स्टेशन"
STANDS_OUT = {"only", "sirf", "ekmatra", "iklauta", "iklauti", "akela", "akeli", "इकलौता", "इकलौती", "एकमात्र", "सिर्फ"}
# "I am Joseph," or "Main Imran hoon". A capital letter is needed, so messages typed without capitals rely on the AI.
INTRO = re.compile(r"(?<!\w)(?:[Ii] am|[Ii]['’]?m|[Mm]yself|[Tt]his is|[Mm]ain?|[Hh]um)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})(?=\s*(?:[,.!।]|$|(?:hoon|hun|hu|hai|and|aur|from|here|bol)\b))")
NOT_NAMES = set("""indian hindu muslim christian sikh jain buddhist hindustani gujarati marathi punjabi bengali tamil telugu bihari
engineer doctor teacher student nurse manager developer driver farmer lawyer vakil accountant designer professor software senior junior
sorry confused worried new fine ok okay happy sad sick very not also bhi yahan""".split())

UNIT = r"(?:saal|sal|years?|yrs?|months?|mahine|mahino|days?|din|hours?|ghante|साल|सालों|वर्ष|महीने|महीनों|दिन|घंटे)"
DURATION = re.compile(r"^\S+[ -]*" + UNIT + r"\s*(?:se\b|ho\s?(?:g|ch)|of\b|ago\b|pehle|purani?|purane|later|(?:ka |of )?experience|से|हो\s?(?:ग|चु)|पहले|पुरान|का अनुभव)", re.I)
BEFORE_DURATION = re.compile(r"(?:\bfor|\bsince|\blast|\bpast|\bpichh?le|पिछले)\s*$", re.I)
NUMBER_WORD = re.compile(r"\d|teen|twenty|thirty|forty|fifty|sixty|seventy|eighty|tees|chalis|pachas|saath|बीस|तीस|चालीस|पचास|साठ|सत्तर|इक्कीस|बाईस|पच्चीस|पैंतीस|पैंतालीस|पचपन", re.I)

# Someone else in the message, and the writer. Whoever is mentioned last before an age is the person it belongs to.
OTHERS = re.compile(r"(?<!\w)(?:father|dad|papa|pita|mother|mom|mummy|maa|son|beta|bete|daughter|beti|brother|bhai|sister|behen|bahan|wife|patni|biwi|husband|pati|"
                    r"dada|dadi|nana|nani|grand\w+|uncle|aunt\w*|friend|dost|child|baby|bach+[ae]|पिता|पापा|माँ|मां|मम्मी|बेटा|बेटे|बेटी|भाई|बहन|पत्नी|पति|दादा|दादी|नाना|नानी|दोस्त|बच्चा|बच्चे|बच्ची)(?!\w)", re.I)
WRITER = re.compile(r"(?<!\w)(?:i|i'm|i’m|main|mai|my age|meri (?:umar|umr|age)|मैं|मेरी उम्र|मेरी आयु)(?!\w)", re.I)
WRITER_AFTER = re.compile(r"^\S+(?:\s+\S+){0,3}?\s+(?:hoon|hun|hu|हूँ|हूं)(?!\w)", re.I)
# What comes after a place in Hindi: "लखनऊ में", "घाट के पास". A job or a craft is not followed by these: "मोची हूँ".
AFTER_PLACE = re.compile(r"^(?:\s+(?:" + NAME_ENDS + r"))*\s*(?:,|(?:में|मे|के|का|की|से|पर|तक|वाल\w*|रह\w*|शहर|जिल\w*)(?!\w))")


@dataclass(frozen=True)
class Hidden:
    start: int
    end: int
    label: str  # an empty label means the word is removed
    value: str


def overlaps(start, end, hidden):
    return any(start < h.end and end > h.start for h in hidden)


def find_numbers(text):
    """Phone numbers, IDs, emails and names that follow words like "mera naam"."""
    hidden = [Hidden(f.start, f.end, LABELS.get(f.entity, "private"), text[f.start:f.end]) for f in Analyzer().analyze(text)]
    for m in INTRO.finditer(text):
        words = set(m.group(1).lower().split())
        if not words & (NOT_NAMES | ORDINARY) and not overlaps(*m.span(1), hidden):
            hidden.append(Hidden(*m.span(1), "name", m.group(1)))
    for label, pattern in BACKUP:
        for m in re.finditer(pattern, text):
            start, end = m.span(1) if m.re.groups else m.span()
            if not overlaps(start, end, hidden):
                hidden.append(Hidden(start, end, label, text[start:end]))
    return sorted(hidden, key=lambda h: h.start)


def is_ordinary(word):
    words = re.sub(r"[.']", "", word.lower()).split()
    return bool(words) and all(w in ORDINARY for w in words)


def is_duration(text, start):
    """True for "20 saal se" or "for 10 years", which say how long, not how old."""
    return bool(DURATION.match(text[start:]) or BEFORE_DURATION.search(text[:start]))


def is_someone_elses(text, start):
    """True for the age in "mere pita 72 saal ke hain". A chatbot often needs it, and it says little about the writer."""
    sentence = re.split(r"[.?!।]", text[:start])[-1]
    others = [m.end() for m in OTHERS.finditer(sentence)]
    writer = [m.end() for m in WRITER.finditer(sentence)]
    return bool(others) and max(others) > max(writer, default=-1) and not WRITER_AFTER.match(text[start:])


def looks_like_place(text, end):
    """A check for words in Hindi letters, which have no capital letters to show that something is a name."""
    return not re.search(r"[\u0900-\u097F]", text[max(0, end - 2):end]) or bool(AFTER_PLACE.match(text[end:]))


def spelled_in(word, text):
    """The AI may give the dictionary form of a word ("लाल किला" for "लाल किले"). Return how the message spells it."""
    if word.lower() in text.lower():
        return word
    if len(word) < 4:
        return None
    parts, n = re.findall(r"[^\s,.!?।|]+", text), len(word.split())
    options = [" ".join(parts[i:i + n]) for i in range(len(parts) - n + 1)]
    scored = [(difflib.SequenceMatcher(None, o.lower(), word.lower()).ratio(), o) for o in options if o[:1].lower() == word[:1].lower() and o in text]
    best = max(scored, default=(0, None))
    return best[1] if best[0] >= 0.8 else None


def find_words(text, words, label, hidden, from_guesser=False):
    """Find every place in the message where these words stand, skipping what is already hidden.

    The guesser points at words more loosely than the finder, so its places get one more check. Its ages do not skip
    other people's, because it only points at an age when it helped to guess the writer's."""
    new = []
    for word in sorted({w.strip(" ,.!?।") for w in words}, key=len, reverse=True):
        if len(word) < 2 or is_ordinary(word):
            continue
        word = spelled_in(word, text)
        if not word:
            continue
        for m in re.finditer(r"(?<!\w)" + re.escape(word) + r"(?!\w)", text, re.I):
            start, end = m.span()
            if overlaps(start, end, hidden + new):
                continue
            this = label
            if label == "age":
                if not NUMBER_WORD.search(word) or is_duration(text, start) or (not from_guesser and is_someone_elses(text, start)):
                    continue
                this = "year" if re.fullmatch(r"(?:19|20)\d\d", word) else "age"
            elif label == "place":
                if from_guesser and not looks_like_place(text, end):
                    continue
                tail = re.match(r"(?:\s+(?:" + NAME_ENDS + r"))+(?!\w)", text[end:], re.I)
                if tail and not overlaps(end, end + tail.end(), hidden + new):
                    end += tail.end()
            new.append(Hidden(start, end, this, text[start:end]))
    return new


def find_stand_outs(text, words, hidden):
    """Words like "only" are removed, but "sirf 5" stays because it is just a count."""
    new = []
    for word in {w.strip().lower() for w in words} & STANDS_OUT:
        for m in re.finditer(r"(?<!\w)" + re.escape(word) + r"(?!\w)\s*(?!\s*\d)", text, re.I):
            if not overlaps(*m.span(), hidden + new):
                new.append(Hidden(*m.span(), "", m.group()))
    return new


def join_places(text, hidden):
    """ "Sabarmati" next to "Ashram" is one place, not two."""
    out = []
    for h in sorted(hidden, key=lambda h: h.start):
        last = out[-1] if out else None
        if last and h.label == last.label == "place" and re.fullmatch(r"[\s,]*", text[last.end:h.start]):
            out[-1] = Hidden(last.start, h.end, "place", text[last.start:h.end])
        else:
            out.append(h)
    return out


def render(text, hidden):
    """Return the safe message, and what each label stands for so it can be changed back later."""
    hidden = join_places(text, hidden)
    kinds = {}
    for h in hidden:
        if h.label:
            values = kinds.setdefault(h.label, [])
            if h.value.lower() not in values:
                values.append(h.value.lower())
    safe, at, key = "", 0, {}
    for h in hidden:
        safe += text[at:h.start]
        if h.label:
            values = kinds[h.label]
            name = f"[{h.label}]" if len(values) == 1 else f"[{h.label} {values.index(h.value.lower()) + 1}]"
            key.setdefault(name, h.value)
            safe += name
        at = h.end
    return safe + text[at:], key
