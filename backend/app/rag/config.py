"""Parâmetros do RAG por variável de ambiente."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class RagSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    rag_upload_max_mb: int = 60  # o PDF do TCU tem ~46 MB
    rag_chunk_chars: int = 1200
    rag_chunk_overlap: int = 150
    rag_top_k: int = 8
    # Distância de cosseno (0 = igual, 1 = ortogonal). Acima disso não há evidência.
    rag_max_distancia: float = 0.40
    rag_contexto_chars: int = 10000
    # Indexação parada em INDEXANDO por mais que isso pode ser reprocessada.
    rag_indexacao_expira_min: int = 15


rag_settings = RagSettings()
