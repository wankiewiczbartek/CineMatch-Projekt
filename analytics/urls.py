from django.urls import path

from .views import RecommendationsView

urlpatterns = [
    path("recommendations/", RecommendationsView.as_view(), name="recommendations"),
    # TODO etap 5: analytics/similar/<id>/, analytics/clusters/, stats/*
]
