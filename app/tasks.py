from pathlib import Path
from celery import Celery
from celery.signals import worker_init, worker_process_init
import threading
from app.config import settings as conf
from app.utils import csv_io as io
from app.core.contracts.model import BaseModel
from app.services.model.model_manager import ModelManager

celery_app = Celery(
    'app.tasks',
    broker=conf.redis_broker,
    backend=conf.redis_broker,
)

celery_app.conf.update(
    result_expires=conf.result_ttl,
    worker_prefetch_multiplier=1,
)

_ml_model: BaseModel | None = None
_with_lock = threading.Lock()


def _bootstrap_model(**kwargs) -> None:
    global _ml_model

    if _ml_model is None:
        _ml_model = ModelManager.get_object(conf.model_path, conf.problem_type)

        with open(conf.model_path, 'rb') as f:
            model_byte = f.read()

        _ml_model.load(model_byte)


if conf.celery_pool_type in ('prefork', 'single'):
    worker_process_init.connect(_bootstrap_model)

elif conf.celery_pool_type == 'threads':
    worker_init.connect(_bootstrap_model)


@celery_app.task(name='tasks.predict_task')
def predict_task(task_id: str, file_data_path: str, **kwargs) -> None:
    if _ml_model is None:
        raise ValueError(f'The model {conf.model_path!r} is not loaded')

    result_file_name = f'{task_id}.csv'
    result_file_path = (Path(conf.base_dir) / 'data' / 'out' / result_file_name).as_posix()

    for batch in io.read_batches(file_data_path):
        with _with_lock:
            res = _ml_model.predict(batch)

        io.write_batches(res, result_file_path)
