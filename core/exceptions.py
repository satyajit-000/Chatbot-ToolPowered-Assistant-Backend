from rest_framework.views import exception_handler
from rest_framework.response import Response


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)

    if response is None:
        print('exc', exc)
        print('exc', type(exc))
        print('context', context)
        return Response(
            {
                "error": True,
                "status": 500,
                "message": f"Internal server error ({exc})",
                "responseData": None,
                "metadata": str(context),
            },
            status=500,
        )
    
    print(response.data)

    return Response(
        {
            "error": True,
            "status": response.status_code,
            "message": response.data.get("detail", "Error"),
            "responseData": None,
            "metadata": str(response.data),
        },
        status=response.status_code,
    )
