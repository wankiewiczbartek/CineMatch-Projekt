from django.urls import path
from rest_framework.routers import SimpleRouter

from .views import MovieRatingView, MyRatingsView, WatchlistViewSet

router = SimpleRouter()
router.register("me/watchlist", WatchlistViewSet, basename="watchlist")

urlpatterns = [
    path("movies/<int:movie_id>/rating/", MovieRatingView.as_view(), name="movie-rating"),
    path("me/ratings/", MyRatingsView.as_view(), name="my-ratings"),
] + router.urls
