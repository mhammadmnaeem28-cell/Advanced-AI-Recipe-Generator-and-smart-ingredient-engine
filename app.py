import streamlit as st
import json
from recipe_logic import find_recipes, find_almost_recipes

st.title("🍳 Advanced AI Recipe Generator")

# 1. Pehle database se recipes load karein
try:
    with open("recipes.json", "r") as f:
        recipes_data = json.load(f)
except FileNotFoundError:
    recipes_data = []

# 2. User se input lein
user_input_text = st.text_input("Apne kitchen ke ingredients likhein (comma laga kar, e.g., chicken, tomato):")

if st.button("Search Recipes"):
    if user_input_text.strip() == "":
        st.warning("Pehle kuch ingredients ke naam toh likhein!")
    else:
        # User ke text ko list mein badlein (jaise aapke backend ko chahiye)
        user_ingredients = [ing.strip().lower() for ing in user_input_text.split(",") if ing.strip()]
        
        st.subheader("🔥 Aapke liye Recipes:")
        
        # Exact matching recipes dhoondein
        exact_matches = find_recipes(user_ingredients, recipes_data)
        
        if exact_matches:
            for recipe in exact_matches:
                st.success(f"✔️ **{recipe.get('name', 'Recipe')}**")
                st.write(f"**Ingredients:** {', '.join(recipe.get('ingredients', []))}")
                st.write(f"**Instructions:** {recipe.get('instructions', 'No instructions provided.')}")
                st.write("---")
        else:
            st.info("Koi exact recipe nahi mili, chaliye milti-julti recipes dekhte hain...")
            
            # Milti-julti recipes dhoondein (Almost match)
            almost_matches = find_almost_recipes(user_ingredients, recipes_data)
            
            if almost_matches:
                for match in almost_matches:
                    recipe = match.get('recipe', {})
                    missing = match.get('missing', [])
                    st.warning(f"💡 **{recipe.get('name', 'Recipe')}** (Aapko **{len(missing)}** mazeed cheezein chahiye)")
                    st.write(f"❌ **Missing Ingredients:** {', '.join(missing)}")
                    st.write(f"**Instructions:** {recipe.get('instructions', 'No instructions provided.')}")
                    st.write("---")
            else:
                st.error("Afsos! Diye gaye ingredients se koi bhi recipe match nahi hui.")