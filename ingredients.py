"""
ingredients.py
---------------

This module stores all available ingredients grouped into categories.
The data is kept in simple Python data structures so it is easy
for beginners to read and modify.
"""

from typing import Dict, List


# Dictionary where:
#   - key   = category name
#   - value = list of ingredient names belonging to that category
#
# The categories and items below have been expanded so that the
# Smart Recipe Finder can suggest a wider range of dishes.
INGREDIENT_CATEGORIES: Dict[str, List[str]] = {
    "Vegetables": [
        "onion",
        "tomato",
        "potato",
        "carrot",
        "spinach",
        "cabbage",
        "zucchini",
        "cucumber",
        "lettuce",
        "broccoli",
        "capsicum",
        "peas",
    ],
    "Fruits": [
        "apple",
        "banana",
        "orange",
        "mango",
        "strawberry",
        "pineapple",
    ],
    "Dairy": [
        "milk",
        "butter",
        "cheese",
        "yogurt",
        "cream",
        "eggs",
    ],
    "Meat": [
        "chicken",
        "beef",
        "mutton",
        "turkey",
    ],
    "Sea Food": [
        "fish",
        "shrimp",
        "crab",
        "tuna",
    ],
    "Sauces": [
        "tomato sauce",
        "soy sauce",
        "chili sauce",
        "mayonnaise",
        "mustard",
    ],
    "Breads": [
        "bread",
        "burger bun",
        "tortilla",
        "pita bread",
    ],
    "Pantry": [
        "flour",
        "pasta",
        "rice",
        "oil",
    ],
    "Spices": [
        "salt",
        "sugar",
        "pepper",
        "garlic powder",
        "chili powder",
        "turmeric",
        "cumin",
    ],
}


def get_all_ingredients() -> List[str]:
    """
    Return a flat list of all ingredients across all categories.

    This is useful when we want to validate recipe ingredients or
    show them in a list without categories.
    """
    all_items: List[str] = []
    for items in INGREDIENT_CATEGORIES.values():
        all_items.extend(items)
    return all_items

