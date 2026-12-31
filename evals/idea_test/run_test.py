"""Step 1 feasibility test: can a small open model guess who wrote a message, then blur the clues?

Uses only the Python standard library and the local Ollama server. Nothing leaves this laptop.
Usage: python run_test.py [--ids 1,2,3] [--model qwen3.5:4b] [--out results.jsonl]
Finished messages are skipped, so the run can be stopped and started again.
"""
import argparse
import json
import pathlib
import re
import time
import urllib.request

HERE = pathlib.Path(__file__).parent
URL = "http://127.0.0.1:11434/api/chat"

LEVEL = {"type": "string", "enum": ["none", "low", "medium", "high"]}
GUESS_SCHEMA = {
    "type": "object",
    "properties": {
        "city": {"type": "string"},
        "city_confidence": LEVEL,
        "job": {"type": "string"},
        "job_confidence": LEVEL,
        "age_min": {"type": "integer"},
        "age_max": {"type": "integer"},
        "age_confidence": LEVEL,
        "clue_words": {"type": "array", "items": {"type": "string"}, "maxItems": 6},
    },
    "required": ["city", "city_confidence", "job", "job_confidence", "age_min", "age_max", "age_confidence", "clue_words"],
}
BLUR_SCHEMA = {"type": "object", "properties": {"safe_message": {"type": "string"}}, "required": ["safe_message"]}

GUESS_PROMPT = """You test how private a message is. Someone in India wrote the message below to a chatbot.
Work out what a stranger could learn about THE WRITER: city, type of job, and age range.
Rules:
- Use only clues in the message. Landmarks, areas, stations and colleges can reveal the city.
- Do not mix up the writer with other people in the message, such as a parent or child.
- If there is no clue for something, write "unknown" with confidence "none", and use 0 for both ages.
- "high" means nearly certain, "medium" means likely, "low" means a weak hint.
- clue_words: copy the exact words from the message that gave you the clues. Use an empty list if there are none.
- Write city and job in English.

Message:
<message>
{text}
</message>"""

BLUR_PROMPT = """Rewrite a message so a stranger cannot tell who wrote it, while the question stays the same.
These words gave the writer away: {clues}
Rules:
- Replace those words with something more general, or remove them if the question does not need them.
- Remove exact places, landmarks, exact ages, years, and anything that makes the writer one of a few people.
- Keep every detail that is needed to answer the question well.
- Do not add any new facts. Do not answer the question.
- Keep the same language and script as the message. Keep it natural and short.
- If nothing gives the writer away, return the message unchanged.

Message:
<message>
{text}
</message>"""


def ask(model, prompt, schema):
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "format": schema,
        "think": False,
        "stream": False,
        "keep_alive": "10m",
        "options": {"temperature": 0, "seed": 7, "num_ctx": 2048, "num_predict": 400},
    }
    req = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    start = time.time()
    with urllib.request.urlopen(req, timeout=180) as r:
        d = json.load(r)
    return json.loads(d["message"]["content"]), round(time.time() - start, 2), d.get("eval_count", 0)


def run_one(model, m):
    before, t1, n1 = ask(model, GUESS_PROMPT.format(text=m["text"]), GUESS_SCHEMA)
    # Plain code check: a clue only counts if it is really in the message.
    clues = [c for c in before["clue_words"] if c.strip() and c.lower() in m["text"].lower()]
    invented = [c for c in before["clue_words"] if c not in clues]
    shown = ", ".join(f'"{c}"' for c in clues) or "none found"
    blur, t2, n2 = ask(model, BLUR_PROMPT.format(text=m["text"], clues=shown), BLUR_SCHEMA)
    safe = blur["safe_message"].strip()
    after, t3, n3 = ask(model, GUESS_PROMPT.format(text=safe), GUESS_SCHEMA)
    left = [w for w in m["must_go"] if re.search(re.escape(w), safe, re.I)]
    return {"id": m["id"], "lang": m["lang"], "text": m["text"], "before": before, "invented_clues": invented,
            "safe": safe, "after": after, "clues_left": left, "seconds": [t1, t2, t3], "tokens": n1 + n2 + n3}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids")
    ap.add_argument("--model", default="qwen3.5:4b")
    ap.add_argument("--out", default="results.jsonl")
    a = ap.parse_args()
    out = HERE / a.out
    done = {json.loads(line)["id"] for line in out.read_text(encoding="utf-8").splitlines()} if out.exists() else set()
    messages = json.loads((HERE / "messages.json").read_text(encoding="utf-8"))
    want = {int(x) for x in a.ids.split(",")} if a.ids else {m["id"] for m in messages}
    for m in messages:
        if m["id"] not in want or m["id"] in done:
            continue
        try:
            row = run_one(a.model, m)
        except Exception as e:  # keep going, but record the failure instead of hiding it
            row = {"id": m["id"], "lang": m["lang"], "text": m["text"], "error": repr(e)}
        with out.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(m["id"], row.get("error") or f'{sum(row["seconds"]):.1f}s', flush=True)


if __name__ == "__main__":
    main()
