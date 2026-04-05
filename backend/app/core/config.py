from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

class Settings(BaseSettings):
    # Neo4j Settings
    NEO4J_URI: str = "bolt://localhost:7687"
    NEO4J_USERNAME: str = "neo4j"
    NEO4J_PASSWORD: str = "password"

    # Gemini Settings
    GOOGLE_API_KEY: str
    GEMINI_MODEL: str = "gemini-1.5-pro"
    EMBEDDING_MODEL: str = "text-embedding-004"

    # Vector DB (Now in-memory by default)
    VECTOR_DB_URL: str = ":memory:"

    # Optional Repository Token
    GITHUB_TOKEN: Optional[str] = None

    # App Settings
    PROJECT_NAME: str = "GraphRAG code explorer"
    DEBUG: bool = True

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

# Instantiate and export the settings
settings = Settings()
