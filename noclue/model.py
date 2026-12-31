"""The only file that talks to the AI model: Ollama on a laptop, or hosted.py on Hugging Face."""
import json
import os
import urllib.request

HOSTED = bool(os.environ.get("SPACE_ID"))  # Hugging Face sets this on its own servers
URL = os.environ.get("NOCLUE_OLLAMA", "http://127.0.0.1:11434") + "/api/chat"
MODEL = os.environ.get("NOCLUE_MODEL", "qwen3.5:4b")


class ModelDown(Exception):
    """The AI model could not be reached or gave an unusable answer."""


def ollama(prompt, schema):
    body = {
        "model": MODEL, "messages": [{"role": "user", "content": prompt}], "format": schema, "think": False, "stream": False,
        "keep_alive": "15m", "options": {"temperature": 0, "seed": 7, "num_ctx": 4096, "num_predict": 500},
    }
    req = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=240) as r:
        return json.load(r)["message"]["content"]


def ask(prompt, schema):
    if HOSTED:
        from .hosted import answer
    else:
        answer = ollama
    try:
        return json.loads(answer(prompt, schema))
    except (OSError, KeyError, ValueError) as e:
        raise ModelDown(type(e).__name__) from e
