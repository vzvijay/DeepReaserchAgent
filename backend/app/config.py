from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    openrouter_api_key: str = ""
    model_strong: str = "anthropic/claude-3.5-sonnet"
    model_fast: str = "openai/gpt-4o-mini"
    tavily_api_key: str = ""
    max_iterations: int = 2
    run_time_budget_seconds: int = 180
    data_dir: str = "data"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    @property
    def wiki_dir(self) -> Path:
        return Path(self.data_dir) / "wiki"

    @property
    def raw_dir(self) -> Path:
        return Path(self.data_dir) / "raw"

    @property
    def reports_dir(self) -> Path:
        return Path(self.data_dir) / "reports"

    @property
    def runs_dir(self) -> Path:
        return Path(self.data_dir) / "runs"

    @property
    def index_path(self) -> Path:
        return Path(self.data_dir) / "index.json"

    @property
    def log_path(self) -> Path:
        return Path(self.data_dir) / "app.log"


settings = Settings()
