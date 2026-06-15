"""
gui.py
-------

This module contains the Tkinter-based graphical user interface
for the Smart Recipe Finder application.

The GUI communicates with:
    * RecipeManager  (for loading/saving recipes)
    * recipe_logic   (for calculating suggestions)
    * ingredients    (for ingredient categories and labels)
"""

from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import Dict, Optional

from ingredients import INGREDIENT_CATEGORIES
from recipe_logic import find_almost_recipes, find_recipes
from recipe_manager import RecipeManager
from recipe_images import load_thumbnail_photo


class RecipeFinderApp(tk.Tk):
    """
    Main application window class.

    This class sets up all widgets (checkboxes, buttons, text areas)
    and connects user actions to the recipe logic.
    """

    def __init__(self) -> None:
        super().__init__()
        self.title("Smart Recipe Finder")
        self.geometry("1000x650")
        self.configure(bg="#F5F5F5")

        # Create some basic styles so the UI looks more like
        # a modern recipe website.
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            # If the theme is not available, we simply keep the default.
            pass

        style.configure("Header.TFrame", background="#8BC34A")
        style.configure(
            "Header.TLabel",
            background="#8BC34A",
            foreground="white",
            font=("Segoe UI", 22, "bold"),
        )
        style.configure("Section.TLabelframe", background="#F5F5F5", padding=10)
        style.configure("Section.TLabelframe.Label", font=("Segoe UI", 11, "bold"))
        style.configure("Primary.TButton", padding=6)
        style.configure("ResultsHeader.TLabel", font=("Segoe UI", 14, "bold"))

        # The RecipeManager handles JSON file operations
        self.recipe_manager = RecipeManager("recipes.json")

        # Dictionary to store Tkinter BooleanVars for each ingredient
        # Example: {"milk": BooleanVar(), "cheese": BooleanVar(), ...}
        self.ingredient_vars: Dict[str, tk.BooleanVar] = {}

        self._create_widgets()

    def _ingredient_selection_changed(self) -> None:
        """Refresh the selected-ingredients line whenever a checkbox toggles."""
        self._update_selected_ingredients_label()

    # -------- GUI creation methods --------

    def _create_widgets(self) -> None:
        """Create and arrange all GUI widgets."""
        # Overall layout:
        #   [ Header ]
        #   [ Content (ingredients on the left, buttons + results on the right) ]
        self.rowconfigure(1, weight=1)
        self.columnconfigure(0, weight=1)

        header_frame = ttk.Frame(self, style="Header.TFrame")
        header_frame.grid(row=0, column=0, sticky="ew")
        header_label = ttk.Label(
            header_frame,
            text="Smart Recipe Finder",
            style="Header.TLabel",
            anchor="center",
        )
        header_label.pack(fill="x", padx=20, pady=15)

        content_frame = ttk.Frame(self)
        content_frame.grid(row=1, column=0, sticky="nsew", padx=15, pady=15)
        content_frame.columnconfigure(0, weight=1)
        content_frame.columnconfigure(1, weight=2)
        content_frame.rowconfigure(0, weight=1)

        # Left frame: ingredient selection
        left_frame = ttk.LabelFrame(
            content_frame,
            text="Select Ingredients You Have",
            style="Section.TLabelframe",
        )
        left_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        # Right frame: results + buttons
        right_frame = ttk.Frame(content_frame)
        right_frame.grid(row=0, column=1, sticky="nsew")

        right_frame.rowconfigure(1, weight=1)
        right_frame.columnconfigure(0, weight=1)

        self._create_ingredient_checkboxes(left_frame)
        self._create_buttons(right_frame)
        self._create_results_area(right_frame)

    def _create_ingredient_checkboxes(self, parent: tk.Widget) -> None:
        """
        Create grouped checkboxes for each ingredient category.

        Example:
            Dairy Products
              [ ] milk
              [ ] cheese
        """
        # Use a vertical scrollable canvas in case the window is small
        canvas = tk.Canvas(parent, borderwidth=0)
        scrollbar = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
        scroll_frame = ttk.Frame(canvas)

        scroll_frame.bind(
            "<Configure>",
            lambda event: canvas.configure(scrollregion=canvas.bbox("all")),
        )

        canvas.create_window((0, 0), window=scroll_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Create one label frame per category
        for category, ingredients in INGREDIENT_CATEGORIES.items():
            category_frame = ttk.LabelFrame(scroll_frame, text=category)
            category_frame.pack(fill="x", padx=5, pady=5, anchor="n")

            for ingredient in ingredients:
                var = tk.BooleanVar(value=False)
                self.ingredient_vars[ingredient] = var
                chk = ttk.Checkbutton(
                    category_frame,
                    text=ingredient.title(),
                    variable=var,
                    command=self._ingredient_selection_changed,
                )
                chk.pack(anchor="w", padx=10, pady=2)

    def _create_buttons(self, parent: tk.Widget) -> None:
        """Create action buttons for working with recipes."""
        button_frame = ttk.Frame(parent)
        button_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        button_frame.columnconfigure(0, weight=1)
        button_frame.columnconfigure(1, weight=1)
        button_frame.columnconfigure(2, weight=1)
        button_frame.columnconfigure(3, weight=1)

        find_button = ttk.Button(
            button_frame,
            text="Find Recipes",
            style="Primary.TButton",
            command=self.on_find_recipes_clicked,
        )
        find_button.grid(row=0, column=0, padx=5, sticky="ew")

        clear_button = ttk.Button(
            button_frame,
            text="Clear Selection",
            command=self.on_clear_selection_clicked,
        )
        clear_button.grid(row=0, column=1, padx=5, sticky="ew")

        add_button = ttk.Button(
            button_frame,
            text="Add Recipe",
            command=self.on_add_recipe_clicked,
        )
        add_button.grid(row=0, column=2, padx=5, sticky="ew")

        view_button = ttk.Button(
            button_frame,
            text="View Recipes",
            command=self.on_view_recipes_clicked,
        )
        view_button.grid(row=0, column=3, padx=5, sticky="ew")

    def _create_results_area(self, parent: tk.Widget) -> None:
        """Create a scrollable area where recipe cards will be displayed."""
        results_label = ttk.Label(parent, text="Recipe Results", style="ResultsHeader.TLabel")
        results_label.grid(row=1, column=0, sticky="w")

        # Label that shows which ingredients the user has selected.
        self.selected_ingredients_label = ttk.Label(
            parent,
            text="Selected ingredients: (none)",
        )
        self.selected_ingredients_label.grid(row=2, column=0, sticky="w", pady=(2, 5))

        container = ttk.Frame(parent)
        container.grid(row=3, column=0, sticky="nsew", pady=(5, 0))

        parent.rowconfigure(3, weight=1)
        container.rowconfigure(0, weight=1)
        container.columnconfigure(0, weight=1)

        canvas = tk.Canvas(container, background="#F5F5F5", highlightthickness=0)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        inner = ttk.Frame(canvas)

        inner.bind(
            "<Configure>",
            lambda event: canvas.configure(scrollregion=canvas.bbox("all")),
        )

        window_id = canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        def _resize_inner(event: tk.Event) -> None:
            # Make the inner frame follow the width of the canvas
            canvas.itemconfigure(window_id, width=event.width)

        canvas.bind("<Configure>", _resize_inner)

        canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")

        self.results_canvas = canvas
        self.results_inner = inner

    # -------- Helper methods --------

    def _get_selected_ingredients(self) -> list[str]:
        """Return a list of ingredient names that are currently checked."""
        selected: list[str] = []
        for ingredient, var in self.ingredient_vars.items():
            if var.get():
                selected.append(ingredient.lower())
        return selected

    def _clear_results(self) -> None:
        """Remove all recipe cards from the results area."""
        for child in self.results_inner.winfo_children():
            child.destroy()

    def _update_selected_ingredients_label(self) -> None:
        """Update the label that shows which ingredients are selected."""
        selected = self._get_selected_ingredients()
        if selected:
            text = "Selected ingredients: " + ", ".join(sorted(selected))
        else:
            text = "Selected ingredients: (none)"
        self.selected_ingredients_label.configure(text=text)

    def _create_section_header(self, parent: tk.Widget, text: str) -> None:
        """Create a bold label used as a section header in the results."""
        label = ttk.Label(parent, text=text, style="ResultsHeader.TLabel")
        label.pack(anchor="w", pady=(10, 5))

    def _create_recipe_card(
        self,
        parent: tk.Widget,
        name: str,
        time: str,
        ingredients: list[str] | None = None,
        missing_ingredients: list[str] | None = None,
        show_actions: bool = True,
        image_key: Optional[str] = None,
    ) -> None:
        """
        Create a single recipe card – thumbnail, name, time, and details.
        """
        card = ttk.Frame(parent, padding=10, relief="raised", borderwidth=1)
        card.pack(fill="x", padx=5, pady=5)

        body = ttk.Frame(card)
        body.pack(fill="x", anchor="nw")

        photo = load_thumbnail_photo(
            self.recipe_manager.file_path,
            name,
            image_key,
            self,
        )
        if photo is not None:
            img_lbl = tk.Label(body, image=photo, bg="#F5F5F5")
            img_lbl.image = photo
            img_lbl.pack(side="left", padx=(0, 12), anchor="n")

        text_col = ttk.Frame(body)
        text_col.pack(side="left", fill="both", expand=True)

        title_label = ttk.Label(text_col, text=name, font=("Segoe UI", 12, "bold"))
        title_label.pack(anchor="w")

        time_label = ttk.Label(text_col, text=f"Cooking Time: {time}")
        time_label.pack(anchor="w", pady=(2, 6))

        if ingredients:
            ingredients_title = ttk.Label(text_col, text="Ingredients:", font=("Segoe UI", 10, "bold"))
            ingredients_title.pack(anchor="w")
            for ingredient in sorted(ingredients):
                bullet = ttk.Label(text_col, text=f"• {ingredient}")
                bullet.pack(anchor="w")
            ttk.Separator(text_col, orient="horizontal").pack(fill="x", pady=(6, 4))

        if missing_ingredients:
            missing_title = ttk.Label(text_col, text="Missing Ingredients:", font=("Segoe UI", 10, "bold"))
            missing_title.pack(anchor="w")

            for ingredient in missing_ingredients:
                bullet = ttk.Label(text_col, text=f"• {ingredient}")
                bullet.pack(anchor="w")

        if show_actions:
            buttons_frame = ttk.Frame(text_col)
            buttons_frame.pack(anchor="w", pady=(8, 0))

            add_button = ttk.Button(buttons_frame, text="Add Missing Ingredient")
            add_button.pack(side="left", padx=(0, 5))

            save_button = ttk.Button(buttons_frame, text="Save Recipe")
            save_button.pack(side="left")

    # -------- Button callbacks --------

    def on_find_recipes_clicked(self) -> None:
        """Handle the Find Recipes button click."""
        selected_ingredients = self._get_selected_ingredients()
        all_recipes = self.recipe_manager.get_all_recipes()

        can_make = find_recipes(selected_ingredients, all_recipes)
        almost = find_almost_recipes(selected_ingredients, all_recipes)

        self._update_selected_ingredients_label()
        self._clear_results()

        # Recipes that can be fully made
        self._create_section_header(self.results_inner, "Recipes You Can Make")
        if can_make:
            for name in can_make:
                info = all_recipes.get(name, {})
                time = str(info.get("time", "Unknown"))
                ingredients = list(info.get("ingredients", []))
                img = info.get("image")
                self._create_recipe_card(
                    self.results_inner,
                    name=name,
                    time=time,
                    ingredients=ingredients,
                    missing_ingredients=None,
                    show_actions=True,
                    image_key=str(img) if img else None,
                )
        else:
            empty_label = ttk.Label(self.results_inner, text="(No recipes can be fully made.)")
            empty_label.pack(anchor="w", padx=5)

        # Partial matches: shares at least one required ingredient; closest first
        self._create_section_header(
            self.results_inner,
            "Partial matches (sorted by fewest missing ingredients)",
        )
        if almost:
            for name, missing in almost:
                info = all_recipes.get(name, {})
                time = str(info.get("time", "Unknown"))
                ingredients = list(info.get("ingredients", []))
                img = info.get("image")
                self._create_recipe_card(
                    self.results_inner,
                    name=name,
                    time=time,
                    ingredients=ingredients,
                    missing_ingredients=missing,
                    show_actions=True,
                    image_key=str(img) if img else None,
                )
        else:
            empty_label = ttk.Label(
                self.results_inner,
                text="(No partial matches — tick ingredients that appear in your recipes.)",
            )
            empty_label.pack(anchor="w", padx=5)

    def on_clear_selection_clicked(self) -> None:
        """Clear all ingredient checkboxes and remove results."""
        for var in self.ingredient_vars.values():
            var.set(False)
        self._update_selected_ingredients_label()
        self._clear_results()

    def on_add_recipe_clicked(self) -> None:
        """Open a new window that allows the user to create a recipe."""
        AddRecipeWindow(self, self.recipe_manager)

    def on_view_recipes_clicked(self) -> None:
        """Display all recipes and their ingredients in the results area."""
        all_recipes = self.recipe_manager.get_all_recipes()

        # In this mode we simply show all recipes; the selected
        # ingredients list is still displayed so the user can
        # see what they currently have.
        self._update_selected_ingredients_label()
        self._clear_results()
        self._create_section_header(self.results_inner, "All Recipes")
        if not all_recipes:
            empty_label = ttk.Label(self.results_inner, text="(No recipes found.)")
            empty_label.pack(anchor="w", padx=5)
            return

        for name in sorted(all_recipes.keys()):
            info = all_recipes[name]
            time = str(info.get("time", "Unknown"))
            ingredients = list(info.get("ingredients", []))
            img = info.get("image")
            self._create_recipe_card(
                self.results_inner,
                name=name,
                time=time,
                ingredients=ingredients,
                missing_ingredients=None,
                show_actions=False,
                image_key=str(img) if img else None,
            )


class AddRecipeWindow(tk.Toplevel):
    """
    A separate window used to add a new recipe.

    The user types a recipe name and selects the required
    ingredients using the same category structure.
    """

    def __init__(self, master: RecipeFinderApp, recipe_manager: RecipeManager) -> None:
        super().__init__(master)
        self.title("Add New Recipe")
        self.geometry("600x600")
        self.resizable(False, False)

        self.recipe_manager = recipe_manager
        self._image_path: Optional[str] = None

        # Store BooleanVars for each ingredient used in this window
        self.ingredient_vars: Dict[str, tk.BooleanVar] = {}

        self._create_widgets()

    def _create_widgets(self) -> None:
        """Create widgets inside the Add Recipe window."""
        # Recipe name entry
        name_frame = ttk.Frame(self)
        name_frame.pack(fill="x", padx=10, pady=10)

        name_label = ttk.Label(name_frame, text="Recipe Name:")
        name_label.pack(side="left")

        self.name_entry = ttk.Entry(name_frame)
        self.name_entry.pack(side="left", fill="x", expand=True, padx=(5, 0))

        time_frame = ttk.Frame(self)
        time_frame.pack(fill="x", padx=10, pady=(0, 6))
        ttk.Label(time_frame, text="Cooking time:").pack(side="left")
        self.time_combo = ttk.Combobox(
            time_frame,
            width=26,
            values=(
                "5 minutes",
                "10 minutes",
                "12 minutes",
                "15 minutes",
                "18 minutes",
                "20 minutes",
                "25 minutes",
                "30 minutes",
                "35 minutes",
                "40 minutes",
                "45 minutes",
                "50 minutes",
                "60 minutes",
                "90 minutes",
                "Unknown",
            ),
        )
        self.time_combo.pack(side="left", padx=(8, 0))
        self.time_combo.set("Unknown")

        image_row = ttk.Frame(self)
        image_row.pack(fill="x", padx=10, pady=(0, 6))
        ttk.Label(image_row, text="Recipe photo:").pack(side="left")
        self.image_path_label = ttk.Label(image_row, text="(optional — auto placeholder if skipped)")
        self.image_path_label.pack(side="left", padx=(8, 8))
        ttk.Button(image_row, text="Browse…", command=self._browse_image).pack(side="left")
        ttk.Button(image_row, text="Clear", command=self._clear_image).pack(side="left", padx=(4, 0))

        # Ingredients (checkboxes with scroll)
        ingredients_label = ttk.Label(self, text="Select Required Ingredients:")
        ingredients_label.pack(anchor="w", padx=10)

        canvas = tk.Canvas(self, borderwidth=0, height=280)
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)
        scroll_frame = ttk.Frame(canvas)

        scroll_frame.bind(
            "<Configure>",
            lambda event: canvas.configure(scrollregion=canvas.bbox("all")),
        )

        canvas.create_window((0, 0), window=scroll_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True, padx=(10, 0), pady=5)
        scrollbar.pack(side="right", fill="y", padx=(0, 10), pady=5)

        for category, ingredients in INGREDIENT_CATEGORIES.items():
            category_frame = ttk.LabelFrame(scroll_frame, text=category)
            category_frame.pack(fill="x", padx=5, pady=5, anchor="n")

            for ingredient in ingredients:
                var = tk.BooleanVar(value=False)
                self.ingredient_vars[ingredient] = var
                chk = ttk.Checkbutton(category_frame, text=ingredient.title(), variable=var)
                chk.pack(anchor="w", padx=10, pady=2)

        # Save button
        button_frame = ttk.Frame(self)
        button_frame.pack(fill="x", padx=10, pady=(10, 10))

        save_button = ttk.Button(button_frame, text="Save Recipe", command=self.on_save_clicked)
        save_button.pack(side="right")

    def _browse_image(self) -> None:
        path = filedialog.askopenfilename(
            title="Select recipe image",
            filetypes=[
                ("Images", "*.png *.jpg *.jpeg *.gif *.webp *.bmp"),
                ("All files", "*.*"),
            ],
        )
        if path:
            self._image_path = path
            short = path if len(path) < 48 else "…" + path[-44:]
            self.image_path_label.configure(text=short)

    def _clear_image(self) -> None:
        self._image_path = None
        self.image_path_label.configure(text="(optional — auto placeholder if skipped)")

    def _get_selected_ingredients(self) -> list[str]:
        """Return a list of ingredient names that are checked in this window."""
        selected: list[str] = []
        for ingredient, var in self.ingredient_vars.items():
            if var.get():
                selected.append(ingredient.lower())
        return selected

    def on_save_clicked(self) -> None:
        """Validate input and ask RecipeManager to save the new recipe."""
        name = self.name_entry.get().strip()
        ingredients = self._get_selected_ingredients()

        if not name:
            messagebox.showwarning("Missing Name", "Please enter a recipe name.")
            return

        if not ingredients:
            messagebox.showwarning(
                "No Ingredients Selected",
                "Please select at least one ingredient for the recipe.",
            )
            return

        cook_time = self.time_combo.get().strip() or "Unknown"

        success = self.recipe_manager.add_recipe(
            name,
            ingredients,
            time=cook_time,
            image_source=self._image_path,
        )
        if not success:
            messagebox.showerror(
                "Duplicate Recipe",
                "A recipe with this name already exists. Please choose another name.",
            )
            return

        messagebox.showinfo("Recipe Saved", "The recipe has been saved successfully.")
        self.destroy()


def run_app() -> None:
    """Convenience function to run the GUI application."""
    app = RecipeFinderApp()
    app.mainloop()


if __name__ == "__main__":
    run_app()

