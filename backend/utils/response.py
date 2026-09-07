"""
FIXCONNECT - Standardized API Response Utilities
Provides consistent REST envelope across all endpoints:
{
    "success": true | false,
    "message": "Human readable message",
    "data": { ... } | [ ... ] | null,
    "errors": [ ... ] | null
}
"""

from flask import jsonify


def api_response(success=True, message="", data=None, errors=None, status_code=200):
    payload = {
        'success': success,
        'message': message,
        'data': data,
        'errors': errors
    }
    return jsonify(payload), status_code


def api_success(data=None, message="Operation completed successfully", status_code=200):
    return api_response(success=True, message=message, data=data, errors=None, status_code=status_code)


def api_error(message="Operation failed", errors=None, status_code=400):
    return api_response(success=False, message=message, data=None, errors=errors, status_code=status_code)


class ApiResponse:
    """Class-based wrapper providing static convenience methods."""

    @staticmethod
    def success(data=None, message="Success", status_code=200):
        return api_response(success=True, message=message, data=data, errors=None, status_code=status_code)

    @staticmethod
    def error(message="An error occurred", errors=None, status_code=500):
        return api_response(success=False, message=message, data=None, errors=errors, status_code=status_code)

    @staticmethod
    def bad_request(message="Bad request", errors=None):
        return api_response(success=False, message=message, data=None, errors=errors, status_code=400)

    @staticmethod
    def unauthorized(message="Unauthorized access"):
        return api_response(success=False, message=message, data=None, errors=None, status_code=401)

    @staticmethod
    def forbidden(message="Forbidden"):
        return api_response(success=False, message=message, data=None, errors=None, status_code=403)

    @staticmethod
    def not_found(message="Resource not found"):
        return api_response(success=False, message=message, data=None, errors=None, status_code=404)

