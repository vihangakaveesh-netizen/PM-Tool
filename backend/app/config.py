from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "pm-tool"
    mongodb_uri: str = "mongodb://127.0.0.1:27017"
    mongodb_db: str = "pm_tool"
    jwt_secret: str = "change-this-to-a-long-random-secret"
    jwt_expire_minutes: int = 60 * 24 * 7
    jwt_algorithm: str = "HS256"
    cors_origins: str = "http://localhost:5173"
    cookie_secure: bool = False
    cookie_name: str = "access_token"
    first_admin_email: str = "admin@pm-tool.local"
    first_admin_password: str = "changeme"
    first_admin_name: str = "Project Admin"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
