from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "GHOSTMESSAGE"
    app_version: str = "1.0.0"
    database_url: str = "sqlite:///./ghostmessage.db"
    max_upload_bytes: int = 25 * 1024 * 1024
    max_message_bytes: int = 2 * 1024 * 1024
    max_image_pixels: int = 40_000_000
    max_password_chars: int = 1024
    rate_limit_requests: int = 30
    rate_limit_window_seconds: int = 60
    argon2_time_cost: int = 3
    argon2_memory_cost: int = 65536
    argon2_parallelism: int = 4
    cors_origins: str = "http://localhost:5173"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()