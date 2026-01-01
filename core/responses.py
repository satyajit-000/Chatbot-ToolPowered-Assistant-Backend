from rest_framework.response import Response
from rest_framework import status


def api_response(
    *,
    data=None,
    message="Success",
    status_code=status.HTTP_200_OK,
    error=False,
    metadata=None,
):
    return Response(
        {
            "error": error,
            "status": status_code,
            "message": message,
            "responseData": data,
            "metadata": metadata,
        },
        status=status_code,
    )
