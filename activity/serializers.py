from rest_framework import serializers

from movies.models import Movie

from .models import Rating, WatchlistEntry


class RatingSerializer(serializers.ModelSerializer):
    movie_title = serializers.CharField(source="movie.title", read_only=True)

    class Meta:
        model = Rating
        fields = ["id", "movie", "movie_title", "score", "created_at", "updated_at"]
        read_only_fields = ["movie"]


class RatingInputSerializer(serializers.ModelSerializer):
    class Meta:
        model = Rating
        fields = ["score"]


class WatchlistEntrySerializer(serializers.ModelSerializer):
    movie = serializers.PrimaryKeyRelatedField(queryset=Movie.objects.all())
    movie_title = serializers.CharField(source="movie.title", read_only=True)

    class Meta:
        model = WatchlistEntry
        fields = ["id", "movie", "movie_title", "status", "added_at"]


class WatchlistStatusSerializer(serializers.ModelSerializer):
    movie_title = serializers.CharField(source="movie.title", read_only=True)

    class Meta:
        model = WatchlistEntry
        fields = ["id", "movie", "movie_title", "status", "added_at"]
        read_only_fields = ["movie"]
