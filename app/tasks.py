from celery import Celery
from celery.signals import worker_init, worker_process_init
import threading
import logging
from pathlib import Path
from app.config import settings as conf
import time
from app.utils import csv_io
from app.core.contracts.model import BaseModel
from app.core.schemas.io import ModelMetadata, PredictionResult
from app.services.model.model_manager import ModelManager

celery_app = Celery(
    'app.tasks',
    broker=conf.redis_broker,
    backend=conf.redis_broker,
)

# Set schedule tasks
celery_app.conf.beat_schedule = {
    'clear_old_data_out': {
        'task': 'app.tasks.old_data_clear_task',
        'schedule': 60 * 60,
        'args': (conf.data_out_dir.as_posix(),),
    },
    'clear_old_data_in': {
        'task': 'app.tasks.old_data_clear_task',
        'schedule': 60 * 60,
        'args': (conf.data_in_dir.as_posix(),),
    },
}

celery_app.conf.update(
    result_expires=conf.result_ttl,
    worker_prefetch_multiplier=1,
)

_ml_model: BaseModel | None = None
_with_lock = threading.Lock()


def _bootstrap_model(**kwargs) -> None:
    global _ml_model

    if _ml_model is None:
        model_path = (conf.models_dir / conf.model_file)

        with open(model_path, 'rb') as f:
            raw_bytes = f.read()

        metadata = ModelMetadata(
            source=model_path.name,
            extra={'map_location': conf.map_location}
        )

        _ml_model = ModelManager.get_instance(raw_bytes, metadata)


# Set signals
if conf.celery_pool_type in ('prefork', 'single'):
    worker_process_init.connect(_bootstrap_model)

elif conf.celery_pool_type == 'threads':
    worker_init.connect(_bootstrap_model)


# Tasks
@celery_app.task(name='app.tasks.predict_task')
def predict_task(task_id: str, file_in_path: str, **kwargs) -> None:
    """
    Executes model inference

    :param task_id: str
    :param file_in_path: str
    :param kwargs: dict
    :return: None
    """
    if _ml_model is None:
        raise ValueError(f'The model {conf.model_file!r} is not loaded')

    file_name = f'{task_id}.csv'
    file_out_path = (conf.data_out_dir / file_name).as_posix()
    first_batch = True

    for batch in csv_io.read_batches(file_in_path):
        with _with_lock:
            raw_result = _ml_model.predict(batch)

        df = PredictionResult(raw_result=raw_result).to_dataframe()

        df.to_csv(file_out_path, mode='w' if first_batch else 'a', index=False, header=False)

        first_batch = False


@celery_app.task(name='app.tasks.old_data_clear_task')
def old_data_clear_task(dir_for_clear: str) -> None:
    """
    Removes expired TTL data files on a schedule

    :param dir_for_clear: str
    :return: None
    """
    now = time.time()

    for file in Path(dir_for_clear).iterdir():
        try:
            if file.is_dir() or file.name == '.gitkeep':
                continue

            file_age = now - file.stat().st_mtime

            if file_age > conf.result_ttl:
                file.unlink()

        except OSError as e:
            logging.warning(f'Failed to process {file.name}: {str(e)}')
