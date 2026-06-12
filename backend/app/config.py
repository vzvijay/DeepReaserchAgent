from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / "backend" / ".env"), extra="ignore"
    )

    openrouter_api_key: str
    model_strong: str = "anthropic/claude-3.5-sonnet"
    model_fast: str = "openai/gpt-4o-mini"
    tavily_api_key: str
    max_iterations: int = 2
    run_time_budget_seconds: int = 180
    data_dir: Path = BASE_DIR / "backend" / "data"

    @property
    def wiki_dir(self) -> Path:
        return self.data_dir / "wiki"

    @property
    def raw_dir(self) -> Path:
        return self.data_dir / "raw"

    @property
    def reports_dir(self) -> Path:
        return self.data_dir / "reports"

    @property
    def runs_dir(self) -> Path:
        return self.data_dir / "runs"

    @property
    def index_path(self) -> Path:
        return self.data_dir / "index.md"

    @property
    def log_path(self) -> Path:
        return self.data_dir / "log.md"


settings = Settings()
