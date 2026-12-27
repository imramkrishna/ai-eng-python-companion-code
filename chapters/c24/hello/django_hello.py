from django.conf import settings
from django.http import JsonResponse
from django.urls import path

settings.configure(ROOT_URLCONF=__name__, ALLOWED_HOSTS=["testserver"])


def hello(request, name):
    return JsonResponse({"message": f"Namaste, {name}!"})


urlpatterns = [path("hello/<str:name>", hello)]

if __name__ == "__main__":
    import django
    from django.test import Client

    django.setup()
    print(Client().get("/hello/Ram").json())
