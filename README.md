# IFridge

Projekt zaliczeniowy — Dmytro Zvir, IO2.

IFridge pomaga wybierać posiłki na podstawie produktów w lodówce użytkownika.
Aplikacja udostępnia katalog produktów, własne zapasy, generowanie przepisów,
historię wyszukiwania i ulubione.

## Technologie i obecna architektura

- Python 3.13 w lokalnym środowisku projektu.
- Django i szablony HTML, CSS oraz JavaScript.
- Django REST Framework z ModelViewSet, DefaultRouter i APIView.
- PostgreSQL 16 uruchamiany przez Docker Compose.
- Oficjalny pakiet google-genai do generowania przepisów.

Wersje bibliotek zapisano w `backend/requirements.txt`.
Obecny interfejs renderuje Django. React, TypeScript i JWT pozostają planowanym
rozszerzeniem. Uwierzytelnianie stron korzysta z sesji Django, a API z domyślnych
mechanizmów DRF, w tym sesji i Basic Authentication.

## Uruchomienie

Polecenia wykonuj z głównego katalogu repozytorium. Potrzebujesz Pythona
zgodnego z wersją Django w requirements oraz działającego Docker Desktop
lub innego silnika Docker z Compose.

### Pierwsza konfiguracja

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
cp .env.example .env
```

Jeśli masz już własny `.env`, uzupełnij go zamiast kopiować plik przykładowy.
Ustaw losowy `DJANGO_SECRET_KEY` i własne hasło bazy. Sekret Django możesz
wygenerować poleceniem

```bash
python -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())'
```

Zmienne w `.env` są odczytywane przez Django i Docker Compose.

| Zmienna | Znaczenie |
| --- | --- |
| `DJANGO_SECRET_KEY` | Wymagany sekret Django |
| `DEBUG` | Lokalnie `True`, na serwerze produkcyjnym `False` |
| `ALLOWED_HOSTS` | Hosty oddzielone przecinkami |
| `DATABASE_NAME` | Nazwa bazy, domyślnie `ai_fridge` |
| `DATABASE_USER` | Użytkownik PostgreSQL |
| `DATABASE_PASSWORD` | Hasło użytkownika bazy |
| `DATABASE_HOST` | Przy Django uruchamianym lokalnie `127.0.0.1` |
| `DATABASE_PORT` | Domyślnie `5432` |
| `GEMINI_API_KEY` | Własny klucz Gemini do generowania |
| `GEMINI_MODEL` | Domyślnie `gemini-3.5-flash-lite`, można zmienić na model dostępny dla klucza |
| `RECIPE_CACHE_TTL_SECONDS` | Ważność cache w sekundach, domyślnie `604800`, czyli 7 dni |

`.env` jest pomijany przez Git. Po zmianie konfiguracji zrestartuj Django.

### Baza, migracje i dane początkowe

```bash
docker compose up -d --wait db
python backend/manage.py migrate
python backend/manage.py seed_products
python backend/manage.py createsuperuser
python backend/manage.py runserver
```

Otwórz [aplikację](http://127.0.0.1:8000/) lub
[panel administracyjny](http://127.0.0.1:8000/admin/).

`seed_products` uzupełnia wspólny katalog oraz oznacza podstawowe produkty.
Ponowne uruchomienie nie powiela pozycji. Zachowuje jednostki istniejących
produktów. Komenda nie dodaje zapasów do kont użytkowników.

Opcjonalne trzy ręczne przepisy demonstracyjne można dodać poleceniem

```bash
python backend/manage.py seed_recipes
```

### Kolejne uruchomienia

Po ponownym uruchomieniu komputera uruchom Docker Desktop, a następnie

```bash
source .venv/bin/activate
docker compose up -d --wait db
python backend/manage.py migrate
python backend/manage.py runserver
```

Compose uruchamia bazę danych. Django działa jako osobny proces w terminalu.
Polecenie `--wait` czeka na gotowość PostgreSQL przed uruchomieniem backendu.

## Obsługa aplikacji

1. Utwórz konto i zaloguj się.
2. W „Mojej lodówce” dodaj produkty z katalogu i podaj dostępne ilości.
3. Brakujący produkt utwórz przez „Dodaj nowy produkt”. Powstanie wpis
   w katalogu i zapas na Twoim koncie.
4. W „Przepisach” wybierz kategorię oraz czas i kliknij „Wygeneruj”.
5. Otwórz składniki i instrukcje. Zapisz interesujące dania w ulubionych.
6. Do zapisanych wyników wróć przez „Historię”.

Katalog jest wspólny. Zapasy, historia i ulubione są przypisane do konta.
Dodanie istniejącego produktu w formularzu lodówki zwiększa jego ilość.
Edycja zastępuje dostępną ilość, a usunięcie wymaga potwierdzenia.

Nowe produkty można tworzyć również bezpośrednio ze strony katalogu.
Wykrywanie duplikatów uwzględnia wielkość liter i normalizację spacji.

### Przepisy i dostępność składników

„Szukaj przepisów” przegląda istniejącą bazę, stosuje filtry i pokazuje
maksymalnie pięć najlepiej dopasowanych wyników. Początkowa strona
nie pokazuje automatycznych propozycji.

„Wygeneruj” wysyła zapasy i filtry do Gemini przez backend. Podczas generowania
wyświetlany jest ekran ładowania, a przyciski są wyłączone. Wywołanie odbywa się
przez POST chroniony tokenem CSRF.

Backend przyjmuje od 3 do 5 różnych, poprawnych przepisów. Jeśli pierwsza
odpowiedź nie wystarcza, wykonuje jedną dodatkową próbę. Każde wywołanie ma
limit 30 sekund na próbę HTTP. Przejściowe błędy HTTP 500, 502, 503 i 504
są ponawiane automatycznie raz przez SDK. Jeśli nadal brakuje trzech poprawnych propozycji, formularz
pokazuje błąd. Niepełna generacja nie jest zapisywana.

Django sprawdza strukturę, składniki, dodatnie ilości, jednostki, instrukcje,
kategorię i czas. Dopasowuje nazwy i aliasy produktów, sumuje wymagania
powtarzających się składników i porównuje je z zapasami użytkownika.
Ilości są przechowywane jako Decimal. Jednostki to `g`, `ml` i `pcs`.

Produkt bez dopasowania w katalogu pozostaje brakującym składnikiem.
Składniki opcjonalne nie blokują dostępności dania. Produkty podstawowe
są traktowane jako zawsze dostępne na podstawie flagi w katalogu.
Komenda danych początkowych oznacza wodę i przyprawy, m.in. sól, pieprz,
paprykę, oregano i cynamon. Flagą zarządza administrator.

| Kategoria | Wartość |
| --- | --- |
| Deser | `dessert` |
| Zupa | `soup` |
| Danie główne | `main` |
| Śniadanie | `breakfast` |
| Sałatka | `salad` |
| Przekąska | `snack` |
| Inne | `other` |

| Filtr czasu | Zakres |
| --- | --- |
| `short` | Do 20 minut |
| `medium` | 21–45 minut |
| `long` | Powyżej 45 minut |
| Puste pole | Dowolny czas |

### Historia, cache i ulubione

Poprawne generowanie zapisuje przepisy, snapshot zapasów i wyniki
wyszukiwania w transakcji. Hash treści ogranicza duplikowanie przepisów.

Cache identyfikuje użytkownika, zapasy, filtry, katalog, model oraz wersje
promptu, schematu i walidacji. Powtórzenie tych samych warunków w okresie
ważności cache wykorzystuje zapisane wyniki i nie tworzy duplikatu historii.
Wygasłe wyszukiwanie pozostaje w historii po zapisaniu nowego.
Brakujące ilości w historii dotyczą chwili generowania.

Ulubione wskazują wspólny przepis. Można je dodawać i usuwać z wyników,
historii i strony ulubionych. Na stronie ulubionych braki są wyliczane
z aktualnych zapasów. Ponowne dodanie nie tworzy duplikatu.

## Strony Django

| Adres | Funkcja |
| --- | --- |
| `/` | Publiczny katalog, po 20 produktów na stronę |
| `/products/add/` | Tworzenie produktu po zalogowaniu |
| `/accounts/register/` | Rejestracja |
| `/accounts/login/` | Logowanie |
| `/accounts/logout/` | Wylogowanie przez POST |
| `/pantry/` | Własne zapasy |
| `/pantry/add/` | Dodanie produktu z katalogu |
| `/pantry/add/new/` | Nowy produkt i zapas w jednej transakcji |
| `/pantry/<id>/edit/` | Edycja ilości |
| `/pantry/<id>/delete/` | Potwierdzenie i usunięcie |
| `/recipes/` | Wyszukiwanie przez GET i generowanie przez POST |
| `/recipes/history/` | Historia, po 20 wpisów na stronę |
| `/recipes/history/<id>/` | Własne zapisane wyniki |
| `/recipes/favorites/` | Ulubione, po 12 przepisów na stronę |
| `/recipes/<id>/favorite/` | Dodanie lub usunięcie ulubionego przez POST |
| `/admin/` | Panel administratora |

## REST API

### Swagger UI i OpenAPI

Po instalacji zależności i uruchomieniu Django otwórz
[Swagger UI](http://127.0.0.1:8000/swagger/).
Schemat OpenAPI jest dostępny pod `/api/schema/`.
Dokumentacja jest publiczna; endpointy danych nadal wymagają uwierzytelnienia.

Aby wykonać żądanie, kliknij **Authorize** i podaj login oraz hasło konta
(Basic Authentication), następnie wybierz endpoint, **Try it out** i **Execute**.
Możesz też wcześniej zalogować się przez `/accounts/login/` w tej samej przeglądarce;
Swagger obsługuje token CSRF sesji Django. Zmiany wspólnego katalogu przez API
wymagają `is_staff`. Operacje **Execute** wykonują rzeczywiste zmiany danych.
Basic Authentication na zdalnym serwerze wymaga HTTPS.

Swagger UI pobiera pliki interfejsu z CDN, więc do jego wyświetlenia potrzebny
jest dostęp do internetu. Schemat można zweryfikować poleceniem:

```bash
python backend/manage.py spectacular --file /tmp/ifridge-openapi.yaml --validate --fail-on-warn
```

### Zasoby

Punkt wejścia to `/api/v1/`. Trasy rejestruje DefaultRouter.
API wymaga uwierzytelnienia. Przy korzystaniu z sesji Django zapis wymaga CSRF.
Zwykły użytkownik zarządza własnymi zapasami. Modyfikowanie wspólnego katalogu
przez API wymaga `is_staff`. Formularz HTML pozwala zalogowanym użytkownikom
tworzyć nowe produkty.

| Zasób | Kolekcja | Szczegóły |
| --- | --- | --- |
| Produkty | `/api/v1/products/` | `/api/v1/products/<id>/` |
| Tagi | `/api/v1/tags/` | `/api/v1/tags/<id>/` |
| Przepisy | `/api/v1/recipes/` | `/api/v1/recipes/<id>/` |
| Składniki | `/api/v1/ingredients/` | `/api/v1/ingredients/<id>/` |
| Zapasy | `/api/v1/pantry/` | `/api/v1/pantry/<id>/` |

Kolekcje obsługują GET i POST. Szczegóły obsługują GET, PUT, PATCH i DELETE.
Serializator listy przepisów jest skrócony. Szczegóły i zapis korzystają
z pełnego serializatora, zagnieżdżonych składników, tagów i walidacji.
Dostępne są również

| Metoda i adres | Funkcja |
| --- | --- |
| `GET /api/v1/recipes/favorites/` | Własne ulubione |
| `POST /api/v1/recipes/<id>/favorite/` | Dodanie ulubionego |
| `DELETE /api/v1/recipes/<id>/favorite/` | Usunięcie własnego ulubionego |
| `GET /api/v1/summary/` | Liczniki katalogu oraz własnych zapasów, ulubionych i wyszukiwań |

Generowanie i przeglądanie historii jest obecnie obsługiwane przez strony
Django. Endpointy JWT i osobne API rejestracji, generowania oraz historii
pozostają do implementacji.

## Modele i układ kodu

- `users.User` rozszerza AbstractUser i wymaga unikalnego e-maila.
- `pantry.Product` przechowuje nazwę, jednostkę, aliasy i flagę produktu podstawowego.
- `pantry.PantryItem` łączy użytkownika z produktem i dostępną ilością.
- `recipes.Recipe` przechowuje treść przepisu i hash.
- `recipes.RecipeIngredient` łączy przepis z opcjonalnie dopasowanym produktem.
- `recipes.Tag` jest połączony z Recipe przez ManyToManyField.
- `recipes.Favorite` łączy konto i przepis.
- `recipes.RecipeSearch` przechowuje filtry, snapshot, fingerprint i ważność cache.
- `recipes.SearchResult` łączy wyszukiwanie z przepisem, pozycją i brakami.

Własne modele są zarejestrowane w panelu administracyjnym.

```text
backend/
├── config/                 # ustawienia, URL, router, widoki i uprawnienia API
├── users/                  # konto, formularze i serializator
├── pantry/                 # produkty, zapasy, formularze, widoki i static
├── recipes/                # przepisy, historia, cache, ulubione i testy
├── ai_integration/          # klient Gemini, prompt, schemat i walidacja generowania
├── templates/              # base.html i formularze konta
├── requirements.txt
└── manage.py
docker-compose.yml          # PostgreSQL z trwałym wolumenem
.env.example
```

## Weryfikacja

```bash
python backend/manage.py check
python backend/manage.py makemigrations --check --dry-run
python backend/manage.py test pantry users recipes --noinput
```

Testy korzystają z osobnej bazy PostgreSQL i wymagają uprawnień użytkownika
bazy do jej utworzenia. Pokrywają modele, formularze, API, izolację kont,
walidację generowania, cache, historię i ulubione. Gemini jest symulowane
w testach automatycznych, więc testy nie zużywają limitu zewnętrznego API.

## Typowe problemy

### Connection refused na porcie 5432

Django nie może połączyć się z PostgreSQL. Uruchom Docker Desktop i sprawdź

```bash
docker compose ps -a
docker compose up -d --wait db
python backend/manage.py migrate
```

Gdy kontener nadal nie jest gotowy, odczytaj jego logi

```bash
docker compose logs --tail=50 db
```

Dane PostgreSQL znajdują się w trwałym wolumenie. Zmiana hasła w `.env`
nie zmienia hasła już istniejącego użytkownika bazy. Zachowaj zgodność
konfiguracji z utworzoną bazą.

### Brak pakietu Django lub google.genai

Aktywuj `.venv` i zainstaluj zależności z `backend/requirements.txt`.
Możesz również uruchamiać polecenia przez `.venv/bin/python`.

### Port 8000 jest zajęty

Zatrzymaj poprzedni proces serwera albo użyj innego portu

```bash
python backend/manage.py runserver 8001
```

### Błąd generowania

Sprawdź klucz i model w lokalnym `.env`, zrestartuj Django oraz dodaj zapasy
do lodówki. Formularz rozróżnia błędy dostępu, niedostępny model,
limit zapytań, niepoprawne żądanie i błędy odpowiedzi.
Przy niedostatecznej liczbie poprawnych propozycji można ponowić generowanie.

## Dalszy rozwój

Planowane rozszerzenia obejmują frontend React + TypeScript, uwierzytelnianie
JWT i uzupełnienie API dla frontendu. Wdrożenie produkcyjne wymaga konfiguracji
serwera aplikacji, HTTPS, obsługi plików statycznych i ustawień bezpieczeństwa.
