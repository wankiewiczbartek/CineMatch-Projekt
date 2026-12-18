from rest_framework import serializers

from .models import Genre, Movie


class GenreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Genre
        fields = ["id", "name"]


class MovieSerializer(serializers.ModelSerializer):
    genres = GenreSerializer(many=True, read_only=True)
    genre_ids = serializers.PrimaryKeyRelatedField(
        queryset=Genre.objects.all(), many=True, write_only=True, source="genres", required=False
    )
    avg_rating = serializers.FloatField(read_only=True)
    ratings_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Movie
        fields = [
            "id", "title", "year", "description", "poster_url", "tmdb_id",
            "genres", "genre_ids", "avg_rating", "ratings_count",
        ]

    def validate_year(self, value):
        if value < 1888 or value > 2100:
            raise serializers.ValidationError("Nieprawidłowy rok produkcji.")
        return value
