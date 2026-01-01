from rest_framework.viewsets import ModelViewSet
from rest_framework.permissions import IsAuthenticated
from .models import User
from .serializers import UserSerializer
from .permissions import (
    IsStaffOrSuperUser,
    IsSelfOrStaff,
    IsSelfDeactivateOnly
)

class UserViewSet(ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        if self.action == "create":
            return [IsStaffOrSuperUser()]

        if self.action in {"update", "partial_update"}:
            return [IsSelfOrStaff()]

        if self.action == "destroy":
            return [IsSelfDeactivateOnly()]

        return super().get_permissions()
