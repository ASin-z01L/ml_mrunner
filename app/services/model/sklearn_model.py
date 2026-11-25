from typing import Any
import joblib
import pickle
import io
import pandas as pd
from app.core.contracts.model import BaseModel
from app.core.schemas.io import PredictionResult, ModelMetadata


class SklearnModel(BaseModel):
    __slots__ = ()

    def __repr__(self):
        return f'{type(self).__name__}(metadata={self._metadata!r})'

    @staticmethod
    def _deserialize(raw_bytes: bytes, metadata: ModelMetadata) -> Any:
        try:

            model = joblib.load(io.BytesIO(raw_bytes))

        except (ValueError, EOFError, pickle.UnpicklingError) as e:
            raise ValueError(
                f'Error deserialize model {metadata.source!r}'
            ) from e

        if not hasattr(model, 'predict'):
            raise ValueError(f'The model {metadata.source!r} does not have a "predict" method')

        return model

    def predict(self, data: list[dict]) -> list[PredictionResult]:
        """
        Executes the model's predict method

        :param data: list[dict]
        :return: list[PredictionResult], model prediction
        """
        if not data:
            return []

        df_batch = pd.DataFrame(data)

        predictions = self._model.predict(df_batch)

        problem_type = self.metadata.extra.get('problem_type')

        if problem_type == 'regressor':
            convert = float
        elif problem_type == 'classifier':
            convert = str
        else:
            raise ValueError(f"Unknown or missing problem_type: {problem_type!r}")

        return [PredictionResult(prediction=convert(p)) for p in predictions]
