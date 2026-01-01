from rest_framework import viewsets, status
from .responses import api_response


class BaseModelViewSet(viewsets.ModelViewSet):
    """
    Wrap all successful responses in standard API format
    """

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        return api_response(
            data=response.data,
            status_code=response.status_code,
        )

    def retrieve(self, request, *args, **kwargs):
        response = super().retrieve(request, *args, **kwargs)
        return api_response(
            data=response.data,
            status_code=response.status_code,
        )

    def create(self, request, *args, **kwargs):
        response = super().create(request, *args, **kwargs)
        return api_response(
            data=response.data,
            message="Created successfully",
            status_code=response.status_code,
        )

    def update(self, request, *args, **kwargs):
        response = super().update(request, *args, **kwargs)
        return api_response(
            data=response.data,
            message="Updated successfully",
            status_code=response.status_code,
        )

    def partial_update(self, request, *args, **kwargs):
        response = super().partial_update(request, *args, **kwargs)
        return api_response(
            data=response.data,
            message="Updated successfully",
            status_code=response.status_code,
        )
