from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path


class Settings(BaseSettings):
    _app_dir: Path = Path(__file__).resolve().parent
    _base_dir: Path = _app_dir.parent

    model_path: str
    queue_length: int
    log_level: str
    batch: int
    problem_type: str  # regressor | classifier
    base_dir: str = _base_dir.as_posix()
    redis_broker: str
    result_ttl: int  # sec
    celery_pool_type: str  # prefork | single | threads

    model_config = SettingsConfigDict(
        env_file=_base_dir / '.env',
        env_file_encoding='utf-8',
    )


settings = Settings()  # type: ignore[call-arg]
