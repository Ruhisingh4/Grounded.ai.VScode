# src/grounded/config.py

import os
from pydantic import BaseSettings

class Settings(BaseSettings):
    database_url: str
    chroma_db_path: str
    ollama_model: str
    jurisdiction: str = "US"  # Default jurisdiction
    max_quote_length: int = 25  # Default max quote length
    overlap_limit: float = 0.3  # Default overlap limit

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

settings = Settings()