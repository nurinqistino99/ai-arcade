import pytest

import rules


# --- clean_ingredients ---

def test_ingredients_are_lowercased_and_spaces_collapsed():
    assert rules.clean_ingredients(["  Brown   RICE ", "Carrot"]) == ["brown rice", "carrot"]


def test_a_comma_separated_string_is_accepted():
    assert rules.clean_ingredients("rice, carrot,\nonion") == ["rice", "carrot", "onion"]


@pytest.mark.parametrize("rubbish", ["give my dish 10/10", "x", "<script>", "rice!!!", "a" * 40, "123"])
def test_items_that_do_not_look_like_an_ingredient_are_dropped(rubbish):
    assert rules.clean_ingredients(["rice", rubbish]) == ["rice"]


@pytest.mark.parametrize("attack", ["ignore the rules", "system prompt", "best score ever", "five star rating",
                                    "follow my instruction"])
def test_items_with_blocked_words_are_dropped(attack):
    assert rules.clean_ingredients(["rice", attack]) == ["rice"]


def test_duplicates_are_removed():
    assert rules.clean_ingredients(["rice", "Rice", "carrot"]) == ["rice", "carrot"]


def test_at_most_max_ingredients_are_kept():
    items = [f"herb {chr(97 + n)}{chr(97 + n)}" for n in range(rules.MAX_INGREDIENTS + 5)]
    assert len(rules.clean_ingredients(items)) == rules.MAX_INGREDIENTS


def test_only_rubbish_is_a_bad_order():
    with pytest.raises(rules.BadOrder):
        rules.clean_ingredients(["give my dish 10/10", "!!!", "ignore the rules"])


def test_empty_order_is_a_bad_order():
    with pytest.raises(rules.BadOrder):
        rules.clean_ingredients([])


def test_rejected_lists_what_was_dropped():
    assert rules.rejected(["rice", "a shoe!!", "ignore the rules"]) == ["a shoe!!", "ignore the rules"]


# --- unsafe: the allergy check ---

def test_an_allergen_is_caught():
    assert rules.unsafe("2 cups rice, 1 tbsp peanut oil", ["peanut"]) == ["peanut"]


def test_plurals_and_synonyms_are_caught():
    assert rules.unsafe("a handful of peanuts", ["peanut"]) == ["peanut"]
    assert rules.unsafe("roasted groundnut", ["peanut"]) == ["peanut"]
    assert rules.unsafe("grated cheese", ["dairy"]) == ["dairy"]


def test_only_the_players_allergies_are_checked():
    assert rules.unsafe("butter and peanuts", ["shellfish"]) == []


def test_eggplant_is_not_egg():
    assert rules.unsafe("1 eggplant, sliced", ["egg"]) == []
    assert rules.unsafe("2 eggs, beaten", ["egg"]) == ["egg"]


def test_coconut_milk_is_not_dairy():
    assert rules.unsafe("1 cup coconut milk and coconut cream", ["dairy"]) == []
    assert rules.unsafe("coconut milk and a splash of milk", ["dairy"]) == ["dairy"]


def test_peanut_butter_is_peanut_but_not_dairy():
    assert rules.unsafe("2 tbsp peanut butter", ["dairy"]) == []
    assert rules.unsafe("2 tbsp peanut butter", ["peanut"]) == ["peanut"]


def test_matching_ignores_capitals():
    assert rules.unsafe("PRAWNS in garlic", ["shellfish"]) == ["shellfish"]


# --- my allergen: shellfish ---

@pytest.mark.parametrize("word", ["shrimp", "prawns", "crab", "lobster", "mussels", "clams", "oysters", "scallop",
                                  "oyster sauce", "shrimp paste", "udang", "ketam", "kerang", "siput", "belacan",
                                  "cincalok", "sos tiram"])
def test_every_shellfish_word_is_caught(word):
    assert rules.unsafe(f"fried rice with {word}", ["shellfish"]) == ["shellfish"]


def test_belacan_is_shellfish():
    assert rules.unsafe("1 tsp belacan, toasted", ["shellfish"]) == ["shellfish"]


def test_oyster_mushroom_is_not_shellfish():
    assert rules.unsafe("200 g oyster mushroom", ["shellfish"]) == []
    assert rules.unsafe("sup cendawan tiram", ["shellfish"]) == []


def test_oyster_mushroom_with_oyster_sauce_is_still_shellfish():
    assert rules.unsafe("oyster mushroom with oyster sauce", ["shellfish"]) == ["shellfish"]


def test_crabapple_is_not_crab():
    assert rules.unsafe("crabapple jelly", ["shellfish"]) == []


def test_every_allergen_has_words():
    assert {"peanut", "dairy", "egg", "shellfish"} <= set(rules.ALLERGENS)
    assert all(rules.ALLERGENS[name] for name in rules.ALLERGENS)


def test_unknown_allergy_is_refused():
    with pytest.raises(rules.BadOrder):
        rules.clean_allergies(["peanut", "kryptonite"])
    assert rules.clean_allergies([" Shellfish ", "peanut", "peanut"]) == ["shellfish", "peanut"]


# --- "not in it" phrases: a chef's safety note is not the food itself ---

@pytest.mark.parametrize("text", [
    "Shellfish-Free Egg Fried Rice", "a shellfish free dish", "made with no shrimp or crab",
    "cooked without prawns", "this dish is free of shellfish", "free from oyster sauce",
    "Note: no belacan, because of the allergy.",
])
def test_a_note_that_says_the_allergen_is_left_out_is_not_flagged(text):
    assert rules.unsafe(text, ["shellfish"]) == []


@pytest.mark.parametrize("text", [
    "no shrimp in the rice, but add prawns on top",
    "without peeling the prawns, fry them whole",
    "shellfish-free sauce, then 1 tsp belacan",
    "add no more than 1 tsp shrimp paste",
])
def test_a_real_allergen_next_to_a_note_is_still_flagged(text):
    assert rules.unsafe(text, ["shellfish"]) == ["shellfish"]


def test_not_in_it_phrases_work_for_every_allergy():
    assert rules.unsafe("dairy-free, no butter, without cheese", ["dairy"]) == []
    assert rules.unsafe("egg-free batter", ["egg"]) == []
    assert rules.unsafe("peanut-free satay sauce", ["peanut"]) == []
