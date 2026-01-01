from rest_framework.permissions import BasePermission, SAFE_METHODS

class IsMessageOwnerOrStaff(BasePermission):
    """
    Allow update only if:
    - owner of the message
    - or staff/superuser
    """

    def has_object_permission(self, request, view, obj):
        return (
            request.user.is_authenticated and
            (
                request.user.is_staff or
                request.user.is_superuser or
                obj.chatroom.user == request.user
            )
        )


class IsStaffOrSuperUserOnly(BasePermission):
    """
    Allow delete only for staff or superuser
    """

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated and
            (request.user.is_staff or request.user.is_superuser)
        )
