# Uruchomienie testów

Potrzebne są Python i Google Chrome. Polecenia wykonaj w PowerShell
z katalogu projektu.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r tests/requirements.txt
cd tests
python -m pytest --headed
```

Opcja `--headed` pokazuje testy w Chrome. Bez niej testy działają bez okna.
Testy uruchamiają własny serwer i tymczasową bazę SQLite.
Nie wymagają ręcznego logowania, Dockera ani uruchomionej aplikacji.

## Raport

Po zakończeniu, z katalogu `tests/`, otwórz raport:

```powershell
Start-Process .\reports\tests.html
```

Raport XML jest w `tests/reports/results.xml`.
Zrzuty przy niepowodzeniu są zapisywane w `tests/screenshots/`
i dołączane do raportu HTML.


Samą lodówkę można uruchomić z katalogu `tests/`:

```powershell
python -m pytest --headed cases/test_pantry.py
```


Same przepisy i ulubione:

```powershell
python -m pytest --headed cases/test_recipes.py
```

Testy przepisów nie wymagają klucza Gemini.
