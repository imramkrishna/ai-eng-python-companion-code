from django.contrib.auth import authenticate
from django.contrib.auth.hashers import check_password, make_password
from accounts.models import User

asha = User.objects.get(username="asha")
asha.password[:40]

algorithm, iterations, salt, digest = asha.password.split("$")
algorithm, iterations, len(salt), len(digest)

asha.check_password("correct-horse-42"), asha.check_password("Correct-horse-42")

make_password("pm25") == make_password("pm25")

authenticate(username="asha", password="correct-horse-42")

authenticate(username="asha", password="wrong") is None
