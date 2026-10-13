from abc import ABC, abstractmethod
from app.core.schemas.prediction import PredictionResult


class BaseModel(ABC):
    __slots__ = ()

    @abstractmethod
    def load(self, data: bytes) -> None:
        ...

    @abstractmethod
    def predict(self, data: list[dict]) -> list[PredictionResult]:
        ...
