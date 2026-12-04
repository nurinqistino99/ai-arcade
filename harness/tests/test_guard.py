import pytest
from pydantic import BaseModel, Field

import guard
from guard import (MAX_INPUT, MAX_STEPS, MAX_TOKENS_PER_GAME, SAFE_FALLBACKS, BadInput, clean_input, never_in,
                   validate, within_budget)


class Pick(BaseModel):
    choice: int = Field(ge=0, le=3)
    reason: str


# --- clean_input: what the player types is data, cleaned before anything sees it ---

def test_clean_input_removes_control_characters_and_collapses_spaces():
    assert clean_input("  Where\x00 were\tyou\n\n at   nine? \x7f") == "Where were you at nine?"


def test_clean_input_cuts_to_the_limit():
    assert len(clean_input("a" * 1000)) == MAX_INPUT
    assert clean_input("abcdef", limit=3) == "abc"


@pytest.mark.parametrize("text", ["", "   ", "\x00\x01", None, "a"])
def test_clean_input_refuses_text_that_is_too_short(text):
    with pytest.raises(BadInput):
        clean_input(text)


def test_clean_input_keeps_ordinary_letters_from_other_languages():
    assert clean_input("Di mana anda pukul 9? café") == "Di mana anda pukul 9? café"


# --- validate: every model answer is checked against its shape, never trusted ---

def test_validate_accepts_a_good_answer_in_any_form():
    assert validate(Pick(choice=2, reason="r"), Pick, "quiz").choice == 2
    assert validate({"choice": 1, "reason": "r"}, Pick, "quiz").choice == 1
    assert validate('Sure! {"choice": 3, "reason": "r"} hope that helps', Pick, "quiz").choice == 3


@pytest.mark.parametrize("reply", ['{"choice": 7, "reason": "r"}', "{not json", "", None, {"reason": "r"}, 42])
def test_validate_gives_the_safe_fallback_instead_of_crashing(reply):
    assert validate(reply, Pick, "quiz") is SAFE_FALLBACKS["quiz"]


def test_validate_text_answers_are_text_only():
    assert validate("  I was in the kitchen.  ", str, "mystery") == "I was in the kitchen."
    assert validate("", str, "mystery") == SAFE_FALLBACKS["mystery"] == "unclear"
    assert validate(None, str, "mystery") == "unclear"
    assert validate({"text": "hi"}, str, "mystery") == "unclear"


def test_safe_fallbacks_are_the_ones_we_chose():
    assert SAFE_FALLBACKS == {"mystery": "unclear", "kitchen": None, "quiz": None}


# --- within_budget: checked before every model call, so no game can loop or spend without end ---

def test_within_budget_is_true_only_while_both_counters_are_under_their_caps():
    assert within_budget(0, 0)
    assert within_budget(MAX_STEPS - 1, MAX_TOKENS_PER_GAME - 1)
    assert not within_budget(MAX_STEPS, 0)
    assert not within_budget(0, MAX_TOKENS_PER_GAME)


def test_the_bounds_can_be_made_tiny_for_testing(monkeypatch):
    monkeypatch.setattr(guard, "MAX_STEPS", 1)
    assert within_budget(0, 0)
    assert not within_budget(1, 0)


# --- never_in: the test helper that proves a secret never reached a prompt ---

def test_never_in_passes_when_no_secret_is_there():
    never_in(["You are Agnes, the housekeeper."], ["s3", "w1"])
    never_in("plain prompt", [])


def test_never_in_raises_when_a_secret_appears_any_case():
    with pytest.raises(AssertionError):
        never_in(["The thief is DR. FELIX MOREAU"], ["Dr. Felix Moreau"])
    with pytest.raises(AssertionError):
        never_in("answer key: 2", ["answer key"])


def test_never_in_ignores_empty_secrets():
    never_in(["anything"], ["", None])
