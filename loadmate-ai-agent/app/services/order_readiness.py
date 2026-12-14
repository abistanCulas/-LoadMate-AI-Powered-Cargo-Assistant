"""Backend OrderCreate readiness checks for a partial OrderDraft."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Union

from pydantic import BaseModel, ConfigDict, ValidationError

from app.schemas.order_draft import OrderDraft


ALLOWED_HANDLING = frozenset(
    {"perishable", "covered", "dry", "fragile", "refrigerated"}
)
REQUIRED_ORDER_FIELDS = (
    "cargo_type",
    "quantity",
    "unit",
    "weight_kg",
    "deadline",
    "pickup_label",
    "pickup_latitude",
    "pickup_longitude",
    "dropoff_label",
    "dropoff_latitude",
    "dropoff_longitude",
)


class OrderReadiness(BaseModel):
    """Readiness result with absent fields separated from invalid values."""

    model_config = ConfigDict(frozen=True)

    is_ready: bool
    missing_fields: List[str]
    validation_errors: List[str]


def _missing_fields(data: Dict[str, Any]) -> List[str]:
    missing = []
    for field in REQUIRED_ORDER_FIELDS:
        value = data.get(field)
        if value is None or (isinstance(value, str) and not value.strip()):
            missing.append(field)
    return missing


def validate_order_readiness(
    draft: Union[OrderDraft, Dict[str, Any]],
) -> OrderReadiness:
    """Check whether draft data can satisfy Backend ``OrderCreate``.

    Accepts an ``OrderDraft`` or raw mapping so invalid inputs can be reported
    as structured validation errors instead of being silently repaired. Values
    are never inferred or filled in beyond the schema's normal defaults.
    """
    raw_data = draft.model_dump(mode="python") if isinstance(draft, OrderDraft) else dict(draft)
    missing_fields = _missing_fields(raw_data)
    errors: List[str] = []

    try:
        validated = OrderDraft.model_validate(raw_data)
        data = validated.model_dump(mode="python")
    except ValidationError as exc:
        data = raw_data
        for error in exc.errors(include_input=False):
            field = ".".join(str(part) for part in error["loc"])
            errors.append(f"{field}: {error['msg']}")

    deadline = data.get("deadline")
    if isinstance(deadline, datetime):
        normalized_deadline = (
            deadline if deadline.tzinfo is not None else deadline.replace(tzinfo=timezone.utc)
        )
        if normalized_deadline <= datetime.now(timezone.utc):
            errors.append("deadline: must be in the future")

    handling = data.get("handling", [])
    if isinstance(handling, list):
        invalid_handling = [
            value
            for value in handling
            if not isinstance(value, str) or value.strip().lower() not in ALLOWED_HANDLING
        ]
        if invalid_handling:
            errors.append(
                "handling: values must be among perishable, covered, dry, fragile, refrigerated"
            )
    elif handling is not None:
        errors.append("handling: must be a list of strings")

    return OrderReadiness(
        is_ready=not missing_fields and not errors,
        missing_fields=missing_fields,
        validation_errors=errors,
    )
