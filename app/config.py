from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    log_level: str = "INFO"
    database_url: str = "sqlite:///./youtube_stats.db"
    youtube_api_key: str | None = None
    google_application_credentials: str | None = None
    google_sheets_enabled: bool = False
    capture_window_seconds: int = 60
    poll_interval_seconds: int = 15

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
