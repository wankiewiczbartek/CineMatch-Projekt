from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import generics, permissions, status, viewsets
from rest_framework.exceptions import APIException
from rest_framework.response import Response
from rest_framework.views import APIView

from movies.models import Movie

from .models import Rating, WatchlistEntry
from .serializers import (
    RatingInputSerializer,
    RatingSerializer,
    WatchlistEntrySerializer,
    WatchlistStatusSerializer,
)


class Conflict(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "Ten film jest już na Twojej liście."
    default_code = "conflict"


class MovieRatingView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(request=RatingInputSerializer, responses={200: RatingSerializer, 201: RatingSerializer})
    def put(self, request, movie_id):
        movie = get_object_or_404(Movie, pk=movie_id)
        serializer = RatingInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        rating, created = Rating.objects.update_or_create(
            user=request.user,
            movie=movie,
            defaults={"score": serializer.validated_data["score"]},
        )
        return Response(
            RatingSerializer(rating).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )

    @extend_schema(responses={204: None})
    def delete(self, request, movie_id):
        rating = get_object_or_404(Rating, user=request.user, movie_id=movie_id)
        rating.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class MyRatingsView(generics.ListAPIView):
    serializer_class = RatingSerializer
    permission_classes = [permissions.IsAuthenticated]
    search_fields = ["movie__title"]
    ordering_fields = ["score", "updated_at"]
    ordering = ["-updated_at"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Rating.objects.none()
        return Rating.objects.filter(user=self.request.user).select_related("movie")


class WatchlistViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ["get", "post", "patch", "delete"]
    filterset_fields = ["status"]
    search_fields = ["movie__title"]
    ordering_fields = ["added_at"]
    ordering = ["-added_at"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return WatchlistEntry.objects.none()
        return WatchlistEntry.objects.filter(user=self.request.user).select_related("movie")

    def get_serializer_class(self):
        if self.action == "partial_update":
            return WatchlistStatusSerializer
        return WatchlistEntrySerializer

    def perform_create(self, serializer):
        movie = serializer.validated_data["movie"]
        if WatchlistEntry.objects.filter(user=self.request.user, movie=movie).exists():
            raise Conflict()
        serializer.save(user=self.request.user)
