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
