from django.db.models import Avg, Count
from rest_framework import permissions, viewsets

from .models import Genre, Movie
from .serializers import GenreSerializer, MovieSerializer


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
    filterset_fields = {"year": ["exact", "gte", "lte"], "genres": ["exact"]}
    search_fields = ["title"]
    ordering_fields = ["title", "year", "avg_rating", "ratings_count"]

    def get_queryset(self):
        return (
            Movie.objects.prefetch_related("genres")
            .annotate(avg_rating=Avg("ratings__score"), ratings_count=Count("ratings"))
            .order_by("title")
        )

    # TODO etap 3: top-rated, popular, rating (PUT/DELETE), reviews
