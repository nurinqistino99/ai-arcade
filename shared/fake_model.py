import json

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
}


def fake_reply(game):
    return FAKE_ANSWERS[game]
