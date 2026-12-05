import re
import threading
import time
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, case, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Mapped, mapped_column

from db import Base, User, now

GAMES = ["mystery", "kitchen", "quiz"]
BOARD_SIZE = 10
CACHE_SECONDS = 30
RANKING = {
    "mystery": "Most cases solved, then fewest questions used in total, then whoever got there first.",
    "kitchen": "Highest total of critic scores for served dishes, then fewest redos, then whoever got there first.",
    "quiz": "Most total points across finished games, then most games finished, then whoever got there first.",
}

# What each game may report. A report outside these is a bug or a trick, and is not recorded.
OUTCOMES = {"mystery": {"won", "lost"}, "kitchen": {"served", "refused"}, "quiz": {"finished"}}
MAX_POINTS = {"mystery": 1, "kitchen": 10, "quiz": 50}
MAX_EFFORT = 100
REF_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,32}")

# The columns each board shows, named for what points and effort mean in that game.
LABELS = {"mystery": ("solved", "questions"), "kitchen": ("score", "redos"), "quiz": ("points", "games")}

clock = time.monotonic
_lock = threading.Lock()
_cache = {}


class Result(Base):
    __tablename__ = "results"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    game: Mapped[str] = mapped_column(String(10))
    game_ref: Mapped[str] = mapped_column(String(40), unique=True)
    outcome: Mapped[str] = mapped_column(String(10))
    points: Mapped[int]
    effort: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


Index("results_game_user", Result.game, Result.user_id)


def whole(value, low, high):
    return type(value) is int and low <= value <= high


def check_report(game, path, report):
    """The report a game service put in its answer, if it makes sense for this game and this path; else None."""
    if not isinstance(report, dict) or set(report) != {"game_ref", "outcome", "points", "effort"}:
        return None
    ref = report["game_ref"]
    if not isinstance(ref, str) or not REF_PATTERN.fullmatch(ref) or ref not in path.split("/"):
        return None
    if report["outcome"] not in OUTCOMES[game]:
        return None
    if not whole(report["points"], 0, MAX_POINTS[game]) or not whole(report["effort"], 0, MAX_EFFORT):
        return None
    return report


def record_result(db, user_id, game, game_ref, outcome, points, effort):
    """Saves one finished game. game_ref is unique, so the same game is only ever counted once."""
    db.add(Result(user_id=user_id, game=game, game_ref=f"{game}:{game_ref}", outcome=outcome, points=points,
                  effort=effort))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        return False
    forget_cache(game)
    return True


def ranked(db, game):
    """Every player with a result in this game, best first, by the game's own rule."""
    points = func.sum(Result.points).label("points")
    effort = func.sum(Result.effort).label("effort")
    games = func.count(Result.id).label("games")
    reached = func.max(Result.created_at).label("reached")
    order = {
        "mystery": [points.desc(), effort.asc()],
        "kitchen": [points.desc(), effort.asc()],
        "quiz": [points.desc(), games.desc()],
    }[game]
    query = (select(User.id, User.username, User.game_id, points, effort, games)
             .join(User, User.id == Result.user_id)
             .where(Result.game == game)
             .group_by(User.id, User.username, User.game_id)
             .order_by(*order, reached.asc(), User.id.asc()))
    first, second = LABELS[game]
    board = []
    for rank, row in enumerate(db.execute(query), start=1):
        second_value = row.games if game == "quiz" else row.effort
        board.append({"user_id": row.id, "rank": rank, "username": row.username, "game_id": row.game_id,
                      first: row.points, second: second_value})
    return board


# The outcome that counts as a win. The quiz has none: every quiz game simply finishes.
WINS = {"mystery": "won", "kitchen": "served"}


def my_results(db, user_id):
    """One player's own totals per game, for the profile page. Only finished games are in the results table,
    so these are honest counts of finished games, never of games started."""
    wins = func.sum(case((Result.outcome.in_(list(WINS.values())), 1), else_=0))
    query = (select(Result.game, func.count(Result.id), wins, func.sum(Result.points), func.sum(Result.effort))
             .where(Result.user_id == user_id)
             .group_by(Result.game))
    mine = {game: {"finished": 0, "wins": 0 if game in WINS else None, "points": 0, "effort": 0} for game in GAMES}
    for game, finished, won, points, effort in db.execute(query):
        mine[game] = {"finished": finished, "wins": won if game in WINS else None, "points": points,
                      "effort": effort}
    return mine


def shown(row):
    return {key: value for key, value in row.items() if key != "user_id"}


def board(db, game, player_id):
    with _lock:
        saved = _cache.get(game)
    if saved is None or clock() >= saved[0]:
        saved = (clock() + CACHE_SECONDS, ranked(db, game))
        with _lock:
            _cache[game] = saved
    everyone = saved[1]
    you = next((row for row in everyone if row["user_id"] == player_id), None)
    return {"game": game, "rule": RANKING[game], "top": [shown(row) for row in everyone[:BOARD_SIZE]],
            "you": shown(you) if you else None}


def forget_cache(game=None):
    with _lock:
        if game:
            _cache.pop(game, None)
        else:
            _cache.clear()
