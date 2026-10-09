from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path


class Settings(BaseSettings):
    _app_dir: Path = Path(__file__).resolve().parent
    _base_dir: Path = _app_dir.parent

    model_path: str = ''
    queue_length: int = 0
    log_level: str = ''

    model_config = SettingsConfigDict(
        env_file=_base_dir / '.env',
        env_file_encoding='utf-8',
    )


settings = Settings()
