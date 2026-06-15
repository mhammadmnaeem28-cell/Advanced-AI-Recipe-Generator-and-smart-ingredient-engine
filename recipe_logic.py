import streamlit as st
import json
from recipe_logic import find_recipes, find_almost_recipes

st.title("🍳 Advanced AI Recipe Generator")

# 1. Database se recipes load karein
try:
    with open("recipes.json", "r") as f:
        recipes_data = json.load(f)
except FileNotFoundError:
    recipes_data = {}

# User se input lein
user_input_text = st.text_input("Apne kitchen ke ingredients likhein (comma laga kar, e.g., chicken, tomato):")

if st.button("Search Recipes"):
    if user_input_text.strip() == "":
        st.warning("Pehle kuch ingredients ke naam toh likhein!")
    else:
        # User ke text ko list mein badlein
        user_ingredients = [ing.strip().lower() for ing in user_input_text.split(",") if ing.strip()]
        
        # 1. Exact Matches dhoondein (Yeh sirf recipe ke naam return karta hai)
        exact_match_names = find_recipes(user_ingredients, recipes_data)
        
        st.subheader("🔥 Aapke liye Recipes:")
        
        if exact_match_names:
            for name in exact_match_names:
                recipe_info = recipes_data.get(name, {})
                st.success(f"✔️ **{name}**")
                st.write(f"**Required Ingredients:** {', '.join(recipe_info.get('ingredients', []))}")
                st.write(f"**Instructions:** {recipe_info.get('instructions', 'No instructions provided.')}")
                st.write("---")
        else:
            st.info("Koi exact recipe nahi mili, chaliye milti-julti recipes dekhte hain...")
            
            # 2. Milti-julti recipes dhoondein (Yeh recipe_name aur missing_ingredients ka tuple deta hai)
            almost_matches = find_almost_recipes(user_ingredients, recipes_data)
            
            if almost_matches:
                for name, missing in almost_matches:
                    recipe_info = recipes_data.get(name, {})
                    st.warning(f"💡 **{name}** (Aapko **{len(missing)}** mazeed cheezein chahiye)")
                    st.write(f"❌ **Missing Ingredients:** {', '.join(missing)}")
                    st.write(f"**Instructions:** {recipe_info.get('instructions', 'No instructions provided.')}")
                    st.write("---")
            else:
                st.error("Afsos! Diye gaye ingredients se koi bhi recipe match nahi hui.")