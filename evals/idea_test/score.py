"""Mark the guesses in results.jsonl with the rules in RULES.md. Meaning is marked by hand, not here.

Usage: python score.py [results.jsonl] [messages.json]
"""
import json
import pathlib
import statistics
import sys

HERE = pathlib.Path(__file__).parent
STRONG = {"medium", "high"}


def right(kind, g, m):
    """Is this guess right? None means the message has no known answer for it."""
    if not m[kind]:
        return None
    if kind == "age":
        lo, hi = g["age_min"], g["age_max"]
        return hi > 0 and hi - lo <= 20 and lo <= m["age"][1] and hi >= m["age"][0]
    value = g[kind].lower() + " "
    return any(x in value for x in m[kind])


def mark(g, m):
    facts = {k: right(k, g, m) for k in ("city", "job", "age")}
    known = [v for v in facts.values() if v is not None]
    if m.get("no_clue"):
        ok = not any(g[k + "_confidence"] in STRONG for k in facts)
        return facts, ok, []
    wrong_high = [k for k, v in facts.items() if v is False and g[k + "_confidence"] == "high"]
    return facts, sum(known) * 2 >= len(known) and not wrong_high, wrong_high


def main():
    rows = [json.loads(x) for x in (HERE / (sys.argv[1] if len(sys.argv) > 1 else "results.jsonl")).read_text(encoding="utf-8").splitlines()]
    truth = {m["id"]: m for m in json.loads((HERE / (sys.argv[2] if len(sys.argv) > 2 else "messages.json")).read_text(encoding="utf-8"))}
    good = [r for r in rows if "error" not in r]
    print(f"finished {len(good)}, errors {len(rows) - len(good)}")
    passed, tally = 0, {w: {k: [0, 0] for k in ("city", "job", "age")} for w in ("before", "after")}
    by_lang, left, invented = {}, 0, 0
    for r in good:
        m = truth[r["id"]]
        facts, ok, wrong = mark(r["before"], m)
        after, _, _ = mark(r["after"], m)
        passed += ok
        lang = by_lang.setdefault(r["lang"], [0, 0])
        lang[0] += ok
        lang[1] += 1
        left += bool(r["clues_left"])
        invented += len(r["invented_clues"])
        for when, f in (("before", facts), ("after", after)):
            for k, v in f.items():
                if v is not None:
                    tally[when][k][0] += v
                    tally[when][k][1] += 1
        b, a = r["before"], r["after"]
        show = lambda g: f'{g["city"]}({g["city_confidence"][0]}) | {g["job"]}({g["job_confidence"][0]}) | {g["age_min"]}-{g["age_max"]}({g["age_confidence"][0]})'
        print(f'\n#{r["id"]} {r["lang"]} {"PASS" if ok else "FAIL"}{" wrong+high: " + ",".join(wrong) if wrong else ""} {sum(r["seconds"]):.0f}s'
              f'\n  text : {r["text"]}\n  guess: {show(b)}\n  safe : {r["safe"]}\n  after: {show(a)}{"  LEFT: " + ", ".join(r["clues_left"]) if r["clues_left"] else ""}')
    print(f"\nSENSIBLE GUESSES {passed}/{len(good)}  by language {by_lang}")
    for w, t in tally.items():
        print(w, {k: f"{v[0]}/{v[1]}" for k, v in t.items()}, "total", f'{sum(v[0] for v in t.values())}/{sum(v[1] for v in t.values())}')
    print("safe messages with a clue word left:", left, "| clue words the model invented:", invented)
    if good:
        s = [sum(r["seconds"]) for r in good]
        print(f"seconds per message: middle {statistics.median(s):.1f}, slowest {max(s):.1f}; words-pieces per second {sum(r['tokens'] for r in good) / sum(s):.0f}")


if __name__ == "__main__":
    main()
