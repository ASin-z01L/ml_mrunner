import joblib
import io
import pandas as pd
from app.core.contracts.model import BaseModel
from app.core.schemas.prediction import PredictionResult


class SklearnModel(BaseModel):
    __slots__ = ('_model', '_model_type')

    def __init__(self, model_type: str):
        if model_type not in ('regressor', 'classifier'):
            raise ValueError('The parameter "model_type" must be set to either "regressor" or "classifier"')

        self._model = None
        self._model_type = model_type

    def __str__(self):
        return self.__repr__()

    def __repr__(self):
        return f'{type(self).__name__}(model_type={self._model_type!r})'

    def load(self, data: bytes) -> None:
        """
        Loads the model

        :param data:
        :return: None
        """
        if self._model is not None:
            return

        model = joblib.load(io.BytesIO(data))

        if not hasattr(model, 'predict'):
            raise AttributeError('The model does not have a "predict" method')

        self._model = model

    def predict(self, data: list[dict]) -> list[PredictionResult]:
        """
        Executes the model's predict method

        :param data:
        :return: model prediction
        """
        if self._model is None:
            raise RuntimeError('Model not loaded')

        df_batch = pd.DataFrame(data)

        predictions = self._model.predict(df_batch)
        prediction_result = []

        for prediction in predictions:
            if self._model_type == 'regressor':
                prediction = float(prediction)

            elif self._model_type == 'classifier':
                prediction = str(prediction)

            prediction_result.append(PredictionResult(prediction=prediction))

        return prediction_result
