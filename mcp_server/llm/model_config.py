"""Model configuration for multi-model LLM framework."""

from typing import Dict, Any
from dataclasses import dataclass
import os

@dataclass
class ModelConfig:
    """Configuration for an LLM model."""
    provider: str  # "ollama", "openai", "anthropic"
    model_name: str
    temperature: float = 0.1
    max_tokens: int = 2000
    timeout: float = 600.0
    cost_per_1k_tokens: float = 0.0  # For local models
    
    # Model-specific parameters
    context_window: int = 8192
    supports_streaming: bool = True

# Local Ollama models (free)
MODEL_CONFIGS: Dict[str, ModelConfig] = {
    "llama3.2-1b": ModelConfig(
        provider="ollama",
        model_name="llama3.2:1b",
        context_window=8192,
        cost_per_1k_tokens=0.0,
        temperature=0.1,
        max_tokens=2000,
        timeout=60.0  # Faster timeout for smaller model
    ),
    "llama3": ModelConfig(
        provider="ollama",
        model_name="llama3:latest",
        context_window=8192,
        cost_per_1k_tokens=0.0
    ),
    "gpt-oss": ModelConfig(
        provider="ollama",
        model_name="gpt-oss:20b",
        context_window=8192,
        cost_per_1k_tokens=0.0
    ),
    "gemma3": ModelConfig(
        provider="ollama",
        model_name="gemma3:27b", 
        context_window=8192,
        cost_per_1k_tokens=0.0
    ),
    "risk-analyst": ModelConfig( # Fine-tuned specialized model
        provider="transformers",
        model_name="risk-analyst",
        context_window=4096,
        temperature=0.1
    ),
    "llama3.2-vision": ModelConfig(
        provider="ollama",
        model_name="llama3.2-vision:latest",
        context_window=128000,
        temperature=0.0,
        timeout=30.0
    ),
    
    # Cloud models (optional - require API keys)
    "gpt-4": ModelConfig(
        provider="openai",
        model_name="gpt-4-turbo-preview",
        context_window=128000,
        cost_per_1k_tokens=0.03
    ),
    "claude-3.5": ModelConfig(
        provider="anthropic",
        model_name="claude-3-5-sonnet-20241022",
        context_window=200000,
        cost_per_1k_tokens=0.015
    ),
}

# Default model selection with fallback chain
# Priority: Fine-tuned model > Fast model > Standard model
DEFAULT_MODEL = os.getenv("DEFAULT_MODEL", "llama3.2-1b")  # Fast by default for <30s response
FALLBACK_CHAIN = ["llama3.2-1b", "risk-analyst", "llama3"]  # Try fast first, then fine-tuned
ENSEMBLE_MODELS = [DEFAULT_MODEL]  # Can add more for consensus voting
