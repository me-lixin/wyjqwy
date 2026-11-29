from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_port: int = 8089
    app_timezone: str = "Asia/Shanghai"

    db_host: str = "localhost"
    db_port: int = 3306
    db_user: str = "root"
    db_password: str = "11111111"
    db_name: str = "wyjqwy"

    jwt_secret: str = "ReplaceThisWithAtLeast32ByteSecretKeyForHS256"
    jwt_access_expire_seconds: int = 720000
    jwt_refresh_expire_seconds: int = 2592000

    ai_provider: str = "bailian"

    bailian_api_key: str = ""
    bailian_base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    bailian_model: str = "qwen-plus-2025-07-28"
    bailian_temperature: float = 0.1

    zhipu_api_key: str = ""
    zhipu_base_url: str = "https://open.bigmodel.cn/api/paas/v4"
    zhipu_model: str = "GLM-4-FlashX-250414"
    zhipu_asr_model: str = "glm-asr-2512"

    google_api_key: str = ""
    google_base_url: str = "https://generativelanguage.googleapis.com"
    google_model: str = "gemini-2.0-flash"

    @property
    def database_url(self) -> str:
        return (
            f"mysql+pymysql://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}?charset=utf8mb4"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
