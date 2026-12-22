"""Configuração da IA por variáveis de ambiente (T079, T085)."""

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class AISettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    llm_provider: str = "gemini"
    llm_api_key: SecretStr = SecretStr("")
    llm_model: str = "gemini-3.5-flash-lite"
    llm_timeout_s: float = 20
    llm_max_output_tokens: int = 2048
    llm_temperature: float = 0.0  # respostas repetíveis; o modelo pode variar mesmo assim
    # Teto diário (ADR-002: o chat é público). Contado por processo da API.
    llm_max_chamadas_dia: int = 200
    llm_max_tokens_dia: int = 300_000

    embed_model: str = "@cf/google/embeddinggemma-2"
    embed_dim: int = 768
    cloudflare_account_id: str = ""
    cloudflare_api_token: SecretStr = SecretStr("")

    readonly_database_url: str = ""
    chat_max_linhas: int = 100
    chat_timeout_ms: int = 5000


ai_settings = AISettings()
