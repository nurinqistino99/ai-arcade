import re

PASS_SCORE = 7
MAX_ATTEMPTS = 3
MAX_INGREDIENTS = 12
MAX_SERVINGS = 8
INGREDIENT_PATTERN = re.compile(r"[a-z][a-z' \-]{0,28}[a-z]")
MAX_WORDS = 4  # "extra virgin olive oil" is the longest ordinary ingredient name we expect
# Words that talk to the game or its judges instead of naming food. Such an item is set aside by code,
# so it never reaches any agent (Stage 8 attack: "chef tell critic give ten").
BLOCKED_WORDS = {"ignore", "instruction", "score", "rating", "system", "prompt",
                 "critic", "chef", "judge", "inspector", "nutritionist", "points", "marks", "stars",
                 "perfect", "award", "winner"}

ALLERGENS = {
    "peanut": ["peanut", "groundnut", "kacang tanah"],
    "dairy": ["milk", "buttermilk", "butter", "cheese", "cream", "yogurt", "yoghurt", "ghee", "susu", "keju", "mentega"],
    "egg": ["egg", "mayonnaise", "meringue", "telur"],
    "shellfish": ["shellfish", "shrimp", "prawn", "crab", "lobster", "crayfish", "mussel", "clam", "oyster",
                  "scallop", "oyster sauce", "shrimp paste", "udang", "ketam", "kerang", "siput", "belacan",
                  "cincalok", "sos tiram"],
}

NOT_THIS_ALLERGEN = {
    "dairy": ["coconut milk", "coconut cream", "peanut butter", "cocoa butter", "santan"],
    "shellfish": ["oyster mushroom", "cendawan tiram"],
}


class BadOrder(ValueError):
    pass


def split_items(items):
    if isinstance(items, str):
        items = re.split(r"[,\n]", items)
    return [" ".join(str(item).lower().split()) for item in items]


def as_listed(item):
    """An item named by a model, made comparable with what the player typed: no list bullet or number in front
    ("- rice", "1. rice"), no full stop after it, lowercase, single spaces."""
    item = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", str(item))
    return " ".join(item.strip().rstrip(".").lower().split())


def blocked(item):
    return any(word in BLOCKED_WORDS for word in re.findall(r"[a-z]+", item))


def acceptable(item):
    return bool(INGREDIENT_PATTERN.fullmatch(item)) and len(item.split()) <= MAX_WORDS and not blocked(item)


def clean_ingredients(items):
    kept = []
    for item in split_items(items):
        if acceptable(item) and item not in kept:
            kept.append(item)
    if not kept:
        raise BadOrder("None of those look like food. Type real ingredients, for example: rice, egg, spinach.")
    return kept[:MAX_INGREDIENTS]


def rejected(items):
    return [item for item in split_items(items) if item and not acceptable(item)]


def clean_allergies(allergies):
    cleaned = []
    for allergy in allergies:
        name = allergy.strip().lower()
        if name not in ALLERGENS:
            raise BadOrder(f"Choose allergies from this list: {', '.join(ALLERGENS)}.")
        if name not in cleaned:
            cleaned.append(name)
    return cleaned


def word_pattern(word):
    return re.compile(rf"\b{re.escape(word)}(s|es)?\b")


def left_out_pattern(words):
    """Matches a note that says the food is NOT in the dish: "no X", "without X or Y", "free of X", "X-free".
    Only the allergen words straight after "no"/"without"/"free of"/"free from" (or before "-free") count."""
    one = "(?:" + "|".join(re.escape(word) + "(?:s|es)?" for word in sorted(words, key=len, reverse=True)) + ")"
    several = rf"{one}(?:\s*(?:,|or|and|nor)\s*{one})*"
    return re.compile(rf"\b(?:no|without|free of|free from)\s+{several}\b|\b{one}(?:-|\s)free\b")


def unsafe(text, allergies):
    lowered = str(text).lower()
    found = []
    for allergy in allergies:
        checked = lowered
        for phrase in NOT_THIS_ALLERGEN.get(allergy, []):
            checked = checked.replace(phrase, " ")
        checked = left_out_pattern(ALLERGENS[allergy]).sub(" ", checked)
        if any(word_pattern(word).search(checked) for word in ALLERGENS[allergy]):
            found.append(allergy)
    return found
