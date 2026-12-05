import pytest
from sqlalchemy import func, select

import results
from conftest import PASSWORD

PLAYERS = ["amir", "bella", "chong"]
FINISH = {"mystery": "games/{ref}/confirm", "kitchen": "orders/{ref}", "quiz": "games/{ref}/finish"}


def sign_up(client, name):
    client.post("/auth/register", json={"email": f"{name}@example.com", "username": name,
                                        "password": PASSWORD, "password_again": PASSWORD})
    assert client.post("/auth/login", json={"email": f"{name}@example.com", "password": PASSWORD}).status_code == 200
    return client.get("/me").json()


def finish(client, game, ref, outcome, points, effort):
    """The game service says the game is over. (In the tests, the pretend game repeats what it is told.)"""
    path = "/games/" + game + "/" + FINISH[game].format(ref=ref)
    report = {"game_ref": ref, "outcome": outcome, "points": points, "effort": effort}
    response = client.post(path, json={"game_says": report})
    assert response.status_code == 200
    return response


def rows(session, game=None):
    query = select(func.count()).select_from(results.Result)
    if game:
        query = query.where(results.Result.game == game)
    return session.scalar(query)


@pytest.fixture(autouse=True)
def fresh_boards():
    results.forget_cache()
    yield
    results.forget_cache()


# --- the four tests from the brief ---

def test_three_players_one_game_each_and_each_board_shows_only_its_own_game(client, session):
    for n, name in enumerate(PLAYERS):
        sign_up(client, name)
        finish(client, "mystery", f"m{n}", "won", 1, 3 + n)
        finish(client, "kitchen", f"k{n}", "served", 7 + n, 0)
        finish(client, "quiz", f"q{n}", "finished", 10 * (n + 1), 5)
    mystery = client.get("/leaderboard/mystery").json()
    kitchen = client.get("/leaderboard/kitchen").json()
    quiz = client.get("/leaderboard/quiz").json()
    assert [r["username"] for r in mystery["top"]] == ["amir", "bella", "chong"], "fewest questions first"
    assert [r["username"] for r in kitchen["top"]] == ["chong", "bella", "amir"]
    assert [r["username"] for r in quiz["top"]] == ["chong", "bella", "amir"]
    assert [r["questions"] for r in mystery["top"]] == [3, 4, 5] and "score" not in mystery["top"][0]
    assert [r["score"] for r in kitchen["top"]] == [9, 8, 7] and "questions" not in kitchen["top"][0]
    assert [r["points"] for r in quiz["top"]] == [30, 20, 10]
    assert rows(session, "mystery") == rows(session, "kitchen") == rows(session, "quiz") == 3


def test_a_fake_score_sent_from_the_page_fails(client, session):
    sign_up(client, "amir")
    assert client.post("/leaderboard/quiz", json={"points": 9999}).status_code == 405, "no route takes a score"
    cheat = {"report": {"game_ref": "abc", "outcome": "finished", "points": 9999, "effort": 5}}
    assert client.post("/games/quiz/games/abc/answer", json=cheat).status_code == 200
    assert rows(session) == 0, "a report in what the page sends is ignored; only the game's answer counts"


def test_the_same_finish_message_sent_twice_is_counted_once(client, session):
    sign_up(client, "amir")
    finish(client, "quiz", "q1", "finished", 40, 5)
    finish(client, "quiz", "q1", "finished", 40, 5)
    assert rows(session, "quiz") == 1
    assert client.get("/leaderboard/quiz").json()["top"][0]["points"] == 40


def test_a_deleted_account_disappears_from_every_board(client, session):
    sign_up(client, "bella")
    sign_up(client, "amir")
    for game, ref, outcome, points in (("mystery", "m1", "won", 1), ("kitchen", "k1", "served", 9),
                                       ("quiz", "q1", "finished", 50)):
        finish(client, game, ref, outcome, points, 0)
    for game in results.GAMES:
        assert client.get(f"/leaderboard/{game}").json()["top"][0]["username"] == "amir"
    assert client.post("/account/delete", json={"password": PASSWORD}).status_code == 200
    sign_up(client, "bella")
    for game in results.GAMES:
        assert "amir" not in str(client.get(f"/leaderboard/{game}").json()), game
    assert rows(session) == 0


# --- checks on what a game reports ---

@pytest.mark.parametrize("game, report", [
    ("quiz", {"game_ref": "q1", "outcome": "finished", "points": 9999, "effort": 5}),
    ("quiz", {"game_ref": "q1", "outcome": "won", "points": 10, "effort": 5}),
    ("mystery", {"game_ref": "q1", "outcome": "won", "points": 5, "effort": 1}),
    ("kitchen", {"game_ref": "q1", "outcome": "served", "points": 11, "effort": 0}),
    ("kitchen", {"game_ref": "q1", "outcome": "served", "points": 8, "effort": -1}),
    ("kitchen", {"game_ref": "q1", "outcome": "served", "points": "8", "effort": 0}),
    ("quiz", {"game_ref": "OTHER", "outcome": "finished", "points": 10, "effort": 5}),
    ("quiz", {"game_ref": "q1", "outcome": "finished", "points": 10}),
])
def test_a_report_that_does_not_make_sense_is_not_recorded(client, session, game, report):
    sign_up(client, "amir")
    path = "/games/" + game + "/" + FINISH[game].format(ref="q1")
    client.post(path, json={"game_says": report})
    assert rows(session) == 0


# --- ranking rules and what is shown ---

def test_the_board_shows_only_username_and_game_id(client):
    me = sign_up(client, "amir")
    finish(client, "quiz", "q1", "finished", 30, 5)
    row = client.get("/leaderboard/quiz").json()["top"][0]
    assert set(row) == {"rank", "username", "game_id", "points", "games"}
    assert row["game_id"] == me["game_id"] and "@" not in str(row)


def test_mystery_counts_solved_cases_then_fewest_questions(client):
    sign_up(client, "amir")
    finish(client, "mystery", "a1", "won", 1, 10)
    finish(client, "mystery", "a2", "lost", 0, 2)
    sign_up(client, "bella")
    finish(client, "mystery", "b1", "won", 1, 4)
    top = client.get("/leaderboard/mystery").json()["top"]
    assert [(r["username"], r["solved"], r["questions"]) for r in top] == [("bella", 1, 4), ("amir", 1, 12)]


def test_kitchen_counts_only_served_dishes_then_fewest_redos(client):
    sign_up(client, "amir")
    finish(client, "kitchen", "a1", "refused", 0, 2)
    finish(client, "kitchen", "a2", "served", 8, 1)
    sign_up(client, "bella")
    finish(client, "kitchen", "b1", "served", 8, 0)
    top = client.get("/leaderboard/kitchen").json()["top"]
    assert [(r["username"], r["score"], r["redos"]) for r in top] == [("bella", 8, 0), ("amir", 8, 3)]


def test_quiz_ties_go_to_more_games_finished_then_to_who_got_there_first(client):
    sign_up(client, "amir")
    finish(client, "quiz", "a1", "finished", 30, 5)
    sign_up(client, "bella")
    finish(client, "quiz", "b1", "finished", 20, 5)
    finish(client, "quiz", "b2", "finished", 10, 5)
    sign_up(client, "chong")
    finish(client, "quiz", "c1", "finished", 30, 5)
    top = client.get("/leaderboard/quiz").json()["top"]
    assert [r["username"] for r in top] == ["bella", "amir", "chong"]
    assert [r["rank"] for r in top] == [1, 2, 3]


def test_you_see_your_own_place_even_outside_the_top(client, monkeypatch):
    monkeypatch.setattr(results, "BOARD_SIZE", 1)
    sign_up(client, "amir")
    finish(client, "quiz", "a1", "finished", 50, 5)
    sign_up(client, "bella")
    finish(client, "quiz", "b1", "finished", 10, 5)
    board = client.get("/leaderboard/quiz").json()
    assert [r["username"] for r in board["top"]] == ["amir"]
    assert board["you"]["username"] == "bella" and board["you"]["rank"] == 2


def test_each_board_says_its_rule_in_words(client):
    sign_up(client, "amir")
    for game in results.GAMES:
        assert client.get(f"/leaderboard/{game}").json()["rule"] == results.RANKING[game]


def test_an_unknown_board_is_404_and_boards_need_sign_in(client):
    assert client.get("/leaderboard/quiz").status_code == 401
    sign_up(client, "amir")
    assert client.get("/leaderboard/chess").status_code == 404


def test_the_board_is_cached_for_30_seconds(client, session, monkeypatch):
    sign_up(client, "amir")
    now = [1000.0]
    monkeypatch.setattr(results, "clock", lambda: now[0])
    assert client.get("/leaderboard/quiz").json()["top"] == []
    user = session.scalar(select(results.User).where(results.User.username == "amir"))
    session.add(results.Result(user_id=user.id, game="quiz", game_ref="quiz:x1", outcome="finished", points=5,
                               effort=5))
    session.commit()
    assert client.get("/leaderboard/quiz").json()["top"] == [], "still the cached board"
    now[0] += results.CACHE_SECONDS + 1
    assert client.get("/leaderboard/quiz").json()["top"][0]["points"] == 5


# --- Phase 17a: the profile page's own numbers (GET /me/results) ---

def test_my_results_count_only_my_finished_games(client):
    sign_up(client, "bella")
    finish(client, "mystery", "b1", "won", 1, 7)
    sign_up(client, "amir")  # the same browser now signs in as amir
    finish(client, "mystery", "a1", "won", 1, 10)
    finish(client, "mystery", "a2", "lost", 0, 2)
    finish(client, "kitchen", "k1", "served", 8, 1)
    finish(client, "kitchen", "k2", "refused", 0, 3)
    finish(client, "quiz", "q1", "finished", 30, 1)
    mine = client.get("/me/results").json()
    assert mine["mystery"] == {"finished": 2, "wins": 1, "points": 1, "effort": 12}
    assert mine["kitchen"] == {"finished": 2, "wins": 1, "points": 8, "effort": 4}
    assert mine["quiz"] == {"finished": 1, "wins": None, "points": 30, "effort": 1}


def test_a_new_player_sees_zeros_for_every_game(client):
    sign_up(client, "chong")
    mine = client.get("/me/results").json()
    assert set(mine) == set(results.GAMES)
    assert mine["mystery"] == {"finished": 0, "wins": 0, "points": 0, "effort": 0}
    assert mine["quiz"]["wins"] is None  # the quiz has no win or loss, only a finished game


def test_my_results_need_sign_in_and_are_never_cached(client):
    assert client.get("/me/results").status_code == 401
    sign_up(client, "amir")
    assert client.get("/me/results").headers["cache-control"] == "no-store"


# --- Recent games and achievements (GET /me/recent, GET /me/achievements): worked out by code from finished games ---

def test_recent_games_are_mine_newest_first(client):
    sign_up(client, "bella")
    finish(client, "quiz", "b1", "finished", 20, 1)
    sign_up(client, "amir")
    finish(client, "mystery", "a1", "won", 1, 6)
    finish(client, "kitchen", "k1", "served", 9, 0)
    recent = client.get("/me/recent").json()
    assert [(row["game"], row["outcome"], row["points"], row["effort"]) for row in recent] == [
        ("kitchen", "served", 9, 0), ("mystery", "won", 1, 6)]
    assert all(set(row) == {"game", "outcome", "points", "effort", "finished_at"} for row in recent)


def test_recent_games_show_at_most_the_last_ten(client):
    sign_up(client, "amir")
    for n in range(results.RECENT_SIZE + 3):
        finish(client, "quiz", f"q{n}", "finished", n, 1)
    recent = client.get("/me/recent").json()
    assert len(recent) == results.RECENT_SIZE
    assert recent[0]["points"] == results.RECENT_SIZE + 2  # the newest one


def earned(client):
    return {badge["id"] for badge in client.get("/me/achievements").json() if badge["earned"]}


def test_a_new_player_has_every_achievement_still_to_earn(client):
    sign_up(client, "chong")
    badges = client.get("/me/achievements").json()
    assert [badge["id"] for badge in badges] == [badge["id"] for badge in results.ACHIEVEMENTS]
    assert not any(badge["earned"] for badge in badges)
    assert all(badge["progress"] == 0 and badge["goal"] >= 1 for badge in badges)


def test_achievements_follow_the_finished_games(client):
    sign_up(client, "amir")
    finish(client, "mystery", "m1", "lost", 0, 12)
    assert earned(client) == {"first_game"}
    finish(client, "mystery", "m2", "won", 1, 4)
    assert {"case_closed", "sharp_detective"} <= earned(client)
    finish(client, "kitchen", "k1", "served", 9, 0)
    assert {"first_dish", "top_chef", "first_try"} <= earned(client)
    finish(client, "quiz", "q1", "finished", 50, 1)
    assert {"quiz_fan", "quiz_whiz", "perfect_quiz", "all_rounder"} <= earned(client)
    assert "master_detective" not in earned(client)


def test_a_refused_dish_or_a_lost_case_earns_no_cooking_or_detective_badge(client):
    sign_up(client, "amir")
    finish(client, "kitchen", "k1", "refused", 0, 2)
    finish(client, "mystery", "m1", "lost", 0, 3)
    assert earned(client) == {"first_game"}
    progress = {badge["id"]: badge["progress"] for badge in client.get("/me/achievements").json()}
    assert progress["regular"] == 2 and progress["master_detective"] == 0


def test_recent_and_achievements_need_sign_in_and_are_never_cached(client):
    assert client.get("/me/recent").status_code == 401
    assert client.get("/me/achievements").status_code == 401
    sign_up(client, "amir")
    assert client.get("/me/recent").headers["cache-control"] == "no-store"
    assert client.get("/me/achievements").headers["cache-control"] == "no-store"


def test_recent_games_say_their_time_in_utc_so_every_browser_reads_it_right(client):
    sign_up(client, "amir")
    finish(client, "quiz", "q1", "finished", 10, 1)
    assert client.get("/me/recent").json()[0]["finished_at"].endswith("+00:00")
