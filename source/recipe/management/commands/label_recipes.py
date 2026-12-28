from django.core.management.base import BaseCommand

from recipe.models import Recipe
from recipe.utilities.labels import label

FIELDS = ["cuisine", "total_minutes", "effort", "weather"]


class Command(BaseCommand):
    help = "Estimate cuisine, time, effort and weather for every recipe"

    def add_arguments(self, parser):
        parser.add_argument("--preview", type=int, help="print labels for N random recipes, save nothing")

    def handle(self, *args, **options):
        # recipes without ingredient lines can't be estimated, so they stay unlabelled
        recipes = Recipe.objects.filter(recipeingredient__isnull=False).distinct()
        if options["preview"]:
            recipes = recipes.order_by().values_list("pk", flat=True)
            recipes = Recipe.objects.filter(pk__in=list(recipes)).order_by("?")[:options["preview"]]

        batch, count = [], 0
        for r in recipes.prefetch_related("recipeingredient_set__ingredient").iterator(chunk_size=1000):
            names = [line.ingredient.name for line in r.recipeingredient_set.all()]
            values = label(r.title, r.instructions, names)
            if options["preview"]:
                self.stdout.write(" | ".join([r.title, *map(str, values.values())]))
                continue
            for field, value in values.items():
                setattr(r, field, value)
            batch.append(r)
            if len(batch) == 1000:
                count += Recipe.objects.bulk_update(batch, FIELDS)
                batch = []
        if not options["preview"]:
            count += Recipe.objects.bulk_update(batch, FIELDS)
            self.stdout.write(f"Labelled {count:,} recipes")
