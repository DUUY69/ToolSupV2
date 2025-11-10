from dataclasses import dataclass
from typing import Dict, Any

@dataclass
class ModelConfig:
    # LLM model settings
    llm_model: str = "gpt-4o"
    model_provider: str = "openai"  # "openai", "anthropic", "google", "ollama"
    temperature: float = 0.2
    max_tokens: int = 2048
    num_ctx: int = 8192
    
    # API keys (không cần cho Ollama)
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    google_api_key: str = ""
    
    # Ollama settings (chỉ dùng khi provider = "ollama")
    ollama_base_url: str = "http://localhost:11434"  # URL của Ollama server
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for storage/serialization."""
        return {
            "llm_model": self.llm_model,
            "model_provider": self.model_provider,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "num_ctx": self.num_ctx,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ModelConfig':
        """Create configuration from dictionary."""
        config = cls()
        for key, value in data.items():
            if hasattr(config, key):
                setattr(config, key, value)
        return config

