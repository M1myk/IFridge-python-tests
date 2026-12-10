RECIPES = [
    ("Ryż na śniadanie", "breakfast", 20),
    ("Zupa ryżowa krótka", "soup", 21),
    ("Zupa ryżowa długa", "soup", 45),
    ("Ryż zapiekany", "main", 46),
]
TIME_CASES = [
    ("short", [RECIPES[0][0]]),
    ("medium", [RECIPES[1][0], RECIPES[2][0]]),
    ("long", [RECIPES[3][0]]),
]
STOCK_CASES = [("150", "Ryż testowy — 50 g"),
               ("200", "Masz wszystkie wymagane składniki")]
INSTRUCTION = "Ugotuj ryż i podaj na talerzu."
GENERATION_ERROR = (
    "Nie udało się wygenerować przepisów. Spróbuj ponownie."
)
