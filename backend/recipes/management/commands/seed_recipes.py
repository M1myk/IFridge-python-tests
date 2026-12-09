import hashlib
import json

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from pantry.models import Product
from recipes.models import Recipe, RecipeIngredient


DEMO_RECIPES = [
    {
        "title": "Jajecznica na maśle",
        "description": "Szybkie śniadanie z trzech składników.",
        "category": "breakfast",
        "total_time_minutes": 10,
        "servings": 1,
        "ingredients": [("Jajko", "pcs", 2), ("Masło", "g", 10), ("Sól", "g", 1)],
        "instructions": [
            "Roztrzep jajka z solą.",
            "Rozpuść masło na patelni. Dodaj jajka i mieszaj na małym ogniu, aż się zetną.",
        ],
    },
    {
        "title": "Krem z marchewki",
        "description": "Kremowa zupa z marchewki i ziemniaka.",
        "category": "soup",
        "total_time_minutes": 35,
        "servings": 2,
        "ingredients": [
            ("Marchew", "g", 300), ("Ziemniak", "g", 150),
            ("Mleko", "ml", 100), ("Sól", "g", 2),
        ],
        "instructions": [
            "Obierz i pokrój marchew oraz ziemniaki. Zalej wodą i gotuj do miękkości.",
            "Odlej część wody, dodaj mleko i sól, a następnie zmiksuj na krem.",
        ],
    },
    {
        "title": "Zapiekanka ziemniaczana",
        "description": "Warstwy ziemniaków zapiekane z mlekiem i serem.",
        "category": "main",
        "total_time_minutes": 60,
        "servings": 2,
        "ingredients": [
            ("Ziemniak", "g", 500), ("Mleko", "ml", 150), ("Ser żółty", "g", 80),
            ("Masło", "g", 10), ("Sól", "g", 2),
        ],
        "instructions": [
            "Pokrój ziemniaki cienko i ułóż warstwami w naczyniu wysmarowanym masłem.",
            "Zalej osolonym mlekiem i posyp startym serem.",
            "Piecz w 190°C przez około 45 minut, aż ziemniaki zmiękną.",
        ],
    },
]


class Command(BaseCommand):
    help = "Dodaje przykładowe przepisy i brakujące produkty do katalogu."

    @transaction.atomic
    def handle(self, *args, **options):
        added = 0
        for example in DEMO_RECIPES:
            content_hash = hashlib.sha256(
                json.dumps(example, sort_keys=True, ensure_ascii=False).encode("utf-8")
            ).hexdigest()
            recipe_fields = {
                key: value for key, value in example.items()
                if key not in {"ingredients", "instructions"}
            }
            recipe_fields["instructions"] = [
                {"step": index, "text": instruction}
                for index, instruction in enumerate(example["instructions"], start=1)
            ]
            recipe, created = Recipe.objects.get_or_create(
                content_hash=content_hash, defaults=recipe_fields,
            )
            if not created:
                continue

            for name, unit, quantity in example["ingredients"]:
                product, _ = Product.objects.get_or_create(
                    name__iexact=name,
                    defaults={
                        "name": name, "default_unit": unit,
                        "is_pantry_staple": name == "Sól",
                    },
                )
                if product.default_unit != unit:
                    raise CommandError(
                        f"Produkt „{name}” ma w katalogu jednostkę "
                        f"„{product.default_unit}”, a przepis wymaga „{unit}”."
                    )
                RecipeIngredient.objects.create(
                    recipe=recipe, product=product, name=product.name,
                    quantity=quantity, unit=unit,
                )
            added += 1

        self.stdout.write(self.style.SUCCESS(f"Dodano przepisów: {added}."))
