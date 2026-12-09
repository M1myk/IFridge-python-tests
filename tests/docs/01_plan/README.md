# Plan testów

Celem jest sprawdzenie formularzy i dostępu do danych w IFridge.
Przypadki obejmują poprawne i błędne dane.

EP — klasy równoważności. AWB — analiza wartości brzegowych.
Dla hasła sprawdzana jest minimalna długość: 7 i 8 znaków.
Dane kont znajdują się w `tests/data/accounts.py`.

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
