from django.urls import path
from .views import (
    SignUpView,
    LogoutView,
    MyTokenObtainPairView, 
    MyTokenRefreshView
)

urlpatterns = [
    path("signup/", SignUpView.as_view(), name="signup"),
    path("login/", MyTokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("refresh/", MyTokenRefreshView.as_view(), name="token_refresh"),
    path("logout/", LogoutView.as_view(), name="logout"),
]
