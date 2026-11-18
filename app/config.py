from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path


class Settings(BaseSettings):
    _app_dir: Path = Path(__file__).resolve().parent
    _base_dir: Path = _app_dir.parent

    base_dir: Path = _base_dir
    data_in_dir: Path = _base_dir / 'data' / 'in'
    data_out_dir: Path = _base_dir / 'data' / 'out'
    models_dir: Path = _base_dir / 'models'
    model_file: str
    queue_length: int
    batch: int
    log_level: str
    problem_type: str  # regressor | classifier
    redis_broker: str = 'redis://redis:6379/0'
    result_ttl: int  # sec
    celery_pool_type: str  # prefork | single | threads

    model_config = SettingsConfigDict(
        env_file=_base_dir / '.env',
        env_file_encoding='utf-8',
    )


settings = Settings()  # type: ignore[call-arg]
