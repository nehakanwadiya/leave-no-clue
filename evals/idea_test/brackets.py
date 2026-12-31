"""Bracket version: the AI only finds the private words, plain code swaps them for labels like [place].

No sentence is ever rewritten by the AI, so it cannot add facts or break the grammar of the rest.
"""
import difflib
import re

# Fixed patterns. These need no AI and no graphics card.
PATTERNS = [
    ("[email]", r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"),
    ("[upi id]", r"\b[\w.-]{2,}@[a-zA-Z]{2,}\b"),
    ("[pan]", r"\b[A-Z]{5}\d{4}[A-Z]\b"),
    ("[aadhaar]", r"(?<!\d)\d{4}[ -]?\d{4}[ -]?\d{4}(?!\d)"),
    ("[phone no]", r"(?<!\d)(?:\+?91[ -]?|0)?[6-9]\d{4}[ -]?\d{5}(?!\d)"),
]


def hide_numbers(text):
    for label, pattern in PATTERNS:
        text = re.sub(pattern, label, text)
    return text


def close_match(word, text):
    """The AI may write the dictionary form of a word ("Lal Qila" for "Lal Qile"). Find how the message really spells it."""
    if len(word) < 4 or word.lower() in text.lower():
        return word
    parts, n = re.findall(r"[^\s,.!?।|\[\]]+", text), len(word.split())
    options = [" ".join(parts[i:i + n]) for i in range(len(parts) - n + 1)]
    options = [o for o in options if o[:1].lower() == word[:1].lower() and o in text]
    best = max(options, key=lambda o: difflib.SequenceMatcher(None, o.lower(), word.lower()).ratio(), default="")
    return best if best and difflib.SequenceMatcher(None, best.lower(), word.lower()).ratio() >= 0.8 else word


def swap(text, words, label):
    words = [close_match(w.strip(), text) for w in words]
    for w in sorted({w.strip() for w in words if len(w.strip()) > 1}, key=len, reverse=True):
        # Do not touch text that is already inside a bracket, or part of a longer word.
        text = re.sub(r"(?<![\w\[])" + re.escape(w) + r"(?![\w\]])", label, text, flags=re.I)
    return text


def bracket(text, found):
    text = hide_numbers(text)
    text = swap(text, found["place_words"], "[place]")
    years = [w for w in found["age_words"] if re.fullmatch(r"(19|20)\d\d", w.strip())]
    text = swap(text, years, "[year]")
    return swap(text, [w for w in found["age_words"] if w not in years], "[age]")


# Ordinary words the AI sometimes marks as a place. Hiding them would hide what the person does.
ORDINARY = set("""shop market home house school college hostel hospital clinic garage office mall hotel airport station depot
temple beach street road gate class pg gym park company factory plant dukaan dukan ghar bazaar bazar chauraha chamber
दुकान घर स्कूल सरकारी_स्कूल कॉलेज हॉस्टल अस्पताल बाज़ार बाजार ऑफिस होटल ढाबा कोचिंग घाट चौकीदार शहर""".replace("_", " ").split())
STANDS_OUT = {"only", "sirf", "ekmatra", "iklauta", "iklauti", "इकलौता", "इकलौती", "एकमात्र"}


def bracket_fixed(text, found):
    """bracket(), but it keeps ordinary words, joins repeated labels and drops words like "only"."""
    named = [w for w in found["place_words"] if w.strip().lower() not in ORDINARY]
    text = bracket(text, {"place_words": named, "age_words": found["age_words"]})
    text = re.sub(r"\[place\](?:[ ,]+(?:\[place\]|" + "|".join(map(re.escape, sorted(ORDINARY, key=len, reverse=True))) + r")(?!\w))+",
                  lambda m: "[place]", text, flags=re.I)
    for w in found["standing_out_words"]:
        if w.strip().lower() in STANDS_OUT:
            text = re.sub(r"(?<!\w)" + re.escape(w.strip()) + r"(?!\w)\s*(?!\s*\d)", "", text, flags=re.I)  # keep "sirf 5": that is a count
    return text


FIND_SCHEMA = {"type": "object", "properties": {k: {"type": "array", "items": {"type": "string"}, "maxItems": 6}
               for k in ("place_words", "age_words", "standing_out_words")},
               "required": ["place_words", "age_words", "standing_out_words"]}
FIND_PROMPT = """Find the private words in a message written by someone in India. It may be in English, Hindi, or Hindi written in English letters.
Copy the exact words from the message into these lists. Use an empty list if there are none.
- place_words: PROPER NAMES of places only: cities, areas, landmarks, stations, and named schools, hospitals, malls or companies. Copy the full name.
  Never list ordinary words such as shop, dukaan, hostel, school, market, home, clinic. Never list a job, a course or an exam.
- age_words: the writer's own age, birthday number, or a year that shows it. Copy only the number or the number word.
  Never list a child's age, a time, a duration, or how many years they have worked.
- standing_out_words: words such as "only" or "sirf" when they say the writer is one of a kind.

Message:
{text}"""
