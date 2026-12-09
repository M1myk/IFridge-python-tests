# Uruchomienie testów

Potrzebne są Python i Google Chrome. Polecenia wykonaj z katalogu projektu.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r tests/requirements.txt
cd tests
python -m pytest --headed
```

Jeśli środowisko `.venv` jest już przygotowane, pomiń jego tworzenie
i instalację bibliotek.

Opcja `--headed` pokazuje testy w Chrome. Bez niej testy działają bez okna.
Testy uruchamiają własny serwer i tymczasową bazę SQLite.
Nie wymagają ręcznego logowania, Dockera ani uruchomionej aplikacji.

## Raport

Po zakończeniu, z katalogu `tests/`, otwórz raport na macOS:

```bash
open reports/tests.html
```

Na innym systemie otwórz ten plik w przeglądarce.
Raport XML jest w `tests/reports/results.xml`.
Zrzuty przy niepowodzeniu są zapisywane w `tests/screenshots/`
i dołączane do raportu HTML.


Samą lodówkę można uruchomić z katalogu `tests/`:

```bash
python -m pytest --headed cases/test_pantry.py
```
