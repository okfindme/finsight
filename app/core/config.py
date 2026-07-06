from pydantic_settings import BaseSettings , SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8')

    OPENAI_API_KEY : str 
    MODEL_NAME : str = "gpt-4o-mini"
    tavily_api_key: str
    DATABASE_URL: str = "sqlite+aiosqlite:///./finsight.db"
    ALLOWED_ORIGINS: list[str] = ["*"]
    ANALYSIS_TIMEOUT: int = 120
    UPLOAD_DIR: str = "data/uploads"

settings = Settings()