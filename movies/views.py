from django.db.models import Avg, Count
from rest_framework import permissions, viewsets
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from .filters import MovieFilter
from .models import Genre, Movie
from .serializers import GenreSerializer, MovieSerializer

TOP_RATED_MIN_RATINGS = 10

class IsAdminOrReadOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_staff)


class GenreViewSet(viewsets.ModelViewSet):
    queryset = Genre.objects.all()
    serializer_class = GenreSerializer
    permission_classes = [IsAdminOrReadOnly]
    pagination_class = None


class MovieViewSet(viewsets.ModelViewSet):
    serializer_class = MovieSerializer
    permission_classes = [IsAdminOrReadOnly]
    filterset_class = MovieFilter
    search_fields = ["title"]
    ordering_fields = ["title", "year", "avg_rating", "ratings_count"]

    def get_queryset(self):
        return (
            Movie.objects.prefetch_related("genres")
            .annotate(avg_rating=Avg("ratings__score"), ratings_count=Count("ratings"))
            .order_by("title")
        )

    def paginated_response(self, queryset):
        page = self.paginate_queryset(queryset)
        serializer = self.get_serializer(page, many=True)
        return self.get_paginated_response(serializer.data)

    @extend_schema(parameters=[
        OpenApiParameter("min_ratings", int, description="Minimalna liczba ocen filmu (domyślnie 10)"),
    ])
    @action(detail=False, url_path="top-rated")
    def top_rated(self, request):
        """Najwyżej oceniane filmy: najwyższa średnia ocen, tylko filmy z minimalną liczbą ocen."""
        try:
            min_ratings = int(request.query_params.get("min_ratings", TOP_RATED_MIN_RATINGS))
        except ValueError:
            min_ratings = 0
        if min_ratings < 1:
            raise ValidationError({"min_ratings": ["Podaj liczbę całkowitą większą od zera."]})
        movies = (
            self.filter_queryset(self.get_queryset())
            .filter(ratings_count__gte=min_ratings)
            .order_by("-avg_rating", "-ratings_count", "title")
        )
        return self.paginated_response(movies)
    
    @action(detail=False)
    def popular(self, request):
        """Najpopularniejsze filmy: najwięcej ocen."""
        movies = (
            self.filter_queryset(self.get_queryset())
            .filter(ratings_count__gte=1)
            .order_by("-ratings_count", "-avg_rating", "title")
        )
        return self.paginated_response(movies)