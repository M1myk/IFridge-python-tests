# Implementacja testów

Testy napisane są w Pythonie z użyciem Selenium i pytest.

- `tests/pages/` — obiekty stron Page Object Model.
- `tests/cases/` — scenariusze i asercje.
- `tests/data/` — dane testowe.
- `tests/conftest.py` — fixtures i zapis zrzutów przy niepowodzeniu.
- `tests/settings.py` — konfiguracja serwera i tymczasowej bazy SQLite.
- `tests/requirements.txt` — biblioteki potrzebne do uruchomienia.

Synchronizacja korzysta z WebDriverWait. Lokalizatory używają ID i CSS.
Dane są parametryzowane. Każdy test ma nową przeglądarkę oraz przygotowane
osobno dane. Przeglądarka jest zamykana po teście.

Obiekty stron kont są w `tests/pages/accounts.py`, a lodówki w
`tests/pages/pantry.py`. Testy lodówki używają listy rozwijanej produktów
i formularzy dodawania, edycji oraz potwierdzenia usunięcia.

Obiekt strony przepisów jest w `tests/pages/recipes.py`, dane w
`tests/data/recipes.py`, a scenariusze w `tests/cases/test_recipes.py`.
Filtry obsługiwane są przez Select.
Test modala zapisuje jego stan i blokadę przycisków po zdarzeniu submit,
przed przejściem na odpowiedź POST. Odpowiedź AI jest symulowana.

Po wysłaniu formularza test czeka na zmianę dokumentu przez
`performance.timeOrigin` i stan `document.readyState` równy `complete`.
Nie odczytuje elementów poprzedniej strony po nawigacji.
