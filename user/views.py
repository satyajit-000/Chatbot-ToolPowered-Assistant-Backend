from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.permissions import IsAuthenticated
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from .serializers import MyTokenObtainPairSerializer, MyTokenRefreshSerializer
from .models import User
from core.responses import api_response

from drf_spectacular.utils import (
    extend_schema,
    # OpenApiExample,
    OpenApiResponse,
    # OpenApiTypes,
)




class SignUpView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        request={
            "application/json": {
                "type": "object",
                "properties": {
                    "username": {"type": "string"},
                    "email": {"type": "string", "format": "email"},
                    "password": {"type": "string", "format": "password"},
                    "first_name": {"type": "string"},
                    "last_name": {"type": "string"},
                    "use_email_as_username": {"type": "boolean"},
                },
                "required": ["email", "password", "first_name"],
            }
        },
        responses={
            201: OpenApiResponse(
                description="User created successfully",
                response={
                    "type": "object",
                    "properties": {
                        "error": {"type": "boolean"},
                        "message": {"type": "string"},
                        "responseData": {
                            "type": "object",
                            "properties": {
                                "id": {"type": "integer"},
                                "email": {"type": "string"},
                                "username": {"type": "string"},
                            },
                        },
                    },
                },
            ),
            400: OpenApiResponse(description="Validation error"),
        },
        auth=None,  # 👈 IMPORTANT: removes Bearer auth from this endpoint
        tags=["auth"],
        summary="User Sign Up",
        description="Create a new user account",
    )
    def post(self, request):
        data = request.data
        use_email_as_username = data.get("use_email_as_username", False)
        email = data.get("email")
        password = data.get("password")
        first_name = data.get("first_name", "")
        last_name = data.get("last_name", "")
        username = email if use_email_as_username else data.get("username")

        if not email or not password:
            return api_response(
                error=True,
                status_code=status.HTTP_400_BAD_REQUEST,
                message="Email and password required",
                data=None,
            )

        if not use_email_as_username:
            if not username:
                return api_response(
                    error=True,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    message="User Name required",
                    data=None,
                )
            if User.objects.filter(username=username).exists():
                return api_response(
                    error=True,
                    status_code=status.HTTP_400_BAD_REQUEST,
                    message="User Name already exists",
                    data=None,
                )

        if User.objects.filter(email=email).exists():
            return api_response(
                error=True,
                status_code=status.HTTP_400_BAD_REQUEST,
                message="Email already registered",
                data=None,
            )

        try:
            validate_password(password)
        except ValidationError as e:
            return api_response(
                error=True,
                status_code=status.HTTP_400_BAD_REQUEST,
                message=str(e),
                data=None,
            )

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
        )

        return api_response(
            error=False,
            status_code=status.HTTP_201_CREATED,
            message="User created successfully",
            data={
                "id": user.id,
                "email": user.email,
                "username": user.username,
            },
        )

class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        request={
            "application/json": {
                "type": "object",
                "properties": {
                    "refresh": {"type": "string"},
                },
                "required": ["refresh"],
            }
        },
        responses={
            205: OpenApiResponse(description="Logout successful"),
            400: OpenApiResponse(description="Invalid token"),
        },
        tags=["auth"],
        summary="User Logout",
        description="Invalidate refresh token and logout user",
    )
    def post(self, request):
        refresh_token = request.data.get("refresh")

        if not refresh_token:
            return api_response(
                error=True,
                status_code=status.HTTP_400_BAD_REQUEST,
                message="Refresh token is required",
                data=None,
            )

        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
        except Exception:
            return api_response(
                error=True,
                status_code=status.HTTP_400_BAD_REQUEST,
                message="Invalid or expired refresh token",
                data=None,
            )

        return api_response(
            error=False,
            status_code=status.HTTP_205_RESET_CONTENT,
            message="Logged out successfully",
            data=None,
        )

class MyTokenObtainPairView(TokenObtainPairView):
    serializer_class = MyTokenObtainPairSerializer


class MyTokenRefreshView(TokenRefreshView):
    serializer_class = MyTokenRefreshSerializer
