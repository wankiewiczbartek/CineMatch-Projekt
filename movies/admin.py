from django.contrib import admin

from .models import Favorite, Genre, Movie, Rating, Review, WatchlistEntry


@admin.register(Movie)
class MovieAdmin(admin.ModelAdmin):
    list_display = ("title", "year")
    search_fields = ("title",)
    list_filter = ("year", "genres")


admin.site.register([Genre, Rating, Review, WatchlistEntry, Favorite])
