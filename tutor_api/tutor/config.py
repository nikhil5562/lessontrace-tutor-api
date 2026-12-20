from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://tutor:tutor@localhost:5432/tutor"
    course_content_dir: Path = REPO_ROOT / "course_content" / "python-fundamentals-v2"
    course_catalog_file: Path = REPO_ROOT / "course_content" / "catalog.json"
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    model_cache_dir: Path | None = None
    # The BGE models are trained to have this in front of a question, but not in front of a passage.
    embedding_query_prefix: str = "Represent this sentence for searching relevant passages: "
    meta_api_key: SecretStr | None = None
    meta_model: str = "muse-spark-1.3"
    meta_max_completion_tokens: int = 4_000
    langfuse_public_key: str | None = None
    langfuse_secret_key: SecretStr | None = None
    langfuse_host: str = "http://localhost:3000"
    wasi_python_dir: Path = Path(__file__).resolve().parents[1] / ".wasi" / "python-3.15.2"
    sandbox_warmup: bool = True
    sandbox_timeout_s: float = 5.0
    rate_limit_per_minute: int = 10
    daily_token_budget: int = 60_000
    answer_token_reservation: int = 6_000
    tutor_token_reservation: int = 12_000


@lru_cache
def get_settings() -> Settings:
    return Settings()
