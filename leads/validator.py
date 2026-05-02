import json
import re
from typing import Type, TypeVar

from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)


class ValidationFailure(Exception):
    pass


_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.MULTILINE)


def parse(raw: str, model_cls: Type[T]) -> T:
    """Parse raw LLM output into a Pydantic model.

    Strips defensive code fences (Phi-3 occasionally adds them despite
    Ollama's format=json), then json.loads + model_validate.
    """
    if not raw or not raw.strip():
        raise ValidationFailure("empty response")

    cleaned = _FENCE_RE.sub("", raw).strip()

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as e:
        raise ValidationFailure(f"invalid JSON: {e}") from e

    try:
        return model_cls.model_validate(data)
    except ValidationError as e:
        raise ValidationFailure(f"schema mismatch: {e}") from e
