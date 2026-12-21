import django_filters
from .models import Movie


class MovieFilter(django_filters.FilterSet):
    genre = django_filters.NumberFilter(field_name="genres", label="ID gatunku")

    class Meta:
        model = Movie
        fields = {"year": ["exact", "gte", "lte"]}