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
    log_nivel: str = "INFO"
    # Preços em US$ por milhão de tokens, para o custo estimado nos logs (T128). Vazio = sem custo.
    preco_llm_entrada_usd_milhao: float | None = None
    preco_llm_saida_usd_milhao: float | None = None
    preco_embedding_usd_milhao: float | None = None
    # Limite de requisições por IP (T126)
    limite_ativo: bool = True
    ip_header: str = ""  # cabeçalho com o IP real, definido pela borda; vazio = IP da conexão
    limite_chat_min: int = 10
    limite_chat_dia: int = 50
    limite_login_5min: int = 10
    limite_exportar_min: int = 10
    limite_geral_min: int = 300


settings = Settings()
