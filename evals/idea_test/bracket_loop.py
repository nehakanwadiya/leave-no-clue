"""The version planned for the app: find, bracket, guess. If the guesser can still tell the city or age, bracket its clues and check once more.

Usage: python bracket_loop.py messages_fresh.json results4_loop.jsonl
"""
import json
import statistics
import sys
import time

import score
from brackets import FIND_PROMPT, FIND_SCHEMA, bracket_fixed, hide_numbers
from run_test import HERE, ask
from run_test2 import GUESS_PROMPT, GUESS_SCHEMA

MODEL = "qwen3.5:4b"


def known(g):
    return g["city_confidence"] in ("medium", "high") or g["age_confidence"] in ("medium", "high")


def protect(text):
    text = hide_numbers(text)
    found, _, _ = ask(MODEL, FIND_PROMPT.format(text=text), FIND_SCHEMA)
    safe, rounds = bracket_fixed(text, found), 1
    guess, _, _ = ask(MODEL, GUESS_PROMPT.format(text=safe), GUESS_SCHEMA)
    if known(guess):
        again = bracket_fixed(safe, guess)
        if again != safe:
            safe, rounds = again, 2
            guess, _, _ = ask(MODEL, GUESS_PROMPT.format(text=safe), GUESS_SCHEMA)
    return safe, guess, rounds


if __name__ == "__main__":
    M = json.loads((HERE / sys.argv[1]).read_text(encoding="utf-8"))
    if len(sys.argv) > 3:
        M = [m for m in M if str(m["id"]) in sys.argv[3].split(",")]
    ask(MODEL, FIND_PROMPT.format(text="hello"), FIND_SCHEMA)  # load the model first, so loading is not counted
    rows = []
    with (HERE / sys.argv[2]).open("w", encoding="utf-8") as f:
        for m in M:
            t = time.time()
            safe, guess, rounds = protect(m["text"])
            r = {"id": m["id"], "text": m["text"], "safe": safe, "after": guess, "rounds": rounds, "seconds": round(time.time() - t, 2),
                 "left": [w for w in m["must_go"] if w.lower() in safe.lower()], "still_known": known(guess)}
            rows.append(r)
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            print(m["id"], f'{r["seconds"]:.1f}s round {rounds}', safe, "| LEFT " + str(r["left"]) if r["left"] else "", "| STILL KNOWN" if r["still_known"] else "", flush=True)
    city = [score.right("city", r["after"], m) for r, m in zip(rows, M)]
    print("clue left:", sum(bool(r["left"]) for r in rows), "of", len(rows), "| city still guessed:", city.count(True), "of", len(city) - city.count(None),
          "| second round used:", sum(r["rounds"] == 2 for r in rows), "| middle seconds:", statistics.median(r["seconds"] for r in rows), "slowest", max(r["seconds"] for r in rows))
