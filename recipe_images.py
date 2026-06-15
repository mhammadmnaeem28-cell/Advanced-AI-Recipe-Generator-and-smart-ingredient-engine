"""
recipe_images.py
----------------

Recipe image files live under ``images/`` next to ``recipes.json``.
The app only **displays** existing files (no generated placeholders).
To fetch photos for all recipes, run: ``python download_recipe_images.py``
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING, Optional, Tuple

if TYPE_CHECKING:
    import tkinter as tk


def recipe_slug(recipe_name: str) -> str:
    s = recipe_name.lower().strip()
    s = re.sub(r"[^a-z0-9]+", "_", s)
    s = s.strip("_")
    return s or "recipe"


def resolve_image_basename(recipe_name: str, image_key: Optional[str]) -> str:
    if image_key and str(image_key).strip():
        return Path(str(image_key).strip()).name
    return f"{recipe_slug(recipe_name)}.jpg"


def images_directory(recipes_json_path: Path) -> Path:
    d = recipes_json_path.resolve().parent / "images"
    d.mkdir(parents=True, exist_ok=True)
    return d


def image_file_path(recipes_json_path: Path, recipe_name: str, image_key: Optional[str]) -> Path:
    return images_directory(recipes_json_path) / resolve_image_basename(recipe_name, image_key)


def load_thumbnail_photo(
    recipes_json_path: Path,
    recipe_name: str,
    image_key: Optional[str],
    master: "tk.Misc",
    max_size: Tuple[int, int] = (200, 135),
):
    """Return a Tk PhotoImage if the file exists and Pillow can load it; else None."""
    try:
        from PIL import Image, ImageTk
    except ImportError:
        return None

    path = image_file_path(Path(recipes_json_path), recipe_name, image_key)
    if not path.is_file():
        return None

    try:
        im = Image.open(path)
        im = im.convert("RGB")
        try:
            resample = Image.Resampling.LANCZOS
        except AttributeError:
            resample = Image.LANCZOS  # type: ignore[attr-defined]
        im.thumbnail(max_size, resample)
        return ImageTk.PhotoImage(im, master=master)
    except OSError:
        return None
