"""Centralized error handling and HTTP security headers."""

import logging

from flask import Flask, jsonify
from sqlalchemy.exc import IntegrityError
from werkzeug.exceptions import HTTPException

from backend.python_service.extensions import db
from backend.python_service.schemas.validators import ValidationError

logger = logging.getLogger(__name__)


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(ValidationError)
    def handle_validation_error(err: ValidationError):
        payload = {"error": err.message, "code": "VALIDATION_ERROR"}
        if err.field:
            payload["field"] = err.field
        return jsonify(payload), 400

    @app.errorhandler(IntegrityError)
    def handle_integrity_error(_err: IntegrityError):
        db.session.rollback()
        return (
            jsonify(
                {
                    "error": "Database constraint violation: duplicate or referenced record.",
                    "code": "CONFLICT",
                }
            ),
            409,
        )

    @app.errorhandler(429)
    def handle_rate_limit(_err):
        return (
            jsonify(
                {
                    "error": "Too many requests. Please wait before trying again.",
                    "code": "RATE_LIMITED",
                }
            ),
            429,
        )

    @app.errorhandler(HTTPException)
    def handle_http_exception(err: HTTPException):
        code_map = {
            400: "BAD_REQUEST",
            401: "UNAUTHORIZED",
            403: "FORBIDDEN",
            404: "NOT_FOUND",
            405: "METHOD_NOT_ALLOWED",
            409: "CONFLICT",
            413: "PAYLOAD_TOO_LARGE",
            422: "UNPROCESSABLE_ENTITY",
        }
        status = err.code or 500
        return (
            jsonify(
                {
                    "error": err.description or err.name,
                    "code": code_map.get(status, "HTTP_ERROR"),
                }
            ),
            status,
        )

    @app.errorhandler(Exception)
    def handle_unexpected_error(err: Exception):
        db.session.rollback()
        logger.exception("Unhandled server error: %s", err)
        return (
            jsonify(
                {
                    "error": "An unexpected internal server error occurred.",
                    "code": "INTERNAL_ERROR",
                }
            ),
            500,
        )


def register_security_headers(app: Flask) -> None:
    @app.after_request
    def apply_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Permissions-Policy", "camera=(), microphone=(), geolocation=()"
        )
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; "
            "script-src 'self'; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com; "
            "img-src 'self' data: https:; "
            "connect-src 'self' http://localhost:5000 http://127.0.0.1:5000; "
            "frame-ancestors 'none'; "
            "base-uri 'self'",
        )
        if not app.config.get("DEBUG") and not app.config.get("TESTING"):
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
            )
        return response
