from rest_framework.response import Response
from rest_framework.views import APIView


class RecommendationsView(APIView):
    """GET /api/recommendations/ - rekomendacje (etap 5: pandas + scikit-learn)."""

    def get(self, request):
        return Response({"detail": "Do zaimplementowania w etapie 5."}, status=501)
