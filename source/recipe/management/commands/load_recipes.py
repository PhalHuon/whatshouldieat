import logging
from django.db import transaction
import pandas as pd
import zipfile
import urllib.request
import io
from django.core.management.base import BaseCommand

from recipe.models import Ingredient, Recipe, RecipeIngredient
from recipe.utilities.upload_environment import (
    load_Recipe, clean_Ingredients, load_Ingredients, load_RecipeIngredients)

logger = logging.getLogger(__name__)

FOOD_URL = "https://eightportions.com/recipes_raw.zip"
FILES = [f"recipes_raw_nosource_{i}.json" for i in ("ar", "epi", "fn")]

class Command(BaseCommand):
    help = ("Download the recipe zip and load recipes and ingredients")

    def add_arguments(self, parser):
        """
        For testing only. Use --limit 200
        """
        parser.add_argument("--limit", type=int, help="load only the first N recipes")

    def handle(self, *args, **options):
        # files = ("recipes_raw/recipes_raw_nosource_ar.json",
        #         "recipes_raw/recipes_raw_nosource_epi.json",
        #         "recipes_raw/recipes_raw_nosource_fn.json")

        req = urllib.request.Request(FOOD_URL, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req) as response:
            z = zipfile.ZipFile(io.BytesIO(response.read()))

        for filename in FILES:
            with z.open(filename) as f:
                df = pd.read_json(f).transpose().reset_index().rename(columns={"index": "id"})

            df = df.dropna(subset=["title", "instructions"])
            df = df[(df["title"] != "") & (df["instructions"] != "")]
            if options["limit"] is not None:
                df = df.head(options["limit"])

            self.stdout.write(f"{filename}: parsing {len(df):,} recipes...")
            clean = clean_Ingredients(df)

            with transaction.atomic():
                recipes = load_Recipe(df)
                name_to_id = load_Ingredients(clean)
                RecipeIngredient.objects.filter(recipe_id__in=df["id"].tolist()).delete()
                rows = load_RecipeIngredients(clean, name_to_id)

            self.stdout.write(f"{filename}: {recipes:,} recipes, {rows:,} ingredient lines")
