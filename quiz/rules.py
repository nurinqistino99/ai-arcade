import random
import re

ROUNDS = 5
ANSWER_SECONDS = 30
GRACE_SECONDS = 2
POINTS = 10
QUESTION_TRIES = 3
TOPIC_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9 &'\-]{1,39}")
CONTESTANT_NAMES = {"rookie": "Zippy Lee", "professor": "Professor Aminah Hart", "joker": "Captain Pun"}
TOPICS = ["Animals", "Space", "Malaysia", "Food Around the World", "Science", "Geography", "Sports", "Inventions"]


class BadMove(ValueError):
    pass


def clean_topic(topic):
    text = " ".join(str(topic).split()) if isinstance(topic, str) else ""
    if not TOPIC_PATTERN.fullmatch(text):
        raise BadMove("Please pick a topic from the list.")
    for allowed in TOPICS:
        if allowed.lower() == text.lower():
            return allowed
    raise BadMove("Please pick a topic from the list.")


def shuffled(question):
    right_text = question.options[question.correct]
    options = random.sample(question.options, k=len(question.options))
    return question.model_copy(update={"options": options, "correct": options.index(right_text)})


def in_time(asked_at, now):
    return asked_at <= now <= asked_at + ANSWER_SECONDS + GRACE_SECONDS


def score(scores, correct, choices):
    board = dict(scores)
    for name, choice in choices.items():
        board[name] = board.get(name, 0) + (POINTS if choice == correct else 0)
    return board
