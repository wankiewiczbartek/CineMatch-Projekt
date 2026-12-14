from django.db import models


class Genre(models.Model):
    name = models.CharField(max_length=50, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Movie(models.Model):
    title = models.CharField(max_length=200, db_index=True)
    year = models.PositiveSmallIntegerField(db_index=True)
    description = models.TextField(blank=True)
    poster_url = models.URLField(blank=True)
    tmdb_id = models.IntegerField(unique=True, null=True, blank=True)
    genres = models.ManyToManyField(Genre, related_name="movies", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["title"]

    def __str__(self):
        return f"{self.title} ({self.year})"