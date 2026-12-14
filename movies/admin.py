from django.contrib import admin

from .models import Genre, Movie


@admin.register(Movie)
class MovieAdmin(admin.ModelAdmin):
    list_display = ("title", "year")
    search_fields = ("title",)
    list_filter = ("year", "genres")


admin.site.register(Genre)