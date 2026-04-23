from pydantic import Field
from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    model_config = {"env_file": ".env", "case_sensitive": False}

    # LLM Anthropic
    anthropic_api_key: str = Field(default="")
    anthropic_model: str = Field(default="claude-sonnet-4-6")

    # Database
    database_url: str = Field(default="sqlite+aiosqlite:///./monitoring.db")

    # API
    api_host: str = Field(default="0.0.0.0")
    api_port: int = Field(default=8000)
    api_reload: bool = Field(default=True)

    # Monitoring
    scripts_dir: Path = Field(default=Path("./scripts"))
    poll_interval_seconds: int = Field(default=30)
    health_history_limit: int = Field(default=100)

    # MCP
    mcp_server_url: str = Field(default="http://localhost:8001")
    mcp_timeout_seconds: int = Field(default=10)

    # Logging
    log_level: str = Field(default="INFO")
    log_format: str = Field(default="json")


settings = Settings()
