"""
Download real recipe photos from Wikimedia Commons (free licenses / public domain).

Run once from the recipe_finder folder (same folder as recipes.json):

    python download_recipe_images.py

Requires Pillow (same as the app). Sets each recipe's ``image`` in recipes.json
to ``<slug>.jpg`` and saves files under images/.
"""

from __future__ import annotations

import hashlib
import json
import ssl
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

# https://meta.wikimedia.org/wiki/User-Agent_policy
USER_AGENT = (
    "SmartRecipeFinder/1.0 (https://www.mediawiki.org/wiki/API:Etiquette; "
    "educational desktop app; Python urllib)"
)

# Recipe title -> exact Commons file name (title on https://commons.wikimedia.org/wiki/File:...)
COMMONS_FILES: dict[str, str] = {
    "Omelette": "FoodOmelete.jpg",
    "Cheese Omelette": "FoodOmelete.jpg",
    "Pancakes": "Blueberry pancakes (3).jpg",
    "Grilled Cheese Sandwich": "Grilled cheese sandwich.jpg",
    "Veggie Sandwich": "BLT sandwich (1).jpg",
    "Chicken Sandwich": "Chicken sandwich.jpg",
    "Beef Burger": "Cheeseburger.jpg",
    "Chicken Burger": "Chicken sandwich.jpg",
    "Garlic Bread": "Garlic bread.jpg",
    "Tomato Soup": "Tomato soup.jpg",
    "Vegetable Soup": "Vegetable soup.jpg",
    "Fruit Salad": "Fruit salad.jpg",
    "Mango Smoothie": "Strawberry smoothie.jpg",
    "Creamy Pasta": "Macaroni and cheese.jpg",
    "Spaghetti": "Spaghetti and meatballs.jpg",
    "Chicken Pasta": "Chicken curry.jpg",
    "Shrimp Pasta": "Shrimp scampi.jpg",
    "Fried Rice": "Chinese fried rice.jpg",
    "Shrimp Fried Rice": "Chinese fried rice.jpg",
    "Vegetable Stir Fry": "Ratatouille.jpg",
    "Chicken Stir Fry": "Chicken stir fry.jpg",
    "Chicken Curry": "Chicken curry.jpg",
    "Butter Chicken": "Butter chicken.jpg",
    "Beef Steak": "Rib-eye steak.jpg",
    "Beef Tacos": "Tacos (1).jpg",
    "Fish Tacos": "Fish tacos.jpg",
    "Fish Curry": "Malabar fish curry.jpg",
    "Chicken Wrap": "Chicken wrap.jpg",
    "Chicken Salad": "Chicken salad.jpg",
    "Tuna Sandwich": "Tuna sandwich.jpg",
    "Veggie Pizza Toast": "Bruschetta.jpg",
    "Spicy Chicken": "Buffalo wings.jpg",
    "Turkey Pasta": "Turkey sandwich.jpg",
}

FALLBACK_FILE = "FoodOmelete.jpg"


def _commons_canonical_filename(filename: str) -> str:
    """MediaWiki hashes and stores Commons files using underscores for spaces."""
    return filename.replace(" ", "_")


def upload_wikimedia_direct_url(filename: str) -> str:
    """
    Direct image URL on upload.wikimedia.org (avoids commons redirect; often works
    when Special:FilePath is reset by proxies/firewalls).
    """
    canon = _commons_canonical_filename(filename)
    digest = hashlib.md5(canon.encode("utf-8")).hexdigest()
    # Encode path segment; keep characters Commons allows in file names
    segment = quote(canon, safe="()'.,&+-_%!~*")
    return f"https://upload.wikimedia.org/wikipedia/commons/{digest[0]}/{digest[:2]}/{segment}"


def commons_special_filepath_url(filename: str) -> str:
    return "https://commons.wikimedia.org/wiki/Special:FilePath/" + quote(filename)


def recipe_slug(name: str) -> str:
    import re

    s = re.sub(r"[^a-z0-9]+", "_", name.lower().strip()).strip("_")
    return s or "recipe"


def download_bytes(url: str) -> bytes:
    last_err: Exception | None = None
    ctx = ssl.create_default_context()
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
        "Connection": "close",
    }
    for attempt in range(5):
        try:
            req = Request(url, headers=headers)
            with urlopen(req, timeout=90, context=ctx) as resp:
                return resp.read()
        except (HTTPError, URLError, TimeoutError, OSError) as e:
            last_err = e
            time.sleep(0.8 * (attempt + 1))
    assert last_err is not None
    raise last_err


def download_image_file(filename: str) -> bytes:
    """Try MD5 direct URL on upload.wikimedia.org, then Special:FilePath on commons."""
    errors: list[str] = []
    urls: list[str] = [
        upload_wikimedia_direct_url(filename),
        commons_special_filepath_url(filename),
        commons_special_filepath_url(_commons_canonical_filename(filename)),
    ]
    for url in urls:
        try:
            return download_bytes(url)
        except (HTTPError, URLError, TimeoutError, OSError) as e:
            short = url if len(url) <= 88 else url[:85] + "…"
            errors.append(f"{short} -> {e}")
            time.sleep(0.25)
    raise OSError("; ".join(errors))


def save_as_jpeg(data: bytes, dest: Path, max_side: int = 960) -> None:
    from io import BytesIO

    from PIL import Image

    im = Image.open(BytesIO(data))
    im = im.convert("RGB")
    w, h = im.size
    if max(w, h) > max_side:
        if w >= h:
            new_w, new_h = max_side, int(h * max_side / w)
        else:
            new_h, new_w = max_side, int(w * max_side / h)
        im = im.resize((new_w, new_h), Image.Resampling.LANCZOS)
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.save(dest, "JPEG", quality=88, optimize=True)


def main() -> int:
    try:
        import PIL  # noqa: F401
    except ImportError:
        print("Install Pillow first: python -m pip install Pillow", file=sys.stderr)
        return 1

    here = Path(__file__).resolve().parent
    recipes_path = here / "recipes.json"
    images_dir = here / "images"

    payload = json.loads(recipes_path.read_text(encoding="utf-8"))

    ok_count = 0
    fail_titles: list[str] = []

    for title, info in payload.items():
        if not isinstance(info, dict):
            continue
        fname = COMMONS_FILES.get(str(title), FALLBACK_FILE)
        slug = recipe_slug(str(title))
        out_path = images_dir / f"{slug}.jpg"
        try:
            raw = download_image_file(fname)
            save_as_jpeg(raw, out_path)
            info["image"] = f"{slug}.jpg"
            ok_count += 1
            print(f"OK  {title} -> {out_path.name} ({fname})")
        except (HTTPError, URLError, OSError, ValueError) as e:
            print(f"FAIL {title} ({fname}): {e}", file=sys.stderr)
            try:
                raw = download_image_file(FALLBACK_FILE)
                save_as_jpeg(raw, out_path)
                info["image"] = f"{slug}.jpg"
                ok_count += 1
                print(f"     (used fallback for {title})")
            except OSError as e2:
                print(f"     fallback failed: {e2}", file=sys.stderr)
                fail_titles.append(str(title))
        time.sleep(0.35)

    recipes_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    attr = images_dir / "ATTRIBUTION.txt"
    attr.write_text(
        "Recipe photos were downloaded from Wikimedia Commons for this educational project.\n"
        "Each image keeps its original license (CC BY-SA, CC BY, public domain, etc.).\n"
        "See https://commons.wikimedia.org/ for author and license per file name in download_recipe_images.py.\n",
        encoding="utf-8",
    )
    print(f"\nUpdated {recipes_path.name} and wrote {attr.name}")
    print(f"Downloaded images for {ok_count} recipe(s).")
    if fail_titles:
        print(f"Missing images for: {', '.join(fail_titles)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
