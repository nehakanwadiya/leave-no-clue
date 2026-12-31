"""Tests for the Hugging Face version, using a tiny fake model. Skipped on a laptop without PyTorch."""
import json
import os
import pathlib

import pytest

torch = pytest.importorskip("torch")
from tests import tiny_model  # noqa: E402


@pytest.fixture(scope="module")
def hosted(tmp_path_factory):
    folder = os.environ.get("NOCLUE_HOSTED_MODEL")
    if not folder:
        folder = str(tmp_path_factory.mktemp("tiny"))
        tiny_model.make(folder)
        os.environ["NOCLUE_HOSTED_MODEL"] = folder
    from noclue import hosted
    return hosted


GOOD = {"person_names": ["रीना"], "place_words": ["Hawa Mahal"], "company_words": [], "age_words": ["40"], "standing_out_words": ["only"]}


def step_through(hosted, text):
    """Offer the answer one word-piece at a time. Return how many were allowed, and the total."""
    from noclue.clues import FIND_SCHEMA
    check = hosted.OnlyThisFormat(hosted.FORMATS[id(FIND_SCHEMA)], 0)
    ids = hosted.tokenizer(text, add_special_tokens=False)["input_ids"] + [hosted.tokenizer.eos_token_id]
    for i, token in enumerate(ids):
        scores = check(torch.tensor([ids[:i]], dtype=torch.long), torch.zeros(1, hosted.WORD_COUNT))
        if scores[0, token] == float("-inf"):
            return i, len(ids)
    return len(ids), len(ids)


def test_every_part_of_the_model_loads(hosted):
    _, info = hosted.AutoModelForCausalLM.from_pretrained(hosted.MODEL, output_loading_info=True)
    assert not info["missing_keys"] and not info["mismatched_keys"]


def test_a_good_answer_is_allowed(hosted):
    done, total = step_through(hosted, json.dumps(GOOD, ensure_ascii=False))
    assert done == total


@pytest.mark.parametrize("bad", ["Sure! Here is the answer", '{"person_names": "Ravi"', '{"place_words": []'])
def test_a_wrong_format_is_blocked(hosted, bad):
    done, total = step_through(hosted, bad)
    assert done < total - 1


def test_the_model_can_only_write_in_the_format(hosted):
    from noclue.clues import GUESS_PROMPT, GUESS_SCHEMA
    assert hosted.answer(GUESS_PROMPT.format(text="Main Pune me rehta hoon"), GUESS_SCHEMA).startswith('{"place_words": [')


def test_the_model_version_is_the_same_everywhere():
    root = pathlib.Path(__file__).parent.parent
    for file in ("noclue/hosted.py", "space/README.md"):
        assert tiny_model.REVISION in (root / file).read_text(encoding="utf-8")
