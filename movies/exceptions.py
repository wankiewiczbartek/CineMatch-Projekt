from rest_framework import status
from rest_framework.exceptions import APIException


class Conflict(APIException):
    """Błąd 409: obiekt o takich danych już istnieje (duplikat)."""

    status_code = status.HTTP_409_CONFLICT
    default_detail = "Taki obiekt już istnieje."
    default_code = "conflict"