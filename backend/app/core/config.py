from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "ExaCC Migration Governance API"
    app_version: str = "1.0.0"
    log_level: str = "INFO"

    excel_1_path: Path = Field(default=Path("../data/exacc_governance.xlsx"))
    excel_2_path: Path = Field(default=Path("../data/exacc_inventory.xlsx"))
    snapshot_dir: Path = Field(default=Path("/tmp/exacc_gov_snapshots"))

    cors_allow_origins: str = "http://localhost:5173,http://localhost:8080"
    admin_api_key: str = "dev-local-key"
    max_upload_mb: int = 25

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_allow_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
