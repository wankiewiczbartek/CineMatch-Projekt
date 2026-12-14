from django.contrib import admin

from .models import Favorite, Rating, Review, WatchlistEntry

admin.site.register([Rating, Review, WatchlistEntry, Favorite])