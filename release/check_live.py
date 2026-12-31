"""After an upload, wait until the new version is really running and its page opens. Usage: python -m release.check_live NAME/SPACE"""
import json
import sys
import time
import urllib.request

BROKEN = {"BUILD_ERROR", "RUNTIME_ERROR", "CONFIG_ERROR", "NO_APP_FILE", "PAUSED", "STOPPED", "DELETING"}


def get(url):
    with urllib.request.urlopen(url, timeout=30) as r:
        return r.read().decode("utf-8")


def check(space, get=get, wait=time.sleep, tries=120, pause=20):
    """Return None when the newest version works, or a sentence that says what went wrong."""
    stage = "unknown"
    for _ in range(tries):
        try:
            info = json.loads(get(f"https://huggingface.co/api/spaces/{space}"))
            running = info.get("runtime") or {}
            stage = running.get("stage", "unknown")
            newest = running.get("sha") == info["sha"]
            if stage == "RUNNING" and newest and "Leave No Clue" in get(info["host"]):
                return None
            if stage in BROKEN and running.get("sha") in (None, info["sha"]):
                return f"The website stopped with {stage}. Open the Logs tab on https://huggingface.co/spaces/{space} to see why."
        except (OSError, ValueError, KeyError) as e:  # a short network problem, so try again
            stage = type(e).__name__
        wait(pause)
    return f"The new version was not ready in time. Last status: {stage}."


if __name__ == "__main__":
    problem = check(sys.argv[1])
    print(problem or "The new version is live.")
    sys.exit(1 if problem else 0)
