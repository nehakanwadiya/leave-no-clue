"""Tests for the plain-code rules. They need no AI, so they also run in CI. All details are made up."""
import pytest

from noclue import clues, protect, rules
from noclue.model import ModelDown


def hide(text, **words):
    hidden = rules.find_numbers(text)
    for label in ("name", "place", "company", "age"):
        hidden += rules.find_words(text, words.get(label, []), label, hidden)
    hidden += rules.find_stand_outs(text, words.get("only", []), hidden)
    return rules.render(text, hidden)[0]


@pytest.mark.parametrize("text, safe", [
    ("Call 90000 00011", "Call [phone no]"),
    ("UPI rajmithai@fakebank hai", "UPI [upi id] hai"),
    ("Aadhaar 1234 5678 9012", "Aadhaar [aadhaar]"),
    ("OTP 482913 aaya", "OTP [otp] aaya"),
    ("password: abc123x", "password: [password]"),
    ("order 4821, Rs 5000, 36 hours", "order 4821, Rs 5000, 36 hours"),
])
def test_numbers(text, safe):
    assert hide(text) == safe


def test_courses_and_ordinary_words_stay():
    text = "मैं बी.एड. कर रही हूँ और गोलघर के पास हॉस्टल में रहती हूँ"
    assert hide(text, place=["बी.एड.", "गोलघर", "हॉस्टल"]) == "मैं बी.एड. कर रही हूँ और [place] के पास हॉस्टल में रहती हूँ"


@pytest.mark.parametrize("text, word, hidden", [
    ("chai bechta hoon, 20 saal ho gaye", "20", False),
    ("main 10 saal se vakil hoon", "10 saal", False),
    ("a plumber for 12 years", "12", False),
    ("main 20 saal ka hoon", "20", True),
    ("I just turned 40", "40", True),
    ("मेरी उम्र 52 साल है", "52", True),
])
def test_age_is_not_a_length_of_time(text, word, hidden):
    assert ("[age]" in hide(text, age=[word])) is hidden


def test_hindi_word_endings_still_match():
    assert hide("मैं लाल किले के पास रहता हूँ", place=["लाल किला"]) == "मैं [place] के पास रहता हूँ"


def test_words_that_are_not_in_the_message_are_ignored():
    assert hide("How do I pay for rice", place=["Paris", "Goa"]) == "How do I pay for rice"


def test_only_is_removed_but_a_count_stays():
    assert hide("I'm the only lady here", only=["only"]) == "I'm the lady here"
    assert hide("sirf 5 bachhe aate hain", only=["sirf"]) == "sirf 5 bachhe aate hain"


def test_repeated_labels_are_numbered_and_can_be_changed_back():
    text = "I went from Pune to Goa, then back to Pune"
    safe, key = rules.render(text, rules.find_words(text, ["Pune", "Goa"], "place", []))
    assert safe == "I went from [place 1] to [place 2], then back to [place 1]"
    for label, value in key.items():
        safe = safe.replace(label, value)
    assert safe == text


def answers(**changes):
    empty = {"place_words": [], "places_in_english": [], "age_words": [], "city": "unknown", "city_confidence": "none",
             "job": "unknown", "job_confidence": "none", "age_min": 0, "age_max": 0, "age_confidence": "none"}
    return {**empty, **changes}


def test_the_ai_never_sees_a_number(monkeypatch):
    seen = []
    monkeypatch.setattr(clues, "ask", lambda prompt, schema: seen.append(prompt) or {
        **answers(), "person_names": [], "company_words": [], "standing_out_words": []})
    list(protect.protect("Mera number 9000000022 hai, UPI rajmithai@fakebank, PAN ABCPE1234F"))
    assert len(seen) == 3
    for private in ("9000000022", "rajmithai", "ABCPE1234F"):
        assert not any(private in prompt for prompt in seen)


def test_second_round_when_the_guesser_still_knows(monkeypatch):
    guesses = [answers(city="Agra", city_confidence="high"), answers(city="Agra", city_confidence="high", place_words=["Taj Mahal"]), answers()]
    monkeypatch.setattr(clues, "guess", lambda text: guesses.pop(0))
    monkeypatch.setattr(clues, "find", lambda text: {k: [] for k in ("person_names", "place_words", "company_words", "age_words", "standing_out_words")})
    *_, r = protect.protect("Main Taj Mahal ke paas rehta hoon")
    assert (r.safe, r.rounds, r.before, r.after) == ("Main [place] ke paas rehta hoon", 2, {"city": "Agra"}, {})


def test_numbers_are_still_hidden_when_the_ai_is_down(monkeypatch):
    def down(text):
        raise ModelDown("off")
    monkeypatch.setattr(clues, "guess", down)
    *_, r = protect.protect("Call 90000 00011")
    assert (r.safe, r.stage) == ("Call [phone no]", "no_ai")


@pytest.mark.parametrize("text, word, hidden", [
    ("Mere pita Ramesh ji 72 saal ke hain", "72", False),
    ("My daughter is 6 and I cook at a hotel", "6", False),
    ("मेरी माँ 65 साल की हैं", "65", False),
    ("Papa ki shop hai, main 19 ka hoon", "19", True),
    ("Papa ke saath rehta hoon aur 23 saal ka hoon", "23", True),
    ("My wife and I turned 61", "61", True),
    ("My father is ill. I am 40", "40", True),
])
def test_other_peoples_ages_stay(text, word, hidden):
    assert ("[age]" in hide(text, age=[word])) is hidden


def test_the_guesser_can_still_hide_someone_elses_age():
    text = "Mere pita 72 saal ke hain"
    assert rules.find_words(text, ["72"], "age", [], from_guesser=True)


@pytest.mark.parametrize("text, word, hidden", [
    ("मैं 15 साल से मोची हूँ", "मोची", False),
    ("मैं चिकनकारी सिखाती हूँ", "चिकनकारी", False),
    ("मैं लखनऊ में रहती हूँ", "लखनऊ", True),
    ("मैं अस्सी घाट के पास रहता हूँ", "अस्सी", True),
    ("मैं पटना, बिहार से हूँ", "पटना", True),
    ("I live in Pune.", "Pune", True),
])
def test_places_from_the_guesser_get_one_more_check(text, word, hidden):
    assert bool(rules.find_words(text, [word], "place", [], from_guesser=True)) is hidden


def test_a_length_of_time_is_not_counted_as_a_known_age():
    guess = answers(age_min=20, age_max=20, age_confidence="high")
    assert protect.fairly_sure(guess, "मैं सिखाती हूँ, 20 साल हो गए") == {}
    assert protect.fairly_sure(guess, "मैं 20 साल की हूँ") == {"age": "20"}


@pytest.mark.parametrize("text, safe", [
    ("I am Joseph, a fisherman", "I am [name], a fisherman"),
    ("Main Imran, electrician", "Main [name], electrician"),
    ("Main Rahul Verma hoon", "Main [name] hoon"),
    ("I'm Asha and I sew clothes", "I'm [name] and I sew clothes"),
    ("I am Indian.", "I am Indian."),
    ("Main Student hoon", "Main Student hoon"),
    ("I am Very happy", "I am Very happy"),
    ("Main Delhi me rehta hoon", "Main Delhi me rehta hoon"),
])
def test_introductions(text, safe):
    assert hide(text) == safe
