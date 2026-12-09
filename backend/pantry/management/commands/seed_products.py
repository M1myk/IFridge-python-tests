from django.core.management.base import BaseCommand
from django.db import transaction

from pantry.models import Product


# Katalog obejmuje śniadania, zupy, dania główne, sałatki, desery i przekąski.
PRODUCTS = {
    "g": [
        "Mąka pszenna", "Mąka żytnia", "Mąka ziemniaczana", "Płatki owsiane",
        "Ryż", "Makaron", "Kasza gryczana", "Kasza jaglana", "Kuskus",
        "Bułka tarta", "Chleb", "Tortilla", "Cukier", "Cukier wanilinowy",
        "Miód", "Kakao", "Czekolada gorzka", "Proszek do pieczenia",
        "Drożdże suche", "Żelatyna", "Wiórki kokosowe", "Rodzynki",
        "Orzech włoski", "Migdały", "Masło orzechowe", "Dżem",
        "Masło", "Ser żółty", "Mozzarella", "Feta", "Twaróg",
        "Serek śmietankowy", "Jogurt naturalny", "Śmietana",
        "Pierś z kurczaka", "Pierś z indyka", "Mięso mielone wieprzowe",
        "Wołowina", "Boczek", "Szynka", "Łosoś", "Dorsz",
        "Tuńczyk w sosie własnym", "Tofu", "Soczewica czerwona",
        "Ciecierzyca konserwowa", "Fasola czerwona konserwowa", "Groszek",
        "Kukurydza konserwowa", "Ziemniak", "Marchew", "Brokuł",
        "Kalafior", "Cukinia", "Dynia", "Pieczarka", "Szpinak", "Sałata",
        "Rukola", "Kapusta biała", "Burak", "Seler korzeniowy",
        "Pietruszka korzeń", "Fasolka szparagowa", "Koncentrat pomidorowy",
        "Pomidory krojone konserwowe", "Ogórek kiszony", "Oliwki",
        "Truskawka", "Malina", "Borówka", "Musztarda", "Majonez",
    ],
    "ml": [
        "Mleko", "Napój owsiany", "Śmietanka 30%", "Kefir",
        "Olej rzepakowy", "Oliwa z oliwek", "Ocet jabłkowy",
        "Sos sojowy", "Passata pomidorowa", "Mleczko kokosowe",
        "Bulion warzywny", "Sok z cytryny", "Woda",
    ],
    "pcs": [
        "Jajko", "Cebula", "Czosnek", "Papryka czerwona", "Pomidor",
        "Ogórek", "Por", "Jabłko", "Banan", "Cytryna", "Pomarańcza",
        "Gruszka", "Awokado", "Bułka",
    ],
}

# Tylko przyprawy i woda są traktowane jako zawsze dostępne.
# Tłuszcze, cukier i pozostałe składniki wymagają zapasu w lodówce.
STAPLES = [
    "Sól", "Pieprz czarny", "Papryka słodka mielona", "Papryka ostra mielona",
    "Oregano suszone", "Bazylia suszona", "Tymianek suszony",
    "Majeranek suszony", "Liść laurowy", "Ziele angielskie",
    "Cynamon mielony", "Kurkuma", "Kmin rzymski mielony",
]

ALIASES = {
    "Jajko": ["jajka"],
    "Ziemniak": ["ziemniaki"],
    "Pomidor": ["pomidory"],
    "Pieczarka": ["pieczarki"],
    "Pierś z kurczaka": ["filet z kurczaka"],
    "Sól": ["sól kuchenna"],
    "Pieprz czarny": ["pieprz", "pieprz mielony"],
    "Papryka słodka mielona": ["papryka słodka"],
    "Papryka ostra mielona": ["papryka ostra"],
    "Oregano suszone": ["oregano"],
    "Bazylia suszona": ["bazylia"],
    "Tymianek suszony": ["tymianek"],
    "Majeranek suszony": ["majeranek"],
    "Cynamon mielony": ["cynamon"],
    "Kmin rzymski mielony": ["kumin", "kmin rzymski"],
}


class Command(BaseCommand):
    help = "Uzupełnia wspólny katalog produktów i oznacza podstawowe przyprawy."

    @transaction.atomic
    def handle(self, *args, **options):
        existing = {
            " ".join(product.name.casefold().split()): product
            for product in Product.objects.all()
        }
        added = 0
        updated = 0
        rows = [(name, unit) for unit, names in PRODUCTS.items() for name in names]
        rows.extend((name, "g") for name in STAPLES)
        for name, unit in rows:
            normalized = " ".join(name.casefold().split())
            product = existing.get(normalized)
            if product is None:
                product = Product(name=name, default_unit=unit)
                added += 1
            old_values = (product.is_pantry_staple, list(product.aliases))
            if name in STAPLES or name == "Woda":
                product.is_pantry_staple = True
            product.aliases = list(dict.fromkeys([*product.aliases, *ALIASES.get(name, [])]))
            if product.pk is None or old_values != (product.is_pantry_staple, product.aliases):
                if product.pk is not None:
                    updated += 1
                product.save()
            existing[normalized] = product

        self.stdout.write(self.style.SUCCESS(
            f"Dodano: {added}. Uzupełniono: {updated}. "
            f"Katalog: {Product.objects.count()}. "
            f"Produkty podstawowe: {Product.objects.filter(is_pantry_staple=True).count()}."
        ))
