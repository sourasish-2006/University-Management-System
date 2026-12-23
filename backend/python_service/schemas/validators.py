"""Input validation, sanitization, and pagination helpers."""

import re
from datetime import date, datetime
from urllib.parse import urlparse

from flask import request

USERNAME_RE = re.compile(r"^[A-Za-z0-9._-]{3,64}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
TIME_HHMM_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")
VALID_DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
VALID_ATTENDANCE_STATUSES = ("present", "absent", "late", "excused")
VALID_EXAM_TYPES = ("midterm", "final", "quiz", "practical")
VALID_NOTIFICATION_CATEGORIES = ("announcement", "assignment", "exam", "attendance", "system")


class ValidationError(Exception):
    """Raised when request input fails server-side validation."""

    def __init__(self, message: str, field: str | None = None):
        super().__init__(message)
        self.message = message
        self.field = field


def get_json_body() -> dict:
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ValidationError("Request body must be a valid JSON object.")
    return data


def require_str(data: dict, field: str, min_len: int = 1, max_len: int = 255) -> str:
    raw = data.get(field)
    if raw is None or not isinstance(raw, str):
        raise ValidationError(f"'{field}' is required and must be a string.", field)
    val = raw.strip()
    if len(val) < min_len:
        raise ValidationError(f"'{field}' must be at least {min_len} character(s).", field)
    if len(val) > max_len:
        raise ValidationError(f"'{field}' must not exceed {max_len} characters.", field)
    return val


def optional_str(data: dict, field: str, max_len: int = 255) -> str | None:
    if field not in data or data.get(field) is None:
        return None
    raw = data.get(field)
    if not isinstance(raw, str):
        raise ValidationError(f"'{field}' must be a string.", field)
    val = raw.strip()
    if not val:
        return None
    if len(val) > max_len:
        raise ValidationError(f"'{field}' must not exceed {max_len} characters.", field)
    return val


def validate_username(username: str, field: str = "username") -> str:
    val = (username or "").strip()
    if not USERNAME_RE.match(val):
        raise ValidationError(
            "Username must be 3-64 characters using letters, numbers, '.', '_' or '-'.",
            field,
        )
    return val


def validate_email(email: str | None, field: str = "email") -> str | None:
    if email is None or not email.strip():
        return None
    val = email.strip().lower()
    if len(val) > 120 or not EMAIL_RE.match(val):
        raise ValidationError("Please provide a valid email address.", field)
    return val


def validate_password(password: str, field: str = "password") -> str:
    if not isinstance(password, str) or len(password) < 8:
        raise ValidationError("Password must be at least 8 characters long.", field)
    if len(password) > 128:
        raise ValidationError("Password must not exceed 128 characters.", field)
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        raise ValidationError("Password must include at least one letter and one number.", field)
    return password


def validate_url(
    url: str | None,
    field: str = "link",
    allow_hash: bool = False,
    allow_relative: bool = True,
) -> str | None:
    if url is None or not url.strip():
        return None
    val = url.strip()
    if len(val) > 500:
        raise ValidationError(f"'{field}' must not exceed 500 characters.", field)
    if allow_hash and val.startswith("#"):
        return val
    if allow_relative and val.startswith("/") and not val.startswith("//"):
        return val
    parsed = urlparse(val)
    if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
        raise ValidationError(
            f"'{field}' must be a valid http(s) URL"
            + (" or anchor (#...)." if allow_hash else "."),
            field,
        )
    return val


def require_int(
    data: dict, field: str, min_val: int | None = None, max_val: int | None = None
) -> int:
    raw = data.get(field)
    if raw is None or isinstance(raw, bool):
        raise ValidationError(f"'{field}' is required and must be an integer.", field)
    try:
        val = int(raw)
    except (TypeError, ValueError):
        raise ValidationError(f"'{field}' must be a valid integer.", field) from None
    if min_val is not None and val < min_val:
        raise ValidationError(f"'{field}' must be at least {min_val}.", field)
    if max_val is not None and val > max_val:
        raise ValidationError(f"'{field}' must be at most {max_val}.", field)
    return val


def optional_int(
    data: dict, field: str, min_val: int | None = None, max_val: int | None = None
) -> int | None:
    if field not in data or data.get(field) in (None, ""):
        return None
    return require_int(data, field, min_val=min_val, max_val=max_val)


def require_float(
    data: dict, field: str, min_val: float | None = None, max_val: float | None = None
) -> float:
    raw = data.get(field)
    if raw is None or isinstance(raw, bool):
        raise ValidationError(f"'{field}' is required and must be a number.", field)
    try:
        val = float(raw)
    except (TypeError, ValueError):
        raise ValidationError(f"'{field}' must be a valid number.", field) from None
    if min_val is not None and val < min_val:
        raise ValidationError(f"'{field}' must be at least {min_val}.", field)
    if max_val is not None and val > max_val:
        raise ValidationError(f"'{field}' must be at most {max_val}.", field)
    return val


def optional_float(
    data: dict, field: str, min_val: float | None = None, max_val: float | None = None
) -> float | None:
    if field not in data or data.get(field) in (None, ""):
        return None
    return require_float(data, field, min_val=min_val, max_val=max_val)


def require_choice(data: dict, field: str, choices: tuple[str, ...]) -> str:
    val = require_str(data, field, min_len=1, max_len=50)
    if val not in choices:
        raise ValidationError(f"'{field}' must be one of: {', '.join(choices)}.", field)
    return val


def parse_date(raw: str | None, field: str = "date") -> date:
    if not raw or not isinstance(raw, str):
        raise ValidationError(f"'{field}' is required in YYYY-MM-DD format.", field)
    try:
        return date.fromisoformat(raw.strip())
    except ValueError:
        raise ValidationError(f"'{field}' must be a valid date (YYYY-MM-DD).", field) from None


def parse_datetime(raw: str | None, field: str = "due_date") -> datetime:
    if not raw or not isinstance(raw, str):
        raise ValidationError(f"'{field}' is required in ISO format.", field)
    normalized = raw.strip().replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(normalized)
        if dt.tzinfo is not None:
            dt = dt.replace(tzinfo=None)
        return dt
    except ValueError:
        raise ValidationError(
            f"'{field}' must be a valid ISO date/datetime (e.g. 2027-01-15T23:59).", field
        ) from None


def parse_time_hhmm(raw: str | None, field: str = "start_time") -> str:
    if not raw or not isinstance(raw, str) or not TIME_HHMM_RE.match(raw.strip()):
        raise ValidationError(f"'{field}' must be in 24-hour HH:MM format.", field)
    return raw.strip()


def parse_pagination(args, default_per_page: int = 20, max_per_page: int = 100) -> tuple[int, int]:
    try:
        page = int(args.get("page", 1))
    except (TypeError, ValueError):
        page = 1
    try:
        per_page = int(args.get("per_page", default_per_page))
    except (TypeError, ValueError):
        per_page = default_per_page
    page = max(1, page)
    per_page = max(1, min(per_page, max_per_page))
    return page, per_page


def paginate_query(query, page: int, per_page: int, serializer=None) -> dict:
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    items = [serializer(item) if serializer else item.to_dict() for item in pagination.items]
    return {
        "items": items,
        "pagination": {
            "page": pagination.page,
            "per_page": pagination.per_page,
            "total": pagination.total,
            "pages": pagination.pages,
            "has_next": pagination.has_next,
            "has_prev": pagination.has_prev,
        },
    }
