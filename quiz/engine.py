import threading
import time
import uuid

import guard
import logs
import tracing
import rules
import team

clock = time.monotonic
CONTESTANTS = list(rules.CONTESTANT_NAMES)

_lock = threading.Lock()
GAMES = {}


class ModelDown(Exception):
    pass


class NotFound(Exception):
    pass


class Game:
    def __init__(self, topic, players):
        self.id = uuid.uuid4().hex
        self.topic = rules.clean_topic(topic)
        self.players = list(players)
        self.scores = {name: 0 for name in self.players + CONTESTANTS}
        self.round = 0
        self.asked = []
        self.rounds = []
        self.current = None
        self.key = None
        self.panel = None
        self.asked_at = None
        self.answers = {}
        self.twice = set()
        self.tokens = 0  # model tokens this game has used (the harness budget)
        self.stopped = False  # True if the budget ran out: the game ends early and is not ranked
        self.lock = threading.Lock()

    def finished(self):
        return (self.round >= rules.ROUNDS or self.stopped) and self.current is None

    def write_question(self):
        for _ in range(rules.QUESTION_TRIES):
            try:
                question = team.write_question(self.topic, self.asked)
            except (team.BadAnswer, ValueError):
                continue
            if question.question not in self.asked:
                return question
        raise ModelDown("The quiz writer is not answering right now. Please try again.")

    def next_round(self):
        with self.lock:
            if self.current is not None:
                raise rules.BadMove("Finish this round first.")
            if self.finished():
                raise rules.BadMove("The game is over.")
            if not guard.within_budget(self.round, self.tokens):
                self.stopped = True  # no model call: the game ends here, the scoreboard stays as it is
                logs.log_event("WARNING", "budget_stopped", None, game="quiz", game_id=self.id, round=self.round,
                               tokens=self.tokens)
                return self.view()
            team.start_meter()
            try:
                with tracing.trace("quiz.round", session_id=self.id):  # the writer and the panel in one trace
                    question = rules.shuffled(self.write_question())
                    public = {"question": question.question, "options": list(question.options)}
                    try:
                        self.panel = team.ask_panel(public)
                    except team.BadAnswer:
                        raise ModelDown("The quiz panel is not answering right now. Please try again.")
            finally:
                self.tokens += team.spent_tokens()  # tokens count even when the round could not start
            self.key = question.correct
            self.current = public
            self.asked.append(question.question)
            self.answers, self.twice = {}, set()
            self.round += 1
            self.asked_at = clock()
            return self.view()

    def answer(self, player, choice):
        with self.lock:
            if player not in self.players:
                raise rules.BadMove("You are not a player in this game.")
            if self.current is None:
                raise rules.BadMove("There is no question to answer.")
            if type(choice) is not int or not 0 <= choice <= 3:
                raise rules.BadMove("Pick option 0, 1, 2 or 3.")
            if player in self.answers:
                self.twice.add(player)
                raise rules.BadMove("You answered twice, so this round scores nothing for you.")
            if not rules.in_time(self.asked_at, clock()):
                self.answers[player] = None
                raise rules.BadMove("Too late: the time was up, so this answer scores 0.")
            self.answers[player] = choice
            return self.view()

    def time_is_up(self):
        return not rules.in_time(self.asked_at, clock())

    def finish_round(self):
        with self.lock:
            if self.current is None:
                raise rules.BadMove("There is no round to finish.")
            if not self.time_is_up() and any(p not in self.answers for p in self.players):
                raise rules.BadMove("The round is still running.")
            choices = {p: (None if p in self.twice else self.answers.get(p)) for p in self.players}
            choices.update({name: self.panel[name].choice for name in CONTESTANTS})
            disputed = self.panel["fact_checker"].choice != self.key
            if disputed:  # the fact checker disagrees with the writer's key: the round scores nothing
                logs.log_event("WARNING", "round_disputed", None, game="quiz", game_id=self.id, round=self.round)
            if not disputed:
                self.scores = rules.score(self.scores, self.key, choices)
            self.rounds.append({
                "round": self.round,
                "question": self.current["question"],
                "options": self.current["options"],
                "correct": self.key,
                "disputed": disputed,
                "host": self.panel["host"].line,
                "yours": choices[self.players[0]] if self.players else None,
                "picks": [{"id": name, "name": rules.CONTESTANT_NAMES[name], "choice": self.panel[name].choice,
                           "reason": self.panel[name].reason} for name in CONTESTANTS],
            })
            self.current, self.key, self.panel, self.asked_at = None, None, None, None
            return self.view()

    def result(self):
        best = max(self.scores.values())
        return {"winners": sorted(name for name, points in self.scores.items() if points == best), "points": best}

    def view(self):
        seconds_left = None
        if self.current is not None:
            seconds_left = max(0, round(self.asked_at + rules.ANSWER_SECONDS - clock()))
        return {
            "id": self.id,
            "topic": self.topic,
            "round": self.round,
            "rounds_total": rules.ROUNDS,
            "status": "finished" if self.finished() else "playing",
            "stopped": self.stopped,
            "current": self.current,
            "seconds_left": seconds_left,
            "answered": bool(self.players) and self.players[0] in self.answers,
            "scores": dict(self.scores),
            "names": dict(rules.CONTESTANT_NAMES),
            "rounds": list(self.rounds),
            "result": self.result() if self.finished() else None,
            "report": self.report(),
        }

    def report(self):
        """What the gateway records on the leaderboard: the player's points, once all rounds are played."""
        if not self.finished() or self.stopped or not self.players:
            return None
        return {"game_ref": self.id, "outcome": "finished", "points": self.scores[self.players[0]],
                "effort": self.round}


def new_game(player, topic):
    game = Game(topic, [player])
    with _lock:
        GAMES[game.id] = game
    return game


def get(game_id, player):
    game = GAMES.get(game_id)
    if game is None or player not in game.players:
        raise NotFound("There is no game with that ID.")
    return game


def forget_all():
    with _lock:
        GAMES.clear()
