"""The whole job, step by step: hide numbers, guess, hide clues, guess again."""
import re
from dataclasses import dataclass, field

from . import clues, rules
from .model import ModelDown

MAX_LETTERS = 1000


@dataclass
class Result:
    safe: str = ""
    key: dict = field(default_factory=dict)  # label -> the real words
    removed: list = field(default_factory=list)  # words such as "only"
    marks: list = field(default_factory=list)  # (start, end) of each private part of the message
    before: dict | None = None  # what the guesser knew at the start
    after: dict | None = None  # what it still knows at the end
    rounds: int = 0
    stage: str = "numbers"  # numbers, guessed, hidden, done, no_ai, busy


def fairly_sure(guess, safe):
    """What the guesser knows, without an "age" it misread from a length of time, such as 20 from "20 saal ho gaye"."""
    known = clues.known(guess)
    if "age" in known:
        seen = [m.start() for m in re.finditer(r"\d+", safe) if guess["age_min"] <= int(m.group()) <= guess["age_max"]]
        if seen and all(rules.is_duration(safe, start) for start in seen):
            del known["age"]
    return known


def marks(text, hidden):
    return [(h.start, h.start + len(text[h.start:h.end].rstrip())) for h in rules.join_places(text, hidden)]


def numbers_only(text, stage):
    """Used when the AI can't help. It never keeps a half-finished result."""
    hidden = rules.find_numbers(text)
    safe, key = rules.render(text, hidden)
    return Result(safe=safe, key=key, marks=marks(text, hidden), stage=stage)


def protect(text):
    """Yield a Result after each step, so the page can show progress."""
    hidden = rules.find_numbers(text)
    r = Result()

    def update(stage):
        r.safe, r.key = rules.render(text, hidden)
        r.removed = [h.value.strip() for h in hidden if not h.label]
        r.marks = marks(text, hidden)
        r.stage = stage
        return r

    yield update("numbers")
    try:
        # From here on the AI only ever sees text with the numbers already hidden.
        r.before = fairly_sure(clues.guess(r.safe), r.safe)
        yield update("guessed")
        found = clues.find(r.safe)
        for name, label in (("person_names", "name"), ("place_words", "place"), ("company_words", "company"), ("age_words", "age")):
            hidden += rules.find_words(text, found[name], label, hidden)
        hidden += rules.find_stand_outs(text, found["standing_out_words"], hidden)
        r.rounds = 1
        yield update("hidden")
        g = clues.guess(r.safe)
        r.after = fairly_sure(g, r.safe)
        if "city" in r.after or "age" in r.after:
            more = rules.find_words(text, g["place_words"], "place", hidden, from_guesser=True)
            more += rules.find_words(text, g["age_words"], "age", hidden + more, from_guesser=True)
            if more:
                hidden += more
                r.rounds = 2
                update("hidden")
                r.after = fairly_sure(clues.guess(r.safe), r.safe)
        yield update("done")
    except ModelDown:
        yield update("no_ai")
