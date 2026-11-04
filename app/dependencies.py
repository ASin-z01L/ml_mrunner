from typing import Annotated
from fastapi import Depends
from functools import lru_cache
from app.config import Settings
from app.tasks import celery_app
import logging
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
        logging.critical('The service is temporarily unavailable')
        return -1


Settings = Annotated[Settings, Depends(get_settings)]
QueueLength = Annotated[int, Depends(get_queue_length)]
