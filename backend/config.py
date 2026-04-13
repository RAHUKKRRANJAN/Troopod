from functools import lru_cache
from typing import List
import json

from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

load_dotenv()


class Settings(BaseSettings):
    OPENAI_API_KEY: str = ""
    GROQ_API_KEY: str = ""
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    OPENAI_MODEL: str = "gpt-4o"
    MAX_IMAGE_SIZE_MB: int = 10
    SCRAPE_TIMEOUT_SECONDS: int = 15
    MAX_RETRIES: int = 3
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000"
    UPLOAD_DIR: str = "./uploads"
    CACHE_TTL_SECONDS: int = 300
    ENVIRONMENT: str = "development"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    @property
    def cors_origins_list(self) -> List[str]:
        value = self.CORS_ORIGINS.strip()
        if not value:
            return ["http://localhost:5173", "http://localhost:3000"]
        if value.startswith("["):
            try:
                parsed = json.loads(value)
                if isinstance(parsed, list):
                    return [str(item).strip() for item in parsed if str(item).strip()]
            except json.JSONDecodeError:
                pass
        return [item.strip() for item in value.split(",") if item.strip()]

    @property
    def llm_api_key(self) -> str:
        openai_key = self.OPENAI_API_KEY.strip()
        groq_key = self.GROQ_API_KEY.strip()

        openai_placeholder = {
            "your_openai_api_key_here",
            "",
        }
        groq_placeholder = {
            "your_groq_api_key_here",
            "",
        }

        if openai_key and openai_key not in openai_placeholder:
            return openai_key
        if groq_key and groq_key not in groq_placeholder:
            return groq_key
        return ""

    @property
    def using_groq(self) -> bool:
        return "api.groq.com" in self.OPENAI_BASE_URL.lower()


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
