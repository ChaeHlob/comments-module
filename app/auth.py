import hmac
import os
from functools import wraps
from flask import request, Response


def require_auth(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        auth = request.authorization
        expected_user = os.getenv("ADMIN_USER", "admin")
        expected_pass = os.getenv("ADMIN_PASSWORD", "")

        if (
            not auth
            or not expected_pass
            or not hmac.compare_digest(auth.username or "", expected_user)
            or not hmac.compare_digest(auth.password or "", expected_pass)
        ):
            return Response(
                "Unauthorized",
                401,
                {"WWW-Authenticate": 'Basic realm="Admin Area"'},
            )

        return fn(*args, **kwargs)

    return wrapper
