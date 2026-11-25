from abc import ABC, abstractmethod
from app.core.schemas.io import PredictionResult, ModelMetadata
from typing import Self, Any


class BaseModel(ABC):
    __slots__ = '_model', '_metadata'

    def __init__(self, model: Any, metadata: ModelMetadata):
        self._model = model
        self._metadata = metadata

    @property
    def metadata(self):
        return self._metadata

    @classmethod
    def from_bytes(cls, raw_bytes: bytes, metadata: ModelMetadata) -> Self:
        """
        A factory method that loads a model into a wrapper object sets metadata for the model

        :param raw_bytes: bytes
        :param metadata: ModelMetadata
        :return: Self
        """
        model = cls._deserialize(raw_bytes, metadata)

        if model is None:
            raise ValueError(f"The method '_deserialize' returned 'None' for model from {metadata.source!r}")

        return cls(model=model, metadata=metadata)

    @staticmethod
    @abstractmethod
    def _deserialize(raw_bytes: bytes, metadata: ModelMetadata) -> Any:
        """
        Deserializes a model from bytes into an object

        :param raw_bytes: bytes
        :param metadata: ModelMetadata
        :return: Must return a valid model object or throw an exception
        """
        ...

    @abstractmethod
    def predict(self, data: list[dict]) -> list[PredictionResult]:
        """
        Executes the model's inference method

        :param data: list[dict]
        :return: list[PredictionResult]
        """
        ...
