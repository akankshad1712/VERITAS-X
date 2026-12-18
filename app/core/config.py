from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "VERITAS X"
    environment: str = "development"
    database_url: str = "sqlite:///./veritas_x.db"
    api_key: str = "local-development-key"
    high_value_threshold: float = 50000.0
    min_ml_records: int = 8

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
