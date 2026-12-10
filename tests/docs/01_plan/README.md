# Plan testów

Celem jest sprawdzenie kont, lodówki, przepisów i ulubionych w IFridge.
Przypadki obejmują poprawne i błędne dane.

EP — klasy równoważności. AWB — analiza wartości brzegowych.
Dane testowe znajdują się w `tests/data/`.
Każdy przypadek ma nową przeglądarkę i osobno przygotowane dane.

## Konta

Konta są przygotowywane zgodnie z warunkami danego przypadku.

| ID | Cel | Warunki wstępne | Kroki | Dane | Oczekiwany rezultat | Technika |
|---|---|---|---|---|---|---|
| TC-01 | Poprawna rejestracja i użycie nowego konta | Brak konta selenium_new | Otwórz rejestrację; uzupełnij NEW_ACCOUNT; wyślij; zaloguj nowe konto | NEW_ACCOUNT | Przekierowanie do logowania, komunikat sukcesu; nowe konto otwiera lodówkę | EP poprawna |
| TC-02 | Odrzucenie zajętego e-maila | Istnieje ACCOUNT | Zarejestruj nowy login z e-mailem ACCOUNT | Nowy login, zajęty e-mail, poprawne hasło | Błąd e-maila; nowe konto nie powstaje | EP niepoprawna |
| TC-03 | Dolna granica hasła minus 1 | Brak nowego konta | Wyślij rejestrację z hasłem długości 7 | Aq7!vZ2 | Błąd minimalnej długości 8; brak konta | AWB 7 |
| TC-04 | Dolna granica hasła | Brak nowego konta | Wyślij rejestrację z hasłem długości 8 | Aq7!vZ2x | Konto powstaje; przekierowanie do logowania | AWB 8 |
| TC-05 | Poprawne logowanie | Istnieje ACCOUNT | Otwórz logowanie; wpisz dane ACCOUNT; wyślij | ACCOUNT | Strona /pantry/ i nazwa użytkownika w nawigacji | EP poprawna |
| TC-06 | Błędne hasło | Istnieje ACCOUNT | Zaloguj z błędnym hasłem; otwórz /pantry/ | ACCOUNT.username; Niepoprawne!482 | Błąd logowania; prywatna strona przekierowuje do logowania | EP niepoprawna |
| TC-07 | Wylogowanie kończy dostęp | Istnieje ACCOUNT | Zaloguj; kliknij Wyloguj; otwórz /pantry/ | ACCOUNT | Powrót do logowania i brak dostępu do prywatnej strony | Przejście stanu |

## Lodówka

Warunki wspólne: zalogowane konto i produkt „Ryż testowy” w katalogu, jednostka g.

| ID | Cel | Warunki wstępne | Kroki | Dane | Oczekiwany rezultat | Technika |
|---|---|---|---|---|---|---|
| TC-08 | Dodanie produktu | Pusta lodówka | Wybierz produkt z listy; wpisz ilość; dodaj | 150 g | W lodówce pojawia się 150 g produktu | EP poprawna |
| TC-09 | Dodanie istniejącego produktu | W lodówce 150 g | Ponownie dodaj ten produkt | 50 g | Jeden wpis z ilością 200 g | Scenariusz pozytywny |
| TC-10 | Edycja ilości | W lodówce 150 g | Otwórz edycję; sprawdź blokadę produktu; wpisz ilość; zapisz | 80 g | Ilość wynosi 80 g; produkt jest ten sam | Scenariusz pozytywny |
| TC-11 | Odrzucenie zera | Pusta lodówka | Wybierz produkt; wpisz ilość; wyślij | 0 | Formularz blokuje zapis; brak wpisu | AWB poniżej minimum |
| TC-12 | Najmniejsza poprawna ilość | Pusta lodówka | Wybierz produkt; wpisz ilość; dodaj | 0.001 g | Zapis i wyświetlenie 0.001 g | AWB minimum |
| TC-13 | Anulowanie usunięcia | W lodówce 150 g | Kliknij Usuń; kliknij Anuluj | Produkt testowy | Produkt i ilość pozostają w lodówce | Scenariusz pozytywny |
| TC-14 | Potwierdzenie usunięcia | W lodówce 150 g | Kliknij Usuń; potwierdź usunięcie | Produkt testowy | Pusta lodówka; produkt pozostaje w katalogu | Scenariusz pozytywny |
| TC-15 | Izolacja kont | Inne konto ma 300 g; własne nie ma zapasów | Otwórz własną lodówkę | Dwa konta | Produkty drugiego konta nie są widoczne | Kontrola dostępu |

## Przepisy i ulubione

Warunki wspólne: zalogowane konto i przepisy wymagające 200 g ryżu.
Przepisy mają czasy 20, 21, 45 i 46 minut. Awaria AI jest symulowana.

| ID | Cel | Warunki wstępne | Kroki | Dane | Oczekiwany rezultat | Technika |
|---|---|---|---|---|---|---|
| TC-16 | Filtr kategorii | Zalogowane konto | Wybierz Zupa; szukaj | Kategoria soup | Tylko dwie zupy | EP |
| TC-17 | Krótki czas | Zalogowane konto | Wybierz Do 20 minut; szukaj | 20, 21, 45, 46 min | Tylko przepis 20 min | AWB |
| TC-18 | Średni czas | Zalogowane konto | Wybierz 21–45 minut; szukaj | 20, 21, 45, 46 min | Tylko przepisy 21 i 45 min | AWB |
| TC-19 | Długi czas | Zalogowane konto | Wybierz Powyżej 45 minut; szukaj | 20, 21, 45, 46 min | Tylko przepis 46 min | AWB |
| TC-20 | Brak dopasowania | Brak zupy do 20 min | Wybierz Zupa i Do 20 minut; szukaj | soup, short | Komunikat o braku przepisów | EP pusty wynik |
| TC-21 | Brakująca ilość | W lodówce 150 g ryżu | Wyszukaj śniadanie | Wymagane 200 g | Brakuje 50 g ryżu | EP niedobór |
| TC-22 | Dokładny zapas | W lodówce 200 g ryżu | Wyszukaj śniadanie | Wymagane 200 g | Wszystkie składniki dostępne | AWB |
| TC-23 | Dodanie ulubionego | Brak własnych ulubionych | Wyszukaj śniadanie; dodaj do ulubionych; otwórz Ulubione | Przepis śniadaniowy | Jeden ulubiony przepis i przycisk usunięcia | Scenariusz pozytywny |
| TC-24 | Usunięcie ulubionego | Własny ulubiony przepis | Otwórz Ulubione; usuń przepis | Przepis śniadaniowy | Pusta lista; przepis pozostaje w bazie | Scenariusz pozytywny |
| TC-25 | Modal i błąd generowania | Zapas ryżu, symulowana awaria AI | Kliknij Wygeneruj; sprawdź stan modala i przycisków przy wysłaniu; sprawdź odpowiedź | Komunikat błędu AI | Modal podczas oczekiwania, zablokowane przyciski; potem błąd, odblokowany formularz i brak zapisu historii | Scenariusz negatywny |

## Macierz pokrycia

| Wymaganie | Przypadki |
|---|---|
| Rejestracja i unikalny e-mail | TC-01, TC-02 |
| Minimalna długość hasła | TC-03, TC-04 |
| Poprawne i błędne logowanie | TC-05, TC-06 |
| Wylogowanie i ochrona dostępu | TC-07 |
| Dodawanie i sumowanie zapasów | TC-08, TC-09 |
| Edycja ilości | TC-10 |
| Dolna granica ilości | TC-11, TC-12 |
| Anulowanie i potwierdzenie usunięcia | TC-13, TC-14 |
| Izolacja zapasów kont | TC-15 |
| Kategoria i granice filtrów czasu | TC-16–TC-19 |
| Brak dopasowania filtrów | TC-20 |
| Brakujące składniki i dokładny zapas | TC-21, TC-22 |
| Dodawanie i usuwanie ulubionych | TC-23, TC-24 |
| Modal i błąd generowania | TC-25 |
