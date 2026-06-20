from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "xiaosu-api"
    api_host: str = "127.0.0.1"
    api_port: int = 8020
    log_level: str = "INFO"
    log_dir: str = "./logs"
    cors_origins: str = "http://127.0.0.1:3020,http://localhost:3020"
    agent_planner: str = "mock"

    llm_provider: str = "mock"
    llm_api_key: str = Field(default="")
    llm_base_url: str = Field(default="")
    llm_model: str = Field(default="")
    llm_timeout_seconds: int = 30

    database_url: str = "sqlite:///./data/xiaosu.db"
    vectorstore_dir: str = "./data/vectorstore"
    upload_dir: str = "./data/uploads"

    im_provider: str = "dingtalk"
    im_app_key: str = ""
    im_app_secret: str = ""
    im_webhook_token: str = ""
    feishu_app_id: str = ""
    feishu_app_secret: str = ""
    feishu_verification_token: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
