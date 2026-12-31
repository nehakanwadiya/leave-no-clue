"""Run the real app code on the step 2 messages. Usage: python -m evals.app_test.check [messages file] [ids]"""
import json
import pathlib
import statistics
import sys
import time

from noclue.protect import protect

HERE = pathlib.Path(__file__).parent
FILE = sys.argv[1] if len(sys.argv) > 1 else "messages.json"
M = json.loads((HERE / FILE).read_text(encoding="utf-8"))
if len(sys.argv) > 2:
    M = [m for m in M if str(m["id"]) in sys.argv[2].split(",")]
list(protect("hello"))  # load the model first, so loading is not counted
rows = []
for m in M:
    t = time.time()
    *_, r = protect(m["text"])
    left = [w for w in m["must_go"] if w.lower() in r.safe.lower()]
    lost = [w for w in m["must_stay"] if w.lower() not in r.safe.lower()]
    rows.append({"id": m["id"], "safe": r.safe, "key": r.key, "removed": r.removed, "before": r.before, "after": r.after, "rounds": r.rounds,
                 "stage": r.stage, "left": left, "lost": lost, "seconds": round(time.time() - t, 2)})
    print(m["id"], r.safe, "\n   ", r.key, "| before", r.before, "| after", r.after, f'| round {r.rounds}', "| LEFT " + str(left) if left else "", "| LOST " + str(lost) if lost else "", flush=True)
if len(sys.argv) < 3:
    (HERE / FILE.replace("messages", "results")).write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
print("nothing private left:", sum(not r["left"] for r in rows), "| nothing needed hidden:", sum(not r["lost"] for r in rows), "of", len(rows),
      "| city or age still known:", sum(bool({"city", "age"} & set(r["after"] or {})) for r in rows), "(before:", str(sum(bool({"city", "age"} & set(r["before"] or {})) for r in rows)) + ")",
      "| middle seconds", statistics.median(r["seconds"] for r in rows), "| AI failed:", sum(r["stage"] == "no_ai" for r in rows))
