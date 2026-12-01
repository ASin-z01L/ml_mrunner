from typing import Annotated
from fastapi import Depends
from functools import lru_cache
from app.config import Settings
from app.tasks import celery_app
from celery import Celery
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


Settings = Annotated[Settings, Depends(get_settings)]
QueueLength = Annotated[int, Depends(get_queue_length)]
CeleryApp = Annotated[Celery, Depends(get_celery_app)]
SatelliteAlive = Annotated[bool, Depends(check_satellite_alive)]
