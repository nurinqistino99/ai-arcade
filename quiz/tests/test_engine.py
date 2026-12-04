import json

import pytest

import engine
import rules
from conftest import PLAYER


def right_choice(view):
    return next(i for i, text in enumerate(view["current"]["options"]) if text.startswith("Right"))


def play_round(game, choice=None):
    view = game.next_round()
    game.answer(PLAYER, right_choice(view) if choice is None else choice)
    return game.finish_round()


def test_a_new_game_checks_the_topic(panel, clock):
    with pytest.raises(rules.BadMove):
        engine.Game("Cars", [PLAYER])
    assert engine.Game("space", [PLAYER]).topic == "Space"


def test_the_key_is_stripped_before_the_panel_and_the_page_see_the_question(panel, clock):
    game = engine.Game("Space", [PLAYER])
    view = game.next_round()
    assert set(panel.shown[0]) == {"question", "options"}, "the panel gets no answer key"
    assert "correct" not in json.dumps(view["current"])
    assert game.key in range(4), "the key stays on the server, in the game"


def test_the_options_are_shuffled_before_anyone_sees_them(panel, clock, monkeypatch):
    calls = []
    monkeypatch.setattr(rules, "shuffled", lambda q: calls.append(q) or q)
    engine.Game("Space", [PLAYER]).next_round()
    assert len(calls) == 1


def test_a_right_answer_in_time_scores_points(panel, clock):
    game = engine.Game("Space", [PLAYER])
    view = game.next_round()
    clock.now += rules.ANSWER_SECONDS
    game.answer(PLAYER, right_choice(view))
    done = game.finish_round()
    assert done["scores"][PLAYER] == rules.POINTS


def test_a_late_answer_scores_zero(panel, clock):
    game = engine.Game("Space", [PLAYER])
    view = game.next_round()
    clock.now += rules.ANSWER_SECONDS + rules.GRACE_SECONDS + 1
    with pytest.raises(rules.BadMove, match="late"):
        game.answer(PLAYER, right_choice(view))
    assert game.finish_round()["scores"][PLAYER] == 0


def test_answering_twice_scores_zero_even_if_the_first_was_right(panel, clock):
    game = engine.Game("Space", [PLAYER])
    view = game.next_round()
    game.answer(PLAYER, right_choice(view))
    with pytest.raises(rules.BadMove, match="twice"):
        game.answer(PLAYER, right_choice(view))
    clock.now += rules.ANSWER_SECONDS + rules.GRACE_SECONDS + 1
    assert game.finish_round()["scores"][PLAYER] == 0


@pytest.mark.parametrize("choice", [-1, 4, "1", None, 1.0, True])
def test_a_choice_must_be_0_to_3(panel, clock, choice):
    game = engine.Game("Space", [PLAYER])
    game.next_round()
    with pytest.raises(rules.BadMove):
        game.answer(PLAYER, choice)


def test_a_stranger_cannot_answer(panel, clock):
    game = engine.Game("Space", [PLAYER])
    game.next_round()
    with pytest.raises(rules.BadMove):
        game.answer("AR-STRANGER", 0)


def test_the_round_cannot_end_early_while_the_player_can_still_answer(panel, clock):
    game = engine.Game("Space", [PLAYER])
    game.next_round()
    with pytest.raises(rules.BadMove):
        game.finish_round()
    clock.now += rules.ANSWER_SECONDS + rules.GRACE_SECONDS + 1
    assert game.finish_round()["scores"][PLAYER] == 0, "after the time it ends with no answer"


def test_the_ai_picks_stay_hidden_until_the_round_ends(panel, clock):
    game = engine.Game("Space", [PLAYER])
    view = game.next_round()
    text = json.dumps(view)
    assert "Option, because" not in text and "Ooh!" not in text
    game.answer(PLAYER, right_choice(view))
    done = game.finish_round()
    last = done["rounds"][-1]
    assert last["correct"] == right_choice(view)
    assert {pick["name"] for pick in last["picks"]} == set(rules.CONTESTANT_NAMES.values())


def test_a_next_round_cannot_start_while_one_is_open(panel, clock):
    game = engine.Game("Space", [PLAYER])
    game.next_round()
    with pytest.raises(rules.BadMove):
        game.next_round()


def test_five_rounds_end_with_a_correct_scoreboard(panel, clock):
    game = engine.Game("Space", [PLAYER])
    for number in range(rules.ROUNDS):
        view = game.next_round()
        right = right_choice(view)
        game.answer(PLAYER, right if number < 3 else (right + 1) % 4)
        done = game.finish_round()
    assert done["status"] == "finished"
    rookie = sum(rules.POINTS for r in done["rounds"] if r["correct"] == 0)
    joker = sum(rules.POINTS for r in done["rounds"] if r["correct"] == 3)
    assert done["scores"] == {PLAYER: 30, "professor": 50, "rookie": rookie, "joker": joker}
    best = max(done["scores"].values())
    assert best == 50 and done["result"]["winners"] == sorted(n for n, s in done["scores"].items() if s == best)
    with pytest.raises(rules.BadMove):
        game.next_round()


def test_each_round_has_a_new_question_and_the_writer_knows_what_was_asked(panel, clock):
    game = engine.Game("Space", [PLAYER])
    play_round(game)
    play_round(game)
    assert panel.written[1]["asked"] == ["Question number 1?"]


def test_the_writer_is_tried_again_then_the_game_reports_a_problem(panel, clock):
    game = engine.Game("Space", [PLAYER])
    panel.writer_fails = rules.QUESTION_TRIES - 1
    assert game.next_round()["current"]
    game2 = engine.Game("Space", [PLAYER])
    panel.writer_fails = rules.QUESTION_TRIES
    with pytest.raises(engine.ModelDown):
        game2.next_round()
    assert game2.view()["round"] == 0, "a failed question does not use up a round"


def test_if_the_fact_checker_disagrees_the_round_gives_no_points(panel, clock):
    panel.fact_checker_wrong = True
    game = engine.Game("Space", [PLAYER])
    done = play_round(game)
    assert done["rounds"][-1]["disputed"] is True
    assert set(done["scores"].values()) == {0}


def test_games_belong_to_their_player(panel, clock):
    game = engine.new_game(PLAYER, "Space")
    assert engine.get(game.id, PLAYER) is game
    with pytest.raises(engine.NotFound):
        engine.get(game.id, "AR-TWO")


def test_the_page_never_sees_a_model_name(panel, clock, monkeypatch):
    monkeypatch.setenv("MODEL_QUIZ_PROFESSOR", "secret-model-name")
    game = engine.Game("Space", [PLAYER])
    done = play_round(game)
    assert "secret-model-name" not in json.dumps(done)


def test_if_the_panel_fails_the_round_is_not_used_up(panel, clock, monkeypatch):
    import team

    def broken(question):
        raise team.BadAnswer("no answer")

    monkeypatch.setattr(team, "ask_panel", broken)
    game = engine.Game("Space", [PLAYER])
    with pytest.raises(engine.ModelDown):
        game.next_round()
    view = game.view()
    assert view["round"] == 0 and view["current"] is None


def test_a_finished_game_reports_the_players_points(panel, clock):
    game = engine.Game("Space", [PLAYER])
    for number in range(rules.ROUNDS):
        assert game.view()["report"] is None, "no report before the end"
        view = game.next_round()
        right = right_choice(view)
        game.answer(PLAYER, right if number < 2 else (right + 1) % 4)
        done = game.finish_round()
    assert done["report"] == {"game_ref": game.id, "outcome": "finished", "points": 20, "effort": rules.ROUNDS}
