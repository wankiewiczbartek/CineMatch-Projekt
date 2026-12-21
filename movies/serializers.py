from rest_framework import serializers
from .exceptions import Conflict
from .models import Genre, Movie


class GenreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Genre
        fields = ["id", "name"]
        extra_kwargs = {"name": {"validators": []}}

    def validate_name(self, value):
        duplicates = Genre.objects.filter(name__iexact=value)
        if self.instance is not None:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise Conflict({"name": ["Gatunek o tej nazwie już istnieje."]})
        return value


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
        extra_kwargs = {"tmdb_id": {"validators": []}}

    def validate_year(self, value):
        if value < 1888 or value > 2100:
            raise serializers.ValidationError("Nieprawidłowy rok produkcji.")
        return value
    
    def validate_tmdb_id(self, value):
        if value is None:
            return value
        duplicates = Movie.objects.filter(tmdb_id=value)
        if self.instance is not None:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise Conflict({"tmdb_id": ["Film o tym tmdb_id już istnieje."]})
        return value