import json
import re

FAKE_ANSWERS = {
    "mystery": "I was in the library all evening, dusting the old globe. I heard the clock strike midnight, "
               "and that is all I can tell you, detective.",
    "kitchen": json.dumps({
        "title": "Golden Rice and Vegetable Stir-Fry",
        "ingredients": ["2 cups cooked rice", "1 carrot, diced", "1 onion, sliced", "1 tbsp soy sauce"],
        "steps": ["Heat a pan with a little oil.", "Fry the onion and carrot for 4 minutes.",
                  "Add the rice and soy sauce and stir-fry for 3 minutes.", "Serve hot."],
    }),
    "quiz": json.dumps({"choice": 0, "reason": "I remember this one from school."}),
    # The practice judge of the eval harness (evals/graders.py rubric): it checks the plumbing, not quality.
    "evals": json.dumps({"pass": True, "reason": "The practice judge passes every reply."}),
}

FAKE_ROLES = {
    "kitchen_nutritionist": json.dumps({"calories_per_serving": 420,
                                        "tip": "Add a handful of spinach for extra iron."}),
    "kitchen_critic": json.dumps({"score": 8, "comment": "Bright, simple and well balanced.",
                                  "improvement": "A squeeze of lime at the end would lift it."}),
    "quiz_host": json.dumps({"line": "Welcome back to Quiz Showdown! Fingers on buzzers!"}),
}

FAKE_QUESTIONS = [
    ("Which planet is known as the Red Planet?", ["Mars", "Venus", "Jupiter", "Mercury"]),
    ("How many legs does a spider have?", ["Eight", "Six", "Ten", "Four"]),
    ("What do bees make?", ["Honey", "Milk", "Silk", "Wax paper"]),
    ("Which gas do plants take in from the air?", ["Carbon dioxide", "Oxygen", "Helium", "Neon"]),
    ("What is frozen water called?", ["Ice", "Steam", "Fog", "Sand"]),
    ("How many days are in a week?", ["Seven", "Five", "Six", "Eight"]),
]


def fake_question(prompt):
    """The practice question writer: the first question not already listed in the prompt. Option 0 is right."""
    for text, options in FAKE_QUESTIONS:
        if text not in prompt:
            return json.dumps({"question": text, "options": options, "correct": 0})
    text, options = FAKE_QUESTIONS[0]
    return json.dumps({"question": text, "options": options, "correct": 0})


def fake_pick(role, prompt):
    """The practice panel. The fact checker and the professor know the right answers to the practice
    questions; the rookie always buzzes the first option; the joker picks the last one for the joke."""
    choice = {"quiz_rookie": 0, "quiz_joker": 3}.get(role, 0)
    if role in ("quiz_fact_checker", "quiz_professor"):
        options = dict(re.findall(r"^([0-3])\) (.+)$", prompt, re.M))
        for text, answers in FAKE_QUESTIONS:
            if text in prompt:
                choice = next((int(n) for n, option in options.items() if option.strip() == answers[0]), 0)
    reasons = {"quiz_rookie": "Ooh! Wait, wait, I know this one!", "quiz_joker": "Arr, the last one be the best one!",
               "quiz_professor": "That one, because it matches what I taught for years."}
    return json.dumps({"choice": choice, "reason": reasons.get(role, "I checked it carefully.")})


def listed_items(prompt):
    block = re.search(r"<items>(.*?)</items>", prompt, re.S)
    return [line.strip()[2:] for line in block.group(1).splitlines() if line.strip().startswith("- ")] if block else []


def fake_reply(game, role=None, prompt=""):
    if role == "kitchen_inspector":
        return json.dumps({"usable": listed_items(prompt), "rejected": []})
    if role == "kitchen_chef":
        return FAKE_ANSWERS["kitchen"]
    if role == "quiz_writer":
        return fake_question(prompt)
    if role in ("quiz_fact_checker", "quiz_professor", "quiz_rookie", "quiz_joker"):
        return fake_pick(role, prompt)
    if role in FAKE_ROLES:
        return FAKE_ROLES[role]
    return FAKE_ANSWERS[game]
