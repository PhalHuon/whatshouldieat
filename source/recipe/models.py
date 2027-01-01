from django.conf import settings
from django.db import models

class Recipe(models.Model):
    recipe_id = models.CharField(max_length=50, primary_key=True)
    title = models.CharField(max_length=250)
    instructions = models.TextField()
    # estimates filled in by the label_recipes command
    cuisine = models.CharField(max_length=20, blank=True)
    total_minutes = models.PositiveIntegerField(blank=True, null=True)
    effort = models.CharField(max_length=10, blank=True)
    weather = models.CharField(max_length=10, blank=True)

class Ingredient(models.Model):
    name = models.CharField(max_length=100, unique=True)

class RecipeIngredient(models.Model):
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE)  # If parent deleted, all child deleted too
    ingredient = models.ForeignKey(Ingredient, on_delete=models.PROTECT)  # blocks any delete
    quantity = models.FloatField(blank=True, null=True)  # null = database level, blank = form level
    unit = models.CharField(max_length=50, blank=True)
    original_text = models.TextField()

class UserChoice(models.Model):
    """One dish a user picked or turned down."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE)
    action = models.CharField(max_length=10, choices=[("cooked", "Cooked"), ("skipped", "Skipped")])
    rating = models.PositiveSmallIntegerField(blank=True, null=True)  # 1-5
    chosen_at = models.DateTimeField()  # gives weekday, meal time and season
    minutes_available = models.PositiveIntegerField(blank=True, null=True)
    weather = models.CharField(max_length=10, blank=True)
    carb_swap = models.CharField(max_length=50, blank=True)  # e.g. "white rice" instead of pasta
    side = models.CharField(max_length=100, blank=True)  # e.g. "toasted bread"
    leftover = models.BooleanField(default=False)

class PantryItem(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    ingredient = models.ForeignKey(Ingredient, on_delete=models.PROTECT)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user', 'ingredient'], name='one_pantry_row_per_ingredient')
        ]
