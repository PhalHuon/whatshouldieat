import logging
import os
import pandas as pd
import requests
import zipfile
import urllib.request
from django.core.management.base import BaseCommand

from recipe.models import Ingredient, Recipe, RecipeIngredient
# from recipe.utilities.upload_environment 

logger = logging.getLogger(__name__)

FOOD_URL = "https://eightportions.com/recipes_raw.zip"
FILE_PATH = "/tmp/recipe_raw.zip"

# DEFAULT_SOURCE_FILE = "/tmp/"

class Command(BaseCommand):
    help = ("Download recipe zipped json files, build RecipeIngredient, delete the file")

    def handle(self, *args, **options):
        try:
            # files = ("recipes_raw/recipes_raw_nosource_ar.json",
            #         "recipes_raw/recipes_raw_nosource_epi.json",
            #         "recipes_raw/recipes_raw_nosource_fn.json")

            headers = {"User-Agent": "Mozilla/5.0"}

            req = urllib.request.Request(FOOD_URL, headers = headers)

            with urllib.request.urlopen(req) as response:
                # html = response.read().decode("utf-8")
                with zipfile.ZipFile(io.BytesIO(response.read())) as z:
                    with z.open("recipes_raw_nosource_ar.json") as f:
                        df = pd.read_json(f)

            # count = upload_recipe(df)
            # self.stdout.write(f"Uploaded {count:, } rows")

        finally:
            if os.path.exists(FILE_PATH):
                os.remove(FILE_PATH)
