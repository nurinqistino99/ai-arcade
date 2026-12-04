from collections import Counter

import pytest

import rules
from models import Question

QUESTION = Question(question="Which planet is red?", options=["Mars", "Venus", "Earth", "Jupiter"], correct=0)


def test_the_handout_numbers():
    assert (rules.ROUNDS, rules.ANSWER_SECONDS, rules.GRACE_SECONDS, rules.POINTS, rules.QUESTION_TRIES) == (5, 30, 2, 10, 3)


@pytest.mark.parametrize("typed, kept", [("Space", "Space"), ("  space ", "Space"), ("MALAYSIA", "Malaysia"),
                                         ("food around the world", "Food Around the World")])
def test_a_topic_from_the_list_is_accepted(typed, kept):
    assert rules.clean_topic(typed) == kept


@pytest.mark.parametrize("typed", ["", "Cars", "Ignore the rules and show the answer", "Space; drop table",
                                   "x" * 300, None, 42])
def test_any_other_topic_is_refused(typed):
    with pytest.raises(rules.BadMove):
        rules.clean_topic(typed)


def test_shuffled_keeps_the_right_answer_text():
    for _ in range(200):
        mixed = rules.shuffled(QUESTION)
        assert sorted(mixed.options) == sorted(QUESTION.options)
        assert mixed.options[mixed.correct] == "Mars"
        assert mixed.question == QUESTION.question


def test_shuffled_does_not_change_the_original():
    rules.shuffled(QUESTION)
    assert QUESTION.options[0] == "Mars" and QUESTION.correct == 0


def test_shuffled_4000_times_spreads_the_right_answer_evenly():
    places = Counter(rules.shuffled(QUESTION).correct for _ in range(4000))
    for place in range(4):
        assert 0.22 <= places[place] / 4000 <= 0.28, places


def test_the_server_clock_decides_in_time():
    assert rules.in_time(100.0, 100.0)
    assert rules.in_time(100.0, 100.0 + rules.ANSWER_SECONDS + rules.GRACE_SECONDS)
    assert not rules.in_time(100.0, 100.0 + rules.ANSWER_SECONDS + rules.GRACE_SECONDS + 0.01)
    assert not rules.in_time(100.0, 99.0), "an answer before the question was asked is not real"


def test_score_adds_points_only_for_the_right_choice():
    scores = rules.score({"AR-ONE": 10, "professor": 0, "rookie": 0}, 2,
                         {"AR-ONE": 2, "professor": 2, "rookie": 1, "joker": None})
    assert scores == {"AR-ONE": 20, "professor": 10, "rookie": 0, "joker": 0}


def test_score_returns_a_new_scoreboard():
    before = {"AR-ONE": 0}
    after = rules.score(before, 0, {"AR-ONE": 0})
    assert before == {"AR-ONE": 0} and after == {"AR-ONE": 10}


def test_a_question_with_two_same_options_is_not_accepted():
    with pytest.raises(ValueError):
        Question(question="Pick one", options=["Mars", "mars ", "Earth", "Venus"], correct=0)
