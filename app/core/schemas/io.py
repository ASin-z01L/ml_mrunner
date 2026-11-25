from pydantic import BaseModel
from typing import Any
from types import MappingProxyType
from dataclasses import dataclass, field
from collections.abc import Mapping


@dataclass(frozen=True)
class ModelMetadata:
    """
    Class fields are read-only
    """
    source: str
    extra: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        object.__setattr__(self, 'extra', MappingProxyType(dict(self.extra)))


class PredictionResult(BaseModel):
    prediction: str | float
