# Plan testów

Celem jest sprawdzenie formularzy i dostępu do danych w IFridge.
Przypadki obejmują poprawne i błędne dane.

EP — klasy równoważności. AWB — analiza wartości brzegowych.
Dla hasła sprawdzana jest minimalna długość: 7 i 8 znaków.
Dane znajdują się w `tests/data/accounts.py` i `tests/data/pantry.py`.

## Przypadki testowe

| ID | Cel | Warunki wstępne | Kroki | Dane | Oczekiwany rezultat | Technika |
|---|---|---|---|---|---|---|
| TC-01 | Poprawna rejestracja i użycie nowego konta | Brak konta selenium_new | Otwórz rejestrację; uzupełnij NEW_ACCOUNT; wyślij; zaloguj nowe konto | NEW_ACCOUNT | Przekierowanie do logowania, komunikat sukcesu; nowe konto otwiera lodówkę | EP poprawna |
| TC-02 | Odrzucenie zajętego e-maila | Istnieje ACCOUNT | Zarejestruj nowy login z e-mailem ACCOUNT | Nowy login, zajęty e-mail, poprawne hasło | Błąd e-maila; nowe konto nie powstaje | EP niepoprawna |
| TC-03 | Odrzucenie różnych haseł | Brak nowego konta | Wyślij rejestrację z różnymi hasłami | NEW_ACCOUNT; potwierdzenie Inne!Haslo932 | Błąd formularza; konto nie powstaje | EP niepoprawna |
| TC-04 | Dolna granica hasła minus 1 | Brak nowego konta | Wyślij rejestrację z hasłem długości 7 | Aq7!vZ2 | Błąd minimalnej długości 8; brak konta | AWB 7 |
| TC-05 | Dolna granica hasła | Brak nowego konta | Wyślij rejestrację z hasłem długości 8 | Aq7!vZ2x | Konto powstaje; przekierowanie do logowania | AWB 8 |
| TC-06 | Poprawne logowanie | Istnieje ACCOUNT | Otwórz logowanie; wpisz dane ACCOUNT; wyślij | ACCOUNT | Strona /pantry/ i nazwa użytkownika w nawigacji | EP poprawna |
| TC-07 | Błędne hasło | Istnieje ACCOUNT | Zaloguj z błędnym hasłem; otwórz /pantry/ | ACCOUNT.username; Niepoprawne!482 | Błąd logowania; prywatna strona przekierowuje do logowania | EP niepoprawna |
| TC-08 | Nieistniejący login | Istnieje tylko ACCOUNT | Zaloguj nieistniejący login; otwórz /pantry/ | nieistniejacy_user; ACCOUNT.password | Błąd logowania; prywatna strona niedostępna | EP niepoprawna |
| TC-09 | Wylogowanie kończy dostęp | Istnieje ACCOUNT | Zaloguj; kliknij Wyloguj; otwórz /pantry/ | ACCOUNT | Powrót do logowania i brak dostępu do prywatnej strony | Przejście stanu |
| TC-10 | Ochrona przed anonimowym dostępem | Nowa niezalogowana przeglądarka | Otwórz /pantry/ | Brak danych logowania | Przekierowanie do logowania z parametrem next | EP anonimowy |

## Macierz pokrycia

| Wymaganie | Przypadki |
|---|---|
| Rejestracja poprawnego konta | TC-01 |
| Unikalny e-mail | TC-02 |
| Zgodność potwierdzenia hasła | TC-03 |
| Minimalna długość hasła | TC-04, TC-05 |
| Poprawne i błędne uwierzytelnianie | TC-06, TC-07, TC-08 |
| Zakończenie sesji | TC-09 |
| Ochrona dostępu | TC-07, TC-08, TC-09, TC-10 |


## Lodówka

Warunki wspólne: zalogowane konto testowe i produkt „Ryż testowy” w katalogu,
jednostka g. Dane przygotowywane są osobno dla każdego przypadku.
Walidacja ilości obejmuje komunikaty przeglądarki oraz formularza Django.

| ID | Cel | Warunki wstępne | Kroki | Dane | Oczekiwany rezultat | Technika |
|---|---|---|---|---|---|---|
| TC-11 | Dodanie produktu | Pusta lodówka | Wybierz produkt z listy; wpisz ilość; dodaj | 150 g | W lodówce pojawia się 150 g produktu | EP poprawna |
| TC-12 | Dodanie istniejącego produktu | W lodówce 150 g | Ponownie dodaj ten produkt | 50 g | Jeden wpis z ilością 200 g | Scenariusz pozytywny |
| TC-13 | Edycja ilości | W lodówce 150 g | Otwórz edycję; sprawdź blokadę produktu; wpisz ilość; zapisz | 80 g | Ilość wynosi 80 g; produkt jest ten sam | Scenariusz pozytywny |
| TC-14 | Odrzucenie ilości ujemnej | Pusta lodówka | Wybierz produkt; wpisz ilość; wyślij | -0.001 | Formularz blokuje zapis; brak wpisu | EP niepoprawna |
| TC-15 | Odrzucenie zera | Pusta lodówka | Wybierz produkt; wpisz ilość; wyślij | 0 | Formularz blokuje zapis; brak wpisu | AWB poniżej minimum |
| TC-16 | Odrzucenie nadmiernej precyzji | Pusta lodówka | Wybierz produkt; wpisz ilość; wyślij | 0.0001 | Formularz blokuje zapis; brak wpisu | EP niepoprawna |
| TC-17 | Wymagana ilość | Pusta lodówka | Wybierz produkt; zostaw pustą ilość; wyślij | Puste pole | Formularz blokuje zapis; brak wpisu | EP niepoprawna |
| TC-18 | Przekroczenie maksimum | Pusta lodówka | Wybierz produkt; wpisz ilość; wyślij | 10000000 | Formularz blokuje zapis; brak wpisu | AWB powyżej maksimum |
| TC-19 | Najmniejsza poprawna ilość | Pusta lodówka | Wybierz produkt; wpisz ilość; dodaj | 0.001 g | Zapis i wyświetlenie 0.001 g | AWB minimum |
| TC-20 | Największa poprawna ilość | Pusta lodówka | Wybierz produkt; wpisz ilość; dodaj | 9999999.999 g | Zapis i wyświetlenie podanej ilości | AWB maksimum |
| TC-21 | Anulowanie usunięcia | W lodówce 150 g | Kliknij Usuń; kliknij Anuluj | Produkt testowy | Produkt i ilość pozostają w lodówce | Scenariusz pozytywny |
| TC-22 | Potwierdzenie usunięcia | W lodówce 150 g | Kliknij Usuń; potwierdź usunięcie | Produkt testowy | Pusta lodówka; produkt pozostaje w katalogu | Scenariusz pozytywny |
| TC-23 | Pusta lodówka | Konto bez zapasów | Otwórz lodówkę | Brak zapasów | Komunikat „Twoja lodówka jest pusta” | EP pusty zbiór |
| TC-24 | Izolacja kont | Inne konto ma 300 g; własne nie ma zapasów | Otwórz własną lodówkę | Dwa konta | Produkty drugiego konta nie są widoczne | Kontrola dostępu |

## Pokrycie lodówki

| Wymaganie | Przypadki |
|---|---|
| Dodawanie i sumowanie zapasów | TC-11, TC-12 |
| Edycja ilości | TC-13 |
| Walidacja ilości | TC-14–TC-20 |
| Usuwanie i anulowanie | TC-21, TC-22 |
| Pusta lista | TC-23 |
| Własne zapasy użytkownika | TC-24 |
