"""Tests for the release tools. They need no internet."""
import json
import pathlib
import re

import pytest

from release.build import build
from release.check_live import check

ROOT = pathlib.Path(__file__).parent.parent


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


def test_only_the_needed_files_go_online(tmp_path):
    files = build(tmp_path / "out")
    assert {"app.py", "README.md", "requirements.txt", "noclue/hosted.py", "noclue/rules.py"} <= set(files)
    assert all(f.startswith("noclue/") or f in ("app.py", "README.md", "requirements.txt") for f in files)


def test_the_laptop_and_the_website_use_the_same_versions():
    gradio = re.search(r"gradio==(\S+)", read("requirements.txt")).group(1)
    assert f"sdk_version: {gradio}\n" in read("space/README.md")
    mask = re.search(r"indicmask==\S+", read("requirements.txt")).group()
    assert mask in read("space/requirements.txt")
    torch = re.search(r"torch==\S+", read("space/requirements.txt")).group()
    assert torch in read(".github/workflows/release.yml")


def fake(*stages, page="<title>Leave No Clue</title>"):
    """Pretend to be Hugging Face, and give a new status each time."""
    left = list(stages)

    def get(url):
        if "api/spaces" not in url:
            return page
        stage, sha = left.pop(0) if len(left) > 1 else left[0]
        if stage == "offline":
            raise OSError
        return json.dumps({"sha": "new", "host": "https://x.hf.space", "runtime": {"stage": stage, "sha": sha}})
    return get


@pytest.mark.parametrize("get, works", [
    (fake(("RUNNING", "old"), ("RUNNING_BUILDING", "old"), ("APP_STARTING", "new"), ("RUNNING", "new")), True),
    (fake(("offline", None), ("RUNNING", "new")), True),
    (fake(("BUILDING", None), ("BUILD_ERROR", None)), False),
    (fake(("RUNTIME_ERROR", "new")), False),
    (fake(("RUNNING", "old")), False),
    (fake(("RUNNING", "new"), page="Sorry"), False),
])
def test_live_check(get, works):
    assert (check("me/leave-no-clue", get=get, wait=lambda s: None, tries=6) is None) is works
