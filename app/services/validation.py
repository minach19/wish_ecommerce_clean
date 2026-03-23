"""Input validation helpers shared across services and routes."""

from __future__ import annotations

import re
from typing import Any, Dict, Iterable


_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class ValidationError(ValueError):
    """Raised when user input fails validation."""


def _require_fields(data: Dict[str, Any], fields: Iterable[str]) -> None:
    missing = [field for field in fields if not str(data.get(field, "")).strip()]
    if missing:
        raise ValidationError(f"Missing required fields: {', '.join(missing)}")


def _coerce_positive_int(value: Any, field: str) -> int:
    try:
        result = int(value)
    except (TypeError, ValueError):
        raise ValidationError(f"{field} must be a valid integer.") from None
    if result <= 0:
        raise ValidationError(f"{field} must be greater than 0.")
    return result


def _coerce_positive_float(value: Any, field: str) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError):
        raise ValidationError(f"{field} must be a valid number.") from None
    if result <= 0:
        raise ValidationError(f"{field} must be greater than 0.")
    return result


def validate_product_payload(data: Dict[str, Any], *, partial: bool = False) -> Dict[str, Any]:
    if not partial:
        _require_fields(data, ("name", "price", "stock"))

    payload: Dict[str, Any] = {}
    if "name" in data:
        name = str(data["name"]).strip()
        if len(name) < 3:
            raise ValidationError("Product name must contain at least 3 characters.")
        if len(name) > 35:
            raise ValidationError("Product name must not exceed 35 characters.")
        payload["name"] = name
    if "price" in data:
        payload["price"] = _coerce_positive_float(data["price"], "Price")
    if "description" in data:
        description = str(data["description"]).strip()
        if len(description) > 250:
            raise ValidationError("Summary must not exceed 250 characters.")
        payload["description"] = description or None
    if "image" in data:
        payload["image"] = str(data["image"]).strip() or None
    if "stock" in data:
        payload["stock"] = _coerce_positive_int(data["stock"], "Stock")
    return payload


def validate_user_payload(
    data: Dict[str, Any], *, require_password: bool = True
) -> Dict[str, Any]:
    required = ["username", "email"]
    if require_password:
        required.append("password")
    _require_fields(data, required)

    payload: Dict[str, Any] = {}
    username = str(data["username"]).strip()
    if len(username) < 3:
        raise ValidationError("Username must contain at least 3 characters.")
    payload["username"] = username

    email = str(data["email"]).strip().lower()
    if not _EMAIL_RE.match(email):
        raise ValidationError("Invalid email address.")
    payload["email"] = email

    if "password" in data and data["password"]:
        password = str(data["password"])
        if len(password) < 8:
            raise ValidationError("Password must contain at least 8 characters.")
        payload["password"] = password

    return payload


def validate_password_confirmation(password: str, confirmation: str) -> None:
    if len(password or "") < 8:
        raise ValidationError("Password must contain at least 8 characters.")
    if password != confirmation:
        raise ValidationError("Passwords do not match.")
