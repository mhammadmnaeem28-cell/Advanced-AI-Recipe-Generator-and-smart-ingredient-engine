"""
recipe_manager.py
-----------------

This module is responsible for loading and saving recipes
from a JSON file on disk.

It does NOT know anything about the graphical interface.
It only deals with data (recipe names and ingredients).
"""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from recipe_images import images_directory, recipe_slug


@dataclass
class Recipe:
    """A simple data class that represents one recipe."""

    name: str
    ingredients: List[str] = field(default_factory=list)
    time: str = ""


class RecipeManager:
    """
    Handles reading and writing recipes to a JSON file.

    Internally, recipes are stored in a dictionary:
        { recipe_name: [ingredient1, ingredient2, ...] }
    """

    def __init__(self, file_path: str | Path = "recipes.json") -> None:
        self.file_path = Path(file_path)
        # Each recipe is stored as:
        #   {
        #       "ingredients": [...],
        #       "time": "20 minutes"
        #   }
        self.recipes: Dict[str, Dict[str, Any]] = {}
        self.load_recipes()

    # -------- File handling methods --------

    def load_recipes(self) -> None:
        """
        Load recipes from the JSON file.

        If the file does not exist yet, create it with some
        default example recipes so the application is useful
        on the first run.
        """
        if not self.file_path.exists():
            self._create_default_recipes_file()

        try:
            with self.file_path.open("r", encoding="utf-8") as f:
                data = json.load(f)

                # Support two formats:
                # 1) Old format: {name: [ingredients]}
                # 2) New format: {name: {"ingredients": [...], "time": "10 minutes"}}
                loaded: Dict[str, Dict[str, Any]] = {}
                for name, value in data.items():
                    recipe_name = str(name)
                    if isinstance(value, list):
                        ingredients = [str(ing).lower() for ing in value]
                        loaded[recipe_name] = {"ingredients": ingredients, "time": "Unknown"}
                    elif isinstance(value, dict):
                        ingredients_raw = value.get("ingredients", [])
                        time_raw = value.get("time", "Unknown")
                        ingredients = [str(ing).lower() for ing in ingredients_raw]
                        entry: Dict[str, Any] = {
                            "ingredients": ingredients,
                            "time": str(time_raw),
                        }
                        img = value.get("image")
                        if img is not None and str(img).strip():
                            entry["image"] = Path(str(img).strip()).name
                        loaded[recipe_name] = entry
                self.recipes = loaded
        except (json.JSONDecodeError, OSError):
            # If there is any problem reading the file, fall back
            # to an empty dictionary so the program can still run.
            self.recipes = {}

    def save_recipes(self) -> None:
        """Save the current recipes dictionary back to the JSON file."""
        try:
            with self.file_path.open("w", encoding="utf-8") as f:
                json.dump(self.recipes, f, indent=2)
        except OSError:
            # In a real application we might show a message to the user.
            # Here we simply ignore the error to keep the logic simple.
            pass

    # -------- Recipe operations --------

    def add_recipe(
        self,
        name: str,
        ingredients: List[str],
        time: str = "Unknown",
        image_source: Optional[str | Path] = None,
    ) -> bool:
        """
        Add a new recipe.

        If ``image_source`` is a path to an image file, it is copied into
        ``images/`` next to ``recipes.json`` and referenced in the recipe.

        Returns True if the recipe was added,
        or False if a recipe with the same name already exists.
        """
        cleaned_name = name.strip()
        if not cleaned_name:
            return False

        if cleaned_name in self.recipes:
            return False

        cleaned_ingredients = [ing.strip().lower() for ing in ingredients if ing.strip()]
        entry: Dict[str, Any] = {
            "ingredients": cleaned_ingredients,
            "time": str(time).strip() or "Unknown",
        }

        if image_source:
            src = Path(image_source)
            if src.is_file():
                ext = src.suffix.lower() or ".png"
                if ext not in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"}:
                    ext = ".png"
                dest_name = f"{recipe_slug(cleaned_name)}{ext}"
                dest = images_directory(self.file_path) / dest_name
                shutil.copy2(src, dest)
                entry["image"] = dest_name

        self.recipes[cleaned_name] = entry
        self.save_recipes()
        return True

    def get_all_recipes(self) -> Dict[str, Dict[str, Any]]:
        """Return a copy of all recipes including ingredients and time."""
        return dict(self.recipes)

    def get_recipe_objects(self) -> List[Recipe]:
        """
        Return all recipes as a list of Recipe objects.

        Some students prefer working with objects instead of
        raw dictionaries, so this method demonstrates that style.
        """
        objects: List[Recipe] = []
        for name, info in self.recipes.items():
            ingredients = list(info.get("ingredients", []))
            time = str(info.get("time", "Unknown"))
            objects.append(Recipe(name=name, ingredients=ingredients, time=time))
        return objects

    # -------- Internal helper methods --------

    def _create_default_recipes_file(self) -> None:
        """
        Create a JSON file with some default recipes.

        This method is called only when the file does not
        already exist, so it will not overwrite user data.
        """
        default_data: Dict[str, Dict[str, Any]] = {
            "Pancakes": {
                "ingredients": ["flour", "milk", "eggs", "sugar"],
                "time": "20 minutes",
            },
            "Omelette": {
                "ingredients": ["eggs", "butter", "salt"],
                "time": "10 minutes",
            },
            "Grilled Cheese Sandwich": {
                "ingredients": ["bread", "cheese", "butter"],
                "time": "10 minutes",
            },
        }

        try:
            with self.file_path.open("w", encoding="utf-8") as f:
                json.dump(default_data, f, indent=2)
        except OSError:
            # If we cannot create the file, we simply ignore the error.
            # The application can still run with an empty recipes dictionary.
            pass

