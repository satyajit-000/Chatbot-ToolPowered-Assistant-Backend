# views.py
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from drf_spectacular.utils import extend_schema
from .responses import api_response
from django.db import connection
class HealthCheckView(APIView):
    permission_classes = []  # Public endpoint, no auth required

    @extend_schema(
        responses={200: {"type": "object"}},
        summary="API Health Check",
        description="Returns API status and basic info"
    )

    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1;")
                db_ok = cursor.fetchone()[0] == 1
        except Exception:
            db_ok = False

        return api_response(
            data={
                'is_authenticated': request.user.is_authenticated,
                'db_connected': db_ok
            },
            status_code=status.HTTP_200_OK,
            message="API is running"
        )
