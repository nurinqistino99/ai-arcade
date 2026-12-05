import json
from pathlib import Path

DATA = Path(__file__).parent / "data"
SOLUTION_FILE = DATA / "solution.json"
MAX_QUESTIONS = 12
MAX_QUESTION_LENGTH = 200

PUBLIC = json.loads((DATA / "case.json").read_text(encoding="utf-8"))
SUSPECTS = {s["id"]: s for s in PUBLIC["suspects"]}
ROOMS = {r["id"]: r for r in PUBLIC["rooms"]}
WEAPONS = {w["id"]: w for w in PUBLIC["weapons"]}
CLUES = {clue["id"]: clue["text"] for room in PUBLIC["rooms"] for clue in room["clues"]}
CLUE_ROOMS = {clue["id"]: room["id"] for room in PUBLIC["rooms"] for clue in room["clues"]}


def clue_texts(clue_ids):
    return [CLUES[clue_id] for clue_id in clue_ids]


def judge(suspect_id, weapon_id):
    solution = json.loads(SOLUTION_FILE.read_text(encoding="utf-8"))
    return suspect_id == solution["killer"] and weapon_id == solution["weapon"]


def public_case():
    return {
        "title": PUBLIC["title"],
        "intro": PUBLIC["intro"],
        # "voice" is how a suspect speaks (for the page's portraits). Never "knows" or "hides", never the solution.
        "suspects": [{"id": s["id"], "name": s["name"], "role": s["role"], "alibi": s["alibi"], "voice": s["voice"]}
                     for s in PUBLIC["suspects"]],
        "rooms": [{"id": r["id"], "name": r["name"]} for r in PUBLIC["rooms"]],
        "weapons": [{"id": w["id"], "name": w["name"]} for w in PUBLIC["weapons"]],
    }
