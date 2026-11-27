from typing import Any
import pandas as pd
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


@dataclass(frozen=True)
class PredictionResult:
    raw_result: tuple[Any, ...]

    def to_dataframe(self) -> pd.DataFrame:
        try:

            df = pd.DataFrame(self.raw_result)

        except (ValueError, TypeError) as e:
            raise ValueError(
                f"Cannot convert prediction result to DataFrame: {e}"
            ) from e

        return df
