"""
recipe_logic.py
----------------

This module contains pure functions that implement the
"smart" part of the Smart Recipe Finder:

* Finding recipes that can be fully made
* Finding recipes that are almost possible

The functions use Python set operations to compare
available ingredients with required ingredients.
"""

from typing import Any, Dict, List, Set, Tuple

# Map alternate names to one canonical token so matching matches real kitchen usage
# (e.g. recipes may say "egg" while the UI offers "eggs").
_INGREDIENT_CANONICAL: Dict[str, str] = {
    "egg": "eggs",
}


def _canonical_ingredient(name: str) -> str:
    key = name.strip().lower()
    if not key:
        return key
    return _INGREDIENT_CANONICAL.get(key, key)


def find_recipes(
    available_ingredients: List[str],
    recipes: Dict[str, Dict[str, Any]],
) -> List[str]:
    """
    Return a list of recipe names that can be fully made.

    A recipe can be made if ALL required ingredients are contained
    in the list of available_ingredients.
    """
    available_set: Set[str] = _normalize_to_set(available_ingredients)
    can_make: List[str] = []

    for recipe_name, info in recipes.items():
        required_ingredients = info.get("ingredients", [])
        required_set = _normalize_to_set(required_ingredients)

        # Check if all required ingredients are included
        if required_set.issubset(available_set):
            can_make.append(recipe_name)

    # Sort alphabetically for nicer display
    can_make.sort()
    return can_make


def find_almost_recipes(
    available_ingredients: List[str],
    recipes: Dict[str, Dict[str, Any]],
    min_matched: int = 1,
) -> List[Tuple[str, List[str]]]:
    """
    Return (recipe_name, missing_ingredients) for recipes you cannot fully make yet,
    but that share at least ``min_matched`` required ingredients with your pantry.

    Results are sorted by fewest missing items first, then most ingredients already
    matched, then name — so dishes like Turkey Pasta appear when you have the core
    items even if several staples (spices, sauces) are still unchecked.
    """
    available_set: Set[str] = _normalize_to_set(available_ingredients)
    scored: List[Tuple[str, List[str], int, int]] = []
    # Tuple: name, missing_list, num_missing, num_matched (for sorting)

    for recipe_name, info in recipes.items():
        required_ingredients = info.get("ingredients", [])
        required_set = _normalize_to_set(required_ingredients)
        if not required_set:
            continue

        matched_set = required_set & available_set
        if len(matched_set) < min_matched:
            continue

        missing_set = required_set - available_set
        if not missing_set:
            continue

        missing_list = sorted(missing_set)
        scored.append(
            (recipe_name, missing_list, len(missing_set), len(matched_set)),
        )

    scored.sort(key=lambda row: (row[2], -row[3], row[0]))
    return [(name, missing) for name, missing, _, _ in scored]


def _normalize_to_set(items: List[str]) -> Set[str]:
    """
    Convert ingredient names to a set of canonical lowercase tokens.

    Comparison is case-insensitive; common aliases (e.g. egg / eggs) merge.
    """
    return {_canonical_ingredient(item) for item in items if item.strip()}

