from pathlib import Path

import case
import case_search

SERVICE = Path(__file__).resolve().parents[1]


def test_case_has_five_suspects_four_rooms_six_clues_and_weapons():
    assert len(case.SUSPECTS) == 5
    assert len(case.ROOMS) == 4
    assert sum(len(room["clues"]) for room in case.ROOMS.values()) == 6
    assert len(case.WEAPONS) >= 3


def test_every_id_is_unique():
    ids = list(case.SUSPECTS) + list(case.ROOMS) + list(case.WEAPONS)
    ids += [clue["id"] for room in case.ROOMS.values() for clue in room["clues"]]
    assert len(ids) == len(set(ids))


def test_clue_texts_finds_clues_in_any_room():
    assert case.clue_texts(["c3", "c6"]) == [
        "The main fuse switch was pulled down by hand. The fuse is not burnt.",
        "Lily's flash photo, timed 9:05 pm, shows Victor and Lily at the table.",
    ]
    assert case.clue_texts([]) == []


def test_judge_is_true_only_when_suspect_and_weapon_both_match():
    assert case.judge("s2", "w1") is True
    assert case.judge("s2", "w3") is False
    assert case.judge("s1", "w1") is False
    assert case.judge("nobody", "nothing") is False


def test_only_case_py_reads_the_solution_file():
    readers = [p.name for p in SERVICE.glob("*.py") if "solution.json" in p.read_text(encoding="utf-8")]
    assert readers == ["case.py"]


def test_public_case_for_the_page_has_no_secrets():
    public = str(case.public_case())
    assert "hides" not in public and "knows" not in public and "killer" not in public
    assert "Agnes Bramble" in public and "Library" in public


def test_case_search_finds_the_right_document():
    results = case_search.search("Where is the fuse box?")
    assert results and results[0]["source"] == "Electrician's letter"


def test_case_search_returns_nothing_for_unrelated_questions():
    assert case_search.search("What is the capital of France?") == []


# --- Phase 17 (decoration): two public facts the new page shows. No rule changes. ---

def test_public_case_gives_each_suspects_speaking_style_and_still_no_secret():
    suspects = case.public_case()["suspects"]
    assert all(set(s) == {"id", "name", "role", "alibi", "voice"} for s in suspects)
    assert {s["id"]: s["voice"] for s in suspects} == {s_id: s["voice"] for s_id, s in case.SUSPECTS.items()}
