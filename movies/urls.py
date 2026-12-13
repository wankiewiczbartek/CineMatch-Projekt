from rest_framework.routers import DefaultRouter

from .views import GenreViewSet, MovieViewSet

router = DefaultRouter()
router.register("genres", GenreViewSet, basename="genre")
router.register("movies", MovieViewSet, basename="movie")

urlpatterns = router.urls

# TODO etap 2/3: /auth/register|login|logout|me, /me/ratings, /me/watchlist,
# /me/favorites, /reviews/{id}/
