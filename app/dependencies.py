from typing import Annotated
from fastapi import Depends, UploadFile
from functools import lru_cache
from app.config import Settings
from app.tasks import celery_app
from celery import Celery
import csv
import io
from redis.exceptions import ConnectionError as RedisConnectionError
from celery.exceptions import OperationalError


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]


def get_queue_length() -> int:
    try:
        with celery_app.connection_or_acquire() as conn:
            channel = conn.default_channel

            if channel is None:
                channel = conn.channel()

            return channel.client.llen('celery')

    except (ConnectionError, RedisConnectionError, OperationalError):
        return -1


def get_celery_app() -> Celery:
    return celery_app


def check_satellite_alive() -> bool:
    try:
        return bool(celery_app.control.inspect(timeout=3).ping())
    except (ConnectionError, RedisConnectionError, OperationalError):
        return False


async def validate_csv_file(file: UploadFile) -> bool:
    text_stream = None

    try:

        text_stream = io.TextIOWrapper(
            file.file,
            encoding='utf-8-sig',
            newline=''
        )

        if not file.filename or not file.filename.lower().endswith('.csv'):
            raise ValueError('The data file must have a ".csv" extension')

        reader = csv.DictReader(text_stream)

        if not reader.fieldnames:
            raise ValueError('The data file must not be empty')

        next(reader, None)

        return True

    except (csv.Error, ValueError, UnicodeDecodeError):

        return False

    finally:
        if text_stream is not None:
            text_stream.detach()

        await file.seek(0)


Settings = Annotated[Settings, Depends(get_settings)]
QueueLength = Annotated[int, Depends(get_queue_length)]
CeleryApp = Annotated[Celery, Depends(get_celery_app)]
SatelliteAlive = Annotated[bool, Depends(check_satellite_alive)]
ValidateCSVFile = Annotated[bool, Depends(validate_csv_file)]
