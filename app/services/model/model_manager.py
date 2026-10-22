from pathlib import Path
from app.core.contracts.model import BaseModel
from app.services.model.sklearn_model import SklearnModel


class ModelManager:
    _REGISTRY: dict[str, type[BaseModel]] = {
        '.joblib': SklearnModel,
        '.pkl': SklearnModel,
    }

    @staticmethod
    def get_object(model_path: str, problem_type: str) -> BaseModel:
        ext = Path(model_path).suffix.lower()

        model_class = ModelManager._REGISTRY.get(ext)

        if model_class is None:
            raise ValueError(f'The model {model_path!r} is not supported')

        return model_class(problem_type=problem_type)
