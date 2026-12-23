import logging
import os
import pandas as pd
import zipfile
import urllib.request
import io
from django.core.management.base import BaseCommand

from recipe.models import Ingredient, Recipe, RecipeIngredient
from recipe.utilities.upload_environment import load_Recipe

logger = logging.getLogger(__name__)

FOOD_URL = "https://eightportions.com/recipes_raw.zip"

class Command(BaseCommand):
    help = ("Download recipe zipped json files, build RecipeIngredient, delete the file")

    def handle(self, *args, **options):
        # files = ("recipes_raw/recipes_raw_nosource_ar.json",
        #         "recipes_raw/recipes_raw_nosource_epi.json",
        #         "recipes_raw/recipes_raw_nosource_fn.json")

        headers = {"User-Agent": "Mozilla/5.0"}

        req = urllib.request.Request(FOOD_URL, headers = headers)

        with urllib.request.urlopen(req) as response:
            with zipfile.ZipFile(io.BytesIO(response.read())) as z:
                with z.open("recipes_raw_nosource_ar.json") as f:
                    df = pd.read_json(f)
                    df = df.transpose()
                    df = df.reset_index()
                    df = df.rename(columns={'index': 'id'})
        count = load_Recipe(df)
        self.stdout.write(f"Uploaded {count:,} rows")
        print(f"Len dataframe: {len(df)}")
        print(f"Dataframe Head: {df.head()}")
        
