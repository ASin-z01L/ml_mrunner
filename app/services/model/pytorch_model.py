from typing import Any
import pandas as pd
import torch
import zipfile
from app.core.contracts.model import BaseModel
from app.core.schemas.io import ModelMetadata
import io
import warnings


class PytorchModel(BaseModel):
    __slots__ = ()

    def __repr__(self):
        return f'{type(self).__name__}(metadata={self._metadata!r})'

    @staticmethod
    def _is_pt2_model(buffer: io.BytesIO) -> bool:
        is_pt2 = False

        if zipfile.is_zipfile(buffer):
            buffer.seek(0)

            with zipfile.ZipFile(buffer, 'r') as zf:
                is_pt2 = any(
                    name == 'archive_format' or name.endswith('/archive_format')
                    for name in zf.namelist()
                )

        buffer.seek(0)

        return is_pt2

    @staticmethod
    def _deserialize(raw_bytes: bytes, metadata: ModelMetadata) -> Any:
        import torch

        try:
            raw_device = metadata.extra.get('map_location', '').lower().strip()

            if not raw_device:
                raise ValueError('Missing "map_location" parameter')

            device = torch.device(raw_device)

            if device.type not in ('cpu', 'cuda'):
                raise ValueError(
                    f'Unsupported map_location: {raw_device!r} for model {metadata.source!r}. '
                    f'Use "cpu" or "cuda[:N]"'
                )

            if device.type == 'cuda' and not torch.cuda.is_available():
                raise RuntimeError('CUDA is not available on this host')

            buffer = io.BytesIO(raw_bytes)
            is_pt2 = PytorchModel._is_pt2_model(buffer)

            if is_pt2:
                ep = torch.export.load(buffer)
                model = ep.module().to(device)

            else:
                with warnings.catch_warnings(record=False):
                    warnings.filterwarnings('ignore', category=FutureWarning)
                    warnings.filterwarnings('ignore', category=DeprecationWarning)

                    model = torch.jit.load(buffer, map_location=device)

                model.eval()

        except (ValueError, EOFError, RuntimeError, OSError) as e:
            raise ValueError(
                f'Error deserialize model {metadata.source!r}'
            ) from e

        return model

    def predict(self, data: list[dict]) -> tuple[Any, ...]:
        if not data:
            return tuple()

        try:
            df_batch = pd.DataFrame(data)
            tensor_input = torch.from_numpy(df_batch.to_numpy(dtype='float32')).to(
                self.metadata.extra['map_location'].lower()
            )

            if torch.isnan(tensor_input).any() or torch.isinf(tensor_input).any():
                raise ValueError("The input data contains NaN or infinite values")

            with torch.no_grad():
                predictions = self._model(tensor_input)

            # if (N, 1)
            if predictions.ndim == 2 and predictions.shape[1] == 1:
                predictions = predictions.squeeze(1)

            result = predictions.detach().cpu().tolist()

            # if scalar
            if not isinstance(result, list):
                result = [result]

        except (ValueError, TypeError, AssertionError, RuntimeError) as e:
            raise ValueError(
                f'Error during inference model {self._metadata.source!r}'
            ) from e

        return tuple(result)
