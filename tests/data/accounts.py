ACCOUNT = {
    "username": "selenium_owner",
    "email": "selenium_owner@example.test",
    "password": "Wlasne!Konto482",
}
NEW_ACCOUNT = {
    "username": "selenium_new",
    "email": "selenium_new@example.test",
    "password": "Nowe!Konto573",
}
PASSWORD_BOUNDARIES = [("Aq7!vZ2", False), ("Aq7!vZ2x", True)]
INVALID_LOGINS = [
    (ACCOUNT["username"], "Niepoprawne!482"),
    ("nieistniejacy_user", ACCOUNT["password"]),
]
