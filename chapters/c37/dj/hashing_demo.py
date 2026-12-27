"""How Django stores passwords, and moving to Argon2."""

import django
from django.conf import settings

settings.configure(
    PASSWORD_HASHERS=[
        "django.contrib.auth.hashers.Argon2PasswordHasher",  # new hashes
        "django.contrib.auth.hashers.PBKDF2PasswordHasher",  # still verifies old
    ]
)
django.setup()

from django.contrib.auth.hashers import (  # noqa: E402
    check_password,
    identify_hasher,
    make_password,
)

old = make_password("correct-horse-42", hasher="pbkdf2_sha256")
new = make_password("correct-horse-42")
print("pbkdf2:", old[:60] + "...")
print("argon2:", new[:60] + "...")
print("same password, same hash twice?", make_password("x") == make_password("x"))
print("verify old:", check_password("correct-horse-42", old))
print("verify wrong:", check_password("Correct-horse-42", new))

upgraded: list[str] = []
check_password("correct-horse-42", old, setter=lambda raw: upgraded.append(raw))
print("old hasher:", identify_hasher(old).algorithm)
print("rehash on login?", bool(upgraded))
