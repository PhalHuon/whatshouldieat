"""
Loads the cleaned recipe data into the database. 
Creates Recipe rows first, then Ingredient rows, then RecipeIngredient rows.
Called by the load_recipes command
"""

import pandas as pd
from ingredient_parser import parse_ingredient
from django.db import transaction
from recipe.models import Ingredient, Recipe, RecipeIngredient

BATCH_SIZE = 1000

def load_Recipe(df):
    df = df.rename(columns={'id': 'recipe_id'})
    keep_df = df[['recipe_id', 'title', 'instructions']]

    # build a list of Recipe objects
    recipe = [
        Recipe(
            recipe_id = row['recipe_id'],
            title = row['title'],
            instructions = row['instructions'],
        )
        for row in keep_df.to_dict("records")
    ]
    Recipe.objects.bulk_create(recipe, ignore_conflicts=True, batch_size=BATCH_SIZE)
    return len(recipe)


def clean_Ingredients(df):
    df = df.rename(columns={'id': 'recipe_id'})
    exploded_ingre = df.explode('ingredients').dropna(subset=['ingredients'])
    exploded_ingre['ingredients'] = exploded_ingre['ingredients'].str.replace("ADVERTISEMENT", "").str.strip()
    exploded_ingre = exploded_ingre[exploded_ingre['ingredients'] != '']
    exploded_ingre = exploded_ingre.reset_index(drop = True).copy()

    def get_ingredient(text):
        if text is None:
            return "", None, ""
        
        parsed = parse_ingredient(text)     # built-in function
        if parsed.name:
            name = parsed.name[0].text
        else:
            name = ""

        if parsed.amount:
            amount = parsed.amount[0]
            if hasattr(amount, "amounts"):
                amount = amount.amounts[0]
            try:
                quantity = float(amount.quantity)
            except (ValueError, TypeError):
                quantity = None
            unit = str(amount.unit)
        else:
            quantity = None
            unit = ""

        return name, quantity, unit

    exploded_ingre = exploded_ingre.rename(columns={'ingredients': 'original_text'})
    exploded_ingre[['name', 'quantity', 'unit']] = exploded_ingre['original_text'].apply(get_ingredient).tolist()

    UNITS = {
        'tbsp': 'tablespoon', 'tbsp.': 'tablespoon', 'tablespoons': 'tablespoon',
        'teaspoons': 'teaspoon', 'cups': 'cup', 'ounces': 'ounce', 'pounds': 'pound',
        'pints': 'pint', 'quarts': 'quart', 'cloves': 'clove', 'cans': 'can',
        'packages': 'package', 'slices': 'slice', 'bottles': 'bottle',
        'containers': 'container', 'stalks': 'stalk', 'ears': 'ear', 'jars': 'jar',
        'bunches': 'bunch', 'heads': 'head', 'pinches': 'pinch', 'dashes': 'dash',
        'unknown': '',
    }
    # shortcut: keep-list built from the most common units, extend it after checking value_counts()
    KEEP = {
        '', 'cup', 'teaspoon', 'tablespoon', 'pound', 'ounce', 'fluid ounce', 'pint', 'quart',
        'can', 'package', 'clove', 'slice', 'pinch', 'dash', 'jar', 'container', 'bunch',
        'stalk', 'head', 'bottle', 'ear',
    }

    def tidy_unit(unit):
        unit = UNITS.get(unit, unit)
        if unit in KEEP:
            return unit
        last = unit.split()[-1]  # "large cloves" -> "cloves"
        last = UNITS.get(last, last)
        return last if last in KEEP else ''  # quantity is kept either way

    exploded_ingre['unit'] = exploded_ingre['unit'].str.lower().str.strip().str.replace("_", " ")
    exploded_ingre['unit'] = exploded_ingre['unit'].map(tidy_unit)

    exploded_ingre['name'] = exploded_ingre['name'].str.lower().str.strip()
    exploded_ingre = exploded_ingre[exploded_ingre['name'] != ''].reset_index(drop=True)

    # values over the model limits would crash the whole load, so stop early
    too_long = (exploded_ingre['name'].str.len() > 100) | (exploded_ingre['unit'].str.len() > 50)
    if too_long.any():
        raise ValueError(f"{too_long.sum()} rows exceed name (100) or unit (50) length:\n"
                         f"{exploded_ingre.loc[too_long, 'original_text'].head()}")

    return exploded_ingre[['recipe_id', 'name', 'quantity', 'unit', 'original_text']]


def load_Ingredients(clean):
    ingredients = [Ingredient(name=n) for n in clean['name'].unique()]
    Ingredient.objects.bulk_create(ingredients, ignore_conflicts=True, batch_size=BATCH_SIZE)
    
    return dict(Ingredient.objects.values_list('name', 'id'))


def load_RecipeIngredients(clean, name_to_id):
    rows = [
        RecipeIngredient(
            recipe_id=r.recipe_id,
            ingredient_id=name_to_id[r.name],
            quantity=None if pd.isna(r.quantity) else r.quantity,  # NaN -> NULL
            unit=r.unit,
            original_text=r.original_text,
        )
        for r in clean.itertuples()
    ]
    RecipeIngredient.objects.bulk_create(rows, batch_size=BATCH_SIZE)
    return len(rows)
