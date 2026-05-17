from pydantic_settings import BaseSettings
from pathlib import Path

class Settings(BaseSettings):
    # Project paths
    BASE_DIR: Path = Path(__file__).resolve().parent.parent.parent
    DATA_DIR: Path = BASE_DIR / "data"
    GUIDELINES_DIR: Path = DATA_DIR / "guidelines"
    CHROMA_DB_DIR: Path = BASE_DIR / "chroma_db"
    LOGS_DIR: Path = BASE_DIR / "logs"
    
    # Model configurations
    EMBEDDING_MODEL: str = "BAAI/bge-large-en-v1.5"
    LLM_MODEL: str = "tinyllama:latest"
    LLM_TEMPERATURE: float = 0.3
    LLM_MAX_TOKENS: int = 800
    LLM_TIMEOUT: int = 60
    
    # RAG parameters
    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 200
    RETRIEVAL_K: int = 5
    
    # API settings
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    
    # Ollama settings
    OLLAMA_URL: str = "http://localhost:11434"
    OLLAMA_GENERATE_ENDPOINT: str = "/api/generate"
    
    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"  # This ignores extra fields in .env

settings = Settings()

# Create directories
for dir_path in [settings.LOGS_DIR, settings.CHROMA_DB_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)