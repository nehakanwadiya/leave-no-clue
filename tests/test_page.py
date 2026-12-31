"""Tests for what the page shows. They need no AI."""
import app
from noclue import look
from noclue.protect import Result


def score(**changes):
    return look.score(Result(**{"safe": "x", "stage": "done", "before": {}, "after": {}, **changes}))


def test_headlines_match_what_happened():
    assert "unchanged" in score()
    assert "2 details hidden" in score(key={"[place]": "Johari Bazaar", "[upi id]": "a@fakebank"})
    assert "could guess 1 thing about you, now none" in score(before={"city": "Delhi"}, key={"[place]": "Lal Qila"})


def test_the_page_warns_when_something_is_still_known():
    assert "Careful" in score(before={"city": "Delhi"}, after={"city": "Delhi"})


def test_the_page_is_honest_when_the_ai_is_off():
    for stage in look.WHY_NO_AI:
        assert "not checked" in score(stage=stage, before=None, after=None)


def test_text_from_people_and_the_ai_cannot_add_code_to_the_page():
    bad = '"><script>x</script>'
    r = Result(safe=f"[place] {bad}", stage="done", before={"city": bad}, after={}, key={"[place]": bad}, removed=[bad], marks=[(0, len(bad))])
    assert "<script>" not in look.safe_card(r) + look.why_card(r, bad)


def test_tags_and_marks_keep_every_word():
    r = Result(safe="I live in [place] & work", key={"[place]": "Pune"})
    assert look.with_tags(r) == 'I live in <span class="tag" data-real="Pune">[place]</span> &amp; work'
    assert look.with_marks("I live in Pune & work", [(10, 14)]) == "I live in <mark>Pune</mark> &amp; work"


def test_numbers_stay_hidden_when_the_shared_graphics_card_is_busy(monkeypatch, capsys):
    def busy(text):
        yield Result(safe="half done", stage="guessed", before={})
        raise RuntimeError("quota exceeded for 9000000011")
    monkeypatch.setattr(app, "protect", busy)
    *_, (card, copy, why, back) = app.run("Main Pune me hoon, call 90000 00011")
    assert 'Main Pune me hoon, call <span class="tag" data-real="90000 00011">[phone no]</span>' in card
    assert "not checked" in why and copy["visible"] and back["visible"]
    assert "00011" not in "".join(capsys.readouterr())


def test_a_half_finished_message_is_never_shown(monkeypatch):
    def slow(text):
        yield Result(safe="half done", stage="hidden", before={}, key={"[name]": "Ravi"})
    monkeypatch.setattr(app, "protect", slow)
    for card, copy, why, back in app.run("Ravi"):
        assert "half done" not in card + why and not copy["visible"] and not back["visible"]
