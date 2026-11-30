"""Application configuration loaded from environment variables and .env."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    aws_region: str
    bedrock_model_id: str
    dynamodb_table_name: str
    user_id: str
    data_source: str
    sample_data_path: Path
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen2.5:3b"
    ollama_timeout_seconds: float = 60.0
    reasoning_provider: str = "ollama"
    redis_url: str = "redis://127.0.0.1:6379/0"
    redis_session_ttl_seconds: int = 1800


def load_settings() -> Settings:
    """Read and validate settings used by the application."""
    data_source = os.getenv("DATA_SOURCE", "csv").strip().lower()
    if data_source not in {"csv", "dynamodb"}:
        raise ValueError("DATA_SOURCE must be either 'csv' or 'dynamodb'.")

    sample_path = Path(os.getenv("SAMPLE_DATA_PATH", "data/sample_transactions_onis.csv"))
    if not sample_path.is_absolute():
        sample_path = PROJECT_ROOT / sample_path
    redis_url = os.getenv("REDIS_URL", "redis://127.0.0.1:6379/0").strip()
    redis_session_ttl_seconds = int(os.getenv("REDIS_SESSION_TTL_SECONDS", "1800"))
    if not redis_url:
        raise ValueError("REDIS_URL must not be empty.")
    if redis_session_ttl_seconds <= 0:
        raise ValueError("REDIS_SESSION_TTL_SECONDS must be positive.")

    return Settings(
        aws_region=os.getenv("AWS_REGION", "ap-southeast-1"),
        bedrock_model_id=os.getenv("BEDROCK_MODEL_ID", "").strip(),
        dynamodb_table_name=os.getenv("DYNAMODB_TABLE_NAME", "").strip(),
        user_id=os.getenv("USER_ID", "").strip(),
        data_source=data_source,
        sample_data_path=sample_path,
        ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").strip(),
        ollama_model=os.getenv("OLLAMA_MODEL", "qwen2.5:3b").strip(),
        ollama_timeout_seconds=float(os.getenv("OLLAMA_TIMEOUT_SECONDS", "60").strip()),
        reasoning_provider=os.getenv("REASONING_PROVIDER", "ollama").strip().lower(),
        redis_url=redis_url,
        redis_session_ttl_seconds=redis_session_ttl_seconds,
    )
