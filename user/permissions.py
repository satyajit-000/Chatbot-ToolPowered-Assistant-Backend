from rest_framework.permissions import BasePermission

class IsStaffOrSuperUser(BasePermission):
    """
    Allow access only to staff or superusers
    """
    def has_permission(self, request, view) -> bool:
        return bool(
            request.user
            and request.user.is_authenticated
            and (request.user.is_staff or request.user.is_superuser)
        )

class IsSelfOrStaff(BasePermission):
    """
    User can access his own data.
    Staff / superuser can access any user.
    """

    def has_permission(self, request, view) -> bool:
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj) -> bool:
        return bool(
            request.user and (
                request.user.is_staff
                or request.user.is_superuser
                or obj.id == request.user.id
            )
        )

class IsSelfDeactivateOnly(BasePermission):
    """
    User can deactivate only himself.
    Superuser can deactivate anyone.
    """

    def has_permission(self, request, view) -> bool:
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj) -> bool:
        # Only allow PATCH / DELETE like actions
        if request.method not in ["PATCH", "DELETE"]:
            return False

        return bool(
            request.user and (
                request.user.is_superuser
                or obj.id == request.user.id
            )
        )
