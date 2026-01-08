"""Unified LLM provider interface for multi-model support."""

import httpx
import json
import time
import os
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
from datetime import datetime

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel

from .model_config import MODEL_CONFIGS, ModelConfig

# Cache for loaded transformer models to avoid re-loading on every request
_LOADED_TRANSFORMERS = {}


@dataclass
class LLMResponse:
    """Standardized LLM response."""
    content: str
    model: str
    provider: str
    latency_ms: float
    tokens_used: int = 0
    cost: float = 0.0
    cached: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)


class LLMProvider(ABC):
    """Abstract base class for LLM providers."""
    
    def __init__(self, config: ModelConfig):
        self.config = config
        self.cache: Dict[str, LLMResponse] = {}
        
    @abstractmethod
    async def generate(
        self,
        prompt: str,
        system_prompt: str = "",
        images: Optional[List[str]] = None, # Base64 encoded images
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> LLMResponse:
        """Generate completion from the model."""
        pass
    
    def _get_cache_key(self, prompt: str, system_prompt: str, temperature: float) -> str:
        """Generate cache key for response caching."""
        content = f"{system_prompt}|{prompt}|{temperature}"
        return str(hash(content))
    
    def _get_from_cache(self, key: str) -> Optional[LLMResponse]:
        """Retrieve cached response if available."""
        return self.cache.get(key)
    
    def _add_to_cache(self, key: str, response: LLMResponse):
        """Add response to cache."""
        response.cached = False  # Mark original as not cached
        self.cache[key] = response


class OllamaProvider(LLMProvider):
    """Provider for local Ollama models."""
    
    def __init__(self, config: ModelConfig, base_url: str = "http://localhost:11434"):
        super().__init__(config)
        self.base_url = base_url
        
    async def generate(
        self,
        prompt: str,
        system_prompt: str = "",
        images: Optional[List[str]] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> LLMResponse:
        """Generate completion using Ollama API."""
        temp = temperature if temperature is not None else self.config.temperature
        
        # Check cache
        cache_key = self._get_cache_key(prompt + str(images or ""), system_prompt, temp)
        cached_response = self._get_from_cache(cache_key)
        
        if cached_response:
            # ... (cached response handling)
            return cached_response
        
        start_time = time.time()
        
        try:
            payload = {
                "model": self.config.model_name,
                "prompt": prompt,
                "system": system_prompt,
                "stream": False,
                "images": images, # Send multi-modal data
                "options": {
                    "temperature": temp,
                    "num_predict": max_tokens or self.config.max_tokens
                }
            }
            
            async with httpx.AsyncClient(timeout=self.config.timeout) as client:
                response = await client.post(
                    f"{self.base_url}/api/generate",
                    json=payload
                )
                response.raise_for_status()
                data = response.json()
            
            latency_ms = (time.time() - start_time) * 1000
            content = data.get("response", "").strip()
            
            # JSON Repair / Cleaning Logic
            if "```json" in content:
                content = content.split("```json")[-1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[-1].split("```")[0].strip()
            
            # Fallback: if it's supposed to be JSON but has junk around it
            if content.startswith("{") or "{" in content:
                try:
                    start_idx = content.find("{")
                    end_idx = content.rfind("}")
                    if start_idx != -1 and end_idx != -1:
                        target_json = content[start_idx:end_idx+1]
                        json.loads(target_json) # Test it
                        content = target_json # It's valid JSON!
                except:
                    pass
            
            llm_response = LLMResponse(
                content=content,
                model=self.config.model_name,
                provider="ollama",
                latency_ms=latency_ms,
                tokens_used=0,
                cost=0.0,
                metadata={
                    "total_duration": data.get("total_duration"),
                    "load_duration": data.get("load_duration"),
                    "eval_count": data.get("eval_count")
                }
            )
            
            # Cache the response
            self._add_to_cache(cache_key, llm_response)
            
            return llm_response
            
        except Exception as e:
            raise Exception(f"Ollama generation failed for {self.config.model_name}: {str(e)}")


class TransformersProvider(LLMProvider):
    """Provider for direct model loading via HuggingFace Transformers."""
    
    def __init__(self, config: ModelConfig, model_path: str = None):
        super().__init__(config)
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        default_path = os.path.join(project_root, "finetune", "exports", "risk_lora_stable")
        self.model_path = model_path or os.getenv("FINETUNED_MODEL_PATH", default_path)
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        
    def _load_model(self):
        """Lazy load the transformer model."""
        if self.config.model_name in _LOADED_TRANSFORMERS:
            return _LOADED_TRANSFORMERS[self.config.model_name]
            
        print(f"📡 Loading Transformer Model: {self.config.model_name} from {self.model_path}...")
        
        # We assume Llama-3.2-1B-Instruct is the base (as used in training)
        base_model_id = "unsloth/Llama-3.2-1B-instruct-bnb-4bit"
        
        tokenizer = AutoTokenizer.from_pretrained(base_model_id)
        model = AutoModelForCausalLM.from_pretrained(
            base_model_id,
            device_map="auto",
            trust_remote_code=True
        )
        # Load LoRA adapter
        model = PeftModel.from_pretrained(model, self.model_path)
        
        _LOADED_TRANSFORMERS[self.config.model_name] = (model, tokenizer)
        return model, tokenizer

    async def generate(
        self,
        prompt: str,
        system_prompt: str = "",
        images: Optional[List[str]] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> LLMResponse:
        """Generate using the direct transformers library."""
        start_time = time.time()
        model, tokenizer = self._load_model()
        
        # Apply Alpaca format used in training
        formatted_prompt = f"### Instruction:\n{system_prompt}\n\n### Input:\n{prompt}\n\n### Response:\n"
        
        inputs = tokenizer(formatted_prompt, return_tensors="pt").to(self.device)
        
        with torch.no_grad():
            outputs = model.generate(
                **inputs,
                max_new_tokens=max_tokens or self.config.max_tokens or 512,
                temperature=temperature or self.config.temperature or 0.1,
                do_sample=True if (temperature or self.config.temperature or 0.1) > 0 else False,
                pad_token_id=tokenizer.eos_token_id
            )
        
        decoded = tokenizer.decode(outputs[0], skip_special_tokens=True)
        # Extract everything after "### Response:\n"
        if "### Response:" in decoded:
            content = decoded.split("### Response:")[-1].strip()
        else:
            content = decoded.strip()
            
        latency_ms = (time.time() - start_time) * 1000
        
        return LLMResponse(
            content=content,
            model=self.config.model_name,
            provider="transformers",
            latency_ms=latency_ms
        )


class MultiModelProvider:
    """Provider that manages multiple models with fallback and consensus."""
    
    def __init__(self, model_names: List[str], base_url: str = "http://localhost:11434"):
        self.providers: List[LLMProvider] = []
        
        for name in model_names:
            if name not in MODEL_CONFIGS:
                print(f"Warning: Model {name} not found in configs, skipping")
                continue
                
            config = MODEL_CONFIGS[name]
            if config.provider == "ollama":
                self.providers.append(OllamaProvider(config, base_url))
            # Add other providers (OpenAI, Anthropic) here if needed
        
        if not self.providers:
            raise ValueError("No valid providers configured")
    
    async def generate_with_fallback(
        self,
        prompt: str,
        system_prompt: str = "",
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> LLMResponse:
        """Generate with automatic fallback to next model on failure."""
        last_error = None
        
        for provider in self.providers:
            try:
                return await provider.generate(prompt, system_prompt, temperature, max_tokens)
            except Exception as e:
                last_error = e
                print(f"Provider {provider.config.model_name} failed: {str(e)}, trying next...")
                continue
        
        raise Exception(f"All providers failed. Last error: {str(last_error)}")
    
    async def generate_ensemble(
        self,
        prompt: str,
        system_prompt: str = "",
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> Dict[str, Any]:
        """Generate from all models and return consensus."""
        responses = []
        errors = []
        
        for provider in self.providers:
            try:
                response = await provider.generate(prompt, system_prompt, temperature, max_tokens)
                responses.append({
                    "model": response.model,
                    "content": response.content,
                    "latency_ms": response.latency_ms,
                    "cached": response.cached
                })
            except Exception as e:
                errors.append({
                    "model": provider.config.model_name,
                    "error": str(e)
                })
        
        if not responses:
            raise Exception(f"All models failed: {errors}")
        
        return {
            "responses": responses,
            "errors": errors,
            "model_count": len(responses),
            "total_latency_ms": sum(r["latency_ms"] for r in responses)
        }


def get_provider(model_name: str, **kwargs) -> LLMProvider:
    """Factory function to get appropriate provider for a model."""
    if model_name not in MODEL_CONFIGS:
        raise ValueError(f"Unknown model: {model_name}")
    
    config = MODEL_CONFIGS[model_name]
    
    if config.provider == "ollama":
        return OllamaProvider(config, kwargs.get("base_url", "http://localhost:11434"))
    elif config.provider == "transformers":
        return TransformersProvider(config)
    else:
        raise ValueError(f"Provider {config.provider} not yet implemented")
