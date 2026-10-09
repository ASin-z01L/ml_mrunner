from pydantic import BaseModel, model_validator


class PredictionResult(BaseModel):
    label: str | None = None
    value: float | None = None
    probability: float | None = None

    @model_validator(mode="after")
    def check_not_empty(self):
        if self.label is None and self.value is None:
            raise ValueError('Either "label" or "value" must be provided')

        return self
