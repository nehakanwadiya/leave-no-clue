"""Run 3: blurring and brackets on the same fresh messages. Usage: python compare.py"""
import json
import time

import run_test2 as blur
from brackets import FIND_PROMPT, FIND_SCHEMA, bracket_fixed, hide_numbers
from run_test import HERE, ask

MODEL = "qwen3.5:4b"
out = HERE / "results3_fresh.jsonl"
done = {json.loads(x)["id"] for x in out.read_text(encoding="utf-8").splitlines()} if out.exists() else set()
for m in json.loads((HERE / "messages_fresh.json").read_text(encoding="utf-8")):
    if m["id"] in done:
        continue
    text = hide_numbers(m["text"])
    a = blur.run_one(MODEL, {**m, "text": text})
    t = time.time()
    found, _, _ = ask(MODEL, FIND_PROMPT.format(text=text), FIND_SCHEMA)
    safe = bracket_fixed(text, found)
    sec = round(time.time() - t, 2)
    after, _, _ = ask(MODEL, blur.GUESS_PROMPT.format(text=safe), blur.GUESS_SCHEMA)
    row = {"id": m["id"], "lang": m["lang"], "text": m["text"], "before": a["before"],
           "blur": {"safe": a["safe"], "after": a["after"], "left": a["clues_left"], "seconds": a["seconds"][0]},
           "brackets": {"found": found, "safe": safe, "after": after, "seconds": sec,
                        "left": [w for w in m["must_go"] if w.lower() in safe.lower()]}}
    with out.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
T = {m["id"]: m for m in json.loads((HERE / "messages_fresh.json").read_text(encoding="utf-8"))}
R = [json.loads(x) for x in out.read_text(encoding="utf-8").splitlines()]
import score, statistics
for r in R:
    g = lambda d: f'{d["city"]}({d["city_confidence"][0]}) {d["job"]}({d["job_confidence"][0]}) {d["age_min"]}-{d["age_max"]}({d["age_confidence"][0]})'
    print(f'\n#{r["id"]} {r["text"]}\n  guess   : {g(r["before"])}')
    for k in ("blur", "brackets"):
        print(f'  {k:8}: {r[k]["safe"]}\n            then {g(r[k]["after"])} {r[k]["seconds"]:.0f}s {"LEFT " + str(r[k]["left"]) if r[k]["left"] else ""}')
print()
for k in ("blur", "brackets"):
    c = [score.right("city", r[k]["after"], T[r["id"]]) for r in R]
    print(k, "clue left:", sum(bool(r[k]["left"]) for r in R), "| city still guessed:", c.count(True), "of", len(c) - c.count(None), "| middle seconds:", statistics.median(r[k]["seconds"] for r in R))
c = [score.right("city", r["before"], T[r["id"]]) for r in R]; print("city guessed before:", c.count(True), "of", len(c) - c.count(None))
