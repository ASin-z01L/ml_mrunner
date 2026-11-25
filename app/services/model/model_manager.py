from pathlib import Path
from app.core.contracts.model import BaseModel
from app.core.schemas.io import ModelMetadata
from app.services.model.sklearn_model import SklearnModel


class ModelManager:
    _REGISTRY: dict[str, type[BaseModel]] = {
        '.joblib': SklearnModel,
        '.pkl': SklearnModel,
    }

    @staticmethod
    def get_instance(raw_bytes: bytes, metadata: ModelMetadata) -> BaseModel:
        ext = Path(metadata.source).suffix.lower()

        model_class = ModelManager._REGISTRY.get(ext)

        if model_class is None:
            raise ValueError(f'The model {metadata.source!r} is not supported')

        return model_class.from_bytes(raw_bytes, metadata)
