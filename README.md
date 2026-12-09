# IFridge — testy Selenium

Autor: Dmytro Zvir, IO2.

IFridge to mój własny projekt z zajęć AplikacjeWWW.
Projekt testowy korzysta z Pythona, Selenium, pytest i Page Object Model.

## Uruchomienie aplikacji

Polecenia wykonaj w PowerShell z katalogu projektu,
przy uruchomionym Docker Desktop:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r tests/requirements.txt
Copy-Item .env.example .env
```

W `.env` ustaw `DJANGO_SECRET_KEY` i hasło bazy. Jeśli plik już istnieje,
zostaw swoją konfigurację.

```powershell
docker compose up -d --wait db
python backend/manage.py migrate
python backend/manage.py seed_products
python backend/manage.py runserver
```

Aplikacja: [localhost](http://127.0.0.1:8000/).

## Etapy projektu

1. [Plan i przypadki testowe](tests/docs/01_plan/README.md)
2. [Implementacja testów](tests/docs/02_implementacja/README.md)
3. [Uruchomienie testów i raport](tests/docs/03_uruchomienie/README.md)
