from datetime import date

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://licita_app:senha@localhost:5433/licita"
    cors_origins: str = "http://localhost:3000"
    data_base: date | None = None  # None = usar a data atual
    alerta_dias: int = 15
    jwt_secret: str = ""
    jwt_expire_minutes: int = 60
    upload_max_mb: int = 10
    sheets_id: str = ""
    sheets_gids: str = ""  # gids das abas, separados por vírgula
    sync_intervalo_s: int = 30  # intervalo mínimo entre sincronizações


settings = Settings()
