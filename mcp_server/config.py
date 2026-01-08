from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Database
    database_url: str = "sqlite:///./mcp.db"

    # Vector Store (Chroma)
    chroma_path: str = "./data/indices/chroma"
    chroma_collection: str = "sec_chunks"

    # Data Directories
    data_raw_dir: str = "./data/raw"
    data_parsed_dir: str = "./data/parsed"
    output_dir: str = "./outputs"
    
    # MCP Server
    mcp_host: str = "127.0.0.1"
    mcp_port: int = 8000
    
    # LLM Configuration
    openai_api_key: str = ""
    llm_model: str = "gpt-4"
    llm_temperature: float = 0.1
    
    # Ollama (Local LLM)
    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "risk-analyst"
    
    # Multi-Model Ensemble
    use_ensemble: bool = False  # Enable multi-model consensus voting
    ensemble_models: List[str] = ["risk-analyst"]  # Models for ensemble
    
    # Risk Analysis
    default_chunk_size: int = 2000
    default_chunk_overlap: int = 200
    rag_top_k: int = 8
    
    # Quality Gate Thresholds
    min_evidence_count: int = 2
    confidence_penalty: float = 0.5  # Reduce confidence by 50% if evidence is weak

    # Access Control
    default_role: str = "analyst"

settings = Settings()
