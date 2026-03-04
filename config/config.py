import logging
from dataclasses import dataclass
from pathlib import Path
import os

from dotenv import find_dotenv, load_dotenv


# Load environment variables from nearest .env and override inherited values.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
_FOUND_DOTENV_PATH = find_dotenv(filename=".env", raise_error_if_not_found=False)
_PROJECT_DOTENV_PATH = PROJECT_ROOT / ".env"
LOADED_DOTENV_PATH = _FOUND_DOTENV_PATH or (str(_PROJECT_DOTENV_PATH) if _PROJECT_DOTENV_PATH.exists() else "")
load_dotenv(LOADED_DOTENV_PATH, override=True)


@dataclass(frozen=True)
class Settings:
    """Centralized application settings loaded from environment variables."""

    ollama_model: str = os.getenv("OLLAMA_MODEL", "llama3")

    db_host: str = os.getenv("DB_HOST", "localhost")
    db_port: int = int(os.getenv("DB_PORT", "5432"))
    db_name: str = os.getenv("DB_NAME", "banking_db")
    db_user: str = os.getenv("DB_USER", "postgres")
    db_password: str = os.getenv("DB_PASSWORD", "postgres")

    query_timeout_ms: int = int(os.getenv("QUERY_TIMEOUT_MS", "10000"))
    default_result_limit: int = int(os.getenv("DEFAULT_RESULT_LIMIT", "100"))

    @property
    def database_url(self) -> str:
        """Build SQLAlchemy PostgreSQL URL from individual DB fields."""
        return (
            f"postgresql+psycopg2://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )


settings = Settings()


def setup_logging() -> None:
    """Configure app-wide logging to both console and logs/app.log."""
    project_root = Path(__file__).resolve().parents[1]
    log_dir = project_root / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    log_file = log_dir / "app.log"

    if logging.getLogger().handlers:
        return

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )

    dotenv_display = LOADED_DOTENV_PATH if LOADED_DOTENV_PATH else "not found"
    logging.getLogger(__name__).info("Loaded .env path: %s", dotenv_display)
    logging.getLogger(__name__).info("Configured Ollama model: %s", settings.ollama_model)


def validate_openai_api_key() -> None:
    """Compatibility check invoked by UI startup; validates local LLM model config."""
    if not settings.ollama_model:
        raise ValueError(
            "OLLAMA_MODEL is missing. Create a .env file in the project root "
            "and set OLLAMA_MODEL=llama3."
        )
