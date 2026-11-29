from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel


def serialize_value(value: Any) -> Any:
    if isinstance(value, BaseModel):
        return dump_model(value)
    if isinstance(value, datetime):
        return value.replace(microsecond=0).isoformat()
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, list):
        return [serialize_value(v) for v in value]
    if isinstance(value, dict):
        return {k: serialize_value(v) for k, v in value.items()}
    return value


def dump_model(model: BaseModel) -> dict:
    data = model.model_dump()
    return serialize_value(data)
