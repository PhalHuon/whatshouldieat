from django.contrib import admin

from recipe.models import Ingredient, Recipe, RecipeIngredient, UserChoice


@admin.register(Recipe)
class RecipeAdmin(admin.ModelAdmin):
    list_display = ("recipe_id", "title", "cuisine", "total_minutes", "effort", "weather")
    list_filter = ("cuisine", "effort", "weather")
    search_fields = ("title",)


@admin.register(Ingredient)
class IngredientAdmin(admin.ModelAdmin):
    list_display = ("id", "name")
    search_fields = ("name",)


@admin.register(RecipeIngredient)
class RecipeIngredientAdmin(admin.ModelAdmin):
    list_display = ("recipe", "ingredient", "quantity", "unit", "original_text")
    list_select_related = ("recipe", "ingredient")  # avoids one query per row
    raw_id_fields = ("recipe", "ingredient")  # a dropdown of every row would be huge
    search_fields = ("original_text", "ingredient__name")


@admin.register(UserChoice)
class UserChoiceAdmin(admin.ModelAdmin):
    list_display = ("user", "recipe", "action", "chosen_at", "weather", "leftover")
    list_select_related = ("user", "recipe")
    raw_id_fields = ("user", "recipe")
    list_filter = ("action", "weather", "leftover")
