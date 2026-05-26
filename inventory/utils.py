"""
inventory/utils.py
------------------
Shared utilities: custom exception handler and response helpers.
All API errors are normalized to a consistent JSON shape.
"""

from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status






def success_response(data, status_code=status.HTTP_200_OK) -> Response:
    """Wrap data in a standard success envelope."""
    return Response({'status': 'success', 'data': data}, status=status_code)


def error_response(error: str, detail, status_code=status.HTTP_400_BAD_REQUEST) -> Response:
    """Return a standard error envelope."""
    return Response({'error': error, 'detail': detail}, status=status_code)


def validation_error_response(errors: dict) -> Response:
    """
    Convert DRF serializer errors into the required format:

    {
        "error": "validation_error",
        "detail": [
            {"field": "week_number", "message": "must be between 1 and 52"}
        ]
    }
    """
    detail = []
    for field, messages in errors.items():
        if isinstance(messages, list):
            for msg in messages:
                detail.append({'field': field, 'message': str(msg)})
        else:
            detail.append({'field': field, 'message': str(messages)})

    return Response(
        {'error': 'validation_error', 'detail': detail},
        status=status.HTTP_422_UNPROCESSABLE_ENTITY,
    )






def custom_exception_handler(exc, context) -> Response:
    """
    Override DRF's default exception handler to normalize all error responses.
    Keeps the standard 401/403/404 shapes but wraps them consistently.
    """
    response = exception_handler(exc, context)

    if response is not None:
        original_data = response.data


        if isinstance(original_data, dict) and 'error' in original_data:
            return response


        if isinstance(original_data, dict) and 'detail' in original_data:
            response.data = {
                'error': _status_to_error_key(response.status_code),
                'detail': str(original_data['detail']),
            }
            return response


        if isinstance(original_data, dict):
            detail = []
            for field, messages in original_data.items():
                if isinstance(messages, list):
                    for msg in messages:
                        detail.append({'field': field, 'message': str(msg)})
                else:
                    detail.append({'field': field, 'message': str(messages)})
            response.data = {'error': 'validation_error', 'detail': detail}
            return response

    return response


def _status_to_error_key(status_code: int) -> str:
    mapping = {
        400: 'bad_request',
        401: 'unauthorized',
        403: 'forbidden',
        404: 'not_found',
        405: 'method_not_allowed',
        409: 'conflict',
        422: 'validation_error',
        500: 'server_error',
    }
    return mapping.get(status_code, 'error')
