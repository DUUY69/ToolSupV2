"""
Multi-Model Support - Hỗ trợ nhiều AI providers
Dựa trên ScholarLens multi_model.py
Hỗ trợ: OpenAI, Anthropic, Google, Ollama (local)
"""
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_google_genai import ChatGoogleGenerativeAI
from typing import List, Optional
from abc import ABC, abstractmethod
from config import ModelConfig

# Import Ollama (optional - chỉ import nếu có)
try:
    from langchain_ollama import ChatOllama
    OLLAMA_AVAILABLE = True
except ImportError:
    OLLAMA_AVAILABLE = False
    ChatOllama = None


class ModelProvider(ABC):
    """Abstract base class for different model providers."""
    
    @abstractmethod
    def get_llm(self, model_config: ModelConfig):
        """Get the language model."""
        pass
    
    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Get the provider name."""
        pass
    
    @property
    @abstractmethod
    def available_models(self) -> List[str]:
        """Get list of available models."""
        pass
    
    @property
    @abstractmethod
    def default_model(self) -> str:
        """Get the default model."""
        pass


class OpenAIProvider(ModelProvider):
    """OpenAI model provider."""
    
    def get_llm(self, model_config: ModelConfig):
        """Get the OpenAI language model."""
        return ChatOpenAI(
            model_name=model_config.llm_model,
            openai_api_key=model_config.openai_api_key,
            max_tokens=model_config.max_tokens,
            temperature=model_config.temperature
        )
    
    @property
    def provider_name(self) -> str:
        return "OpenAI"
    
    @property
    def available_models(self) -> List[str]:
        return ["gpt-4o", "gpt-4o-mini", "gpt-4-turbo", "gpt-3.5-turbo"]
    
    @property
    def default_model(self) -> str:
        return "gpt-4o-mini"


class AnthropicProvider(ModelProvider):
    """Anthropic (Claude) model provider."""
    
    def get_llm(self, model_config: ModelConfig):
        """Get the Anthropic language model."""
        return ChatAnthropic(
            model=model_config.llm_model or "claude-3-haiku-20240307",
            anthropic_api_key=model_config.anthropic_api_key,
            max_tokens=model_config.max_tokens,
            temperature=model_config.temperature
        )
    
    @property
    def provider_name(self) -> str:
        return "Anthropic"
    
    @property
    def available_models(self) -> List[str]:
        return [
            "claude-3-opus-20240229",
            "claude-3-sonnet-20240229",
            "claude-3-haiku-20240307",
            "claude-3-5-sonnet-20241022"
        ]
    
    @property
    def default_model(self) -> str:
        return "claude-3-haiku-20240307"


class GoogleProvider(ModelProvider):
    """Google (Gemini) model provider."""
    
    def get_llm(self, model_config: ModelConfig):
        """Get the Google language model."""
        return ChatGoogleGenerativeAI(
            model=model_config.llm_model or "gemini-pro",
            google_api_key=model_config.google_api_key,
            temperature=model_config.temperature,
            max_output_tokens=model_config.max_tokens
        )
    
    @property
    def provider_name(self) -> str:
        return "Google"
    
    @property
    def available_models(self) -> List[str]:
        return ["gemini-pro", "gemini-1.5-pro", "gemini-1.5-flash"]
    
    @property
    def default_model(self) -> str:
        return "gemini-pro"


class OllamaProvider(ModelProvider):
    """Ollama (Local LLM) model provider - Chạy local, không cần API key."""
    
    def get_llm(self, model_config: ModelConfig):
        """Get the Ollama language model."""
        if not OLLAMA_AVAILABLE:
            raise ImportError(
                "langchain-ollama is not installed. "
                "Install it with: pip install langchain-ollama"
            )
        
        # Ollama chạy local, không cần API key
        # Base URL mặc định: http://localhost:11434
        base_url = getattr(model_config, 'ollama_base_url', 'http://localhost:11434')
        
        return ChatOllama(
            model=model_config.llm_model or "llama3",
            base_url=base_url,
            temperature=model_config.temperature,
            num_predict=model_config.max_tokens,  # Ollama dùng num_predict thay vì max_tokens
            num_ctx=getattr(model_config, 'num_ctx', 8192),
            timeout=300.0  # Timeout 5 phút cho Ollama (có thể cần thời gian dài cho model lớn)
        )
    
    @property
    def provider_name(self) -> str:
        return "Ollama"
    
    @property
    def available_models(self) -> List[str]:
        # Các model phổ biến trên Ollama
        return [
            "llama3", "llama3:8b", "llama3:70b",
            "mistral", "mistral:7b",
            "codellama", "codellama:7b",
            "phi3", "phi3:mini",
            "gemma", "gemma:2b", "gemma:7b",
            "qwen", "qwen:7b",
            "neural-chat", "starling-lm"
        ]
    
    @property
    def default_model(self) -> str:
        return "llama3"


class ModelFactory:
    """Factory class to create model providers."""
    
    @staticmethod
    def get_provider(provider_name: str) -> ModelProvider:
        """
        Get a model provider by name.
        
        Args:
            provider_name: Name of the provider ("openai", "anthropic", "google", "ollama")
            
        Returns:
            ModelProvider instance
            
        Raises:
            ValueError: If provider_name is not supported
        """
        providers = {
            "openai": OpenAIProvider(),
            "anthropic": AnthropicProvider(),
            "google": GoogleProvider(),
            "ollama": OllamaProvider()
        }
        
        provider = providers.get(provider_name.lower())
        if not provider:
            raise ValueError(f"Unsupported model provider: {provider_name}. Available: {list(providers.keys())}")
        
        return provider
    
    @staticmethod
    def get_all_providers() -> dict:
        """Get all available model providers."""
        providers = {
            "openai": OpenAIProvider(),
            "anthropic": AnthropicProvider(),
            "google": GoogleProvider()
        }
        if OLLAMA_AVAILABLE:
            providers["ollama"] = OllamaProvider()
        return providers
    
    @staticmethod
    def check_api_key(provider_name: str, model_config: ModelConfig) -> bool:
        """Check if the API key for a provider is set (Ollama không cần API key)."""
        if provider_name.lower() == "openai":
            return bool(model_config.openai_api_key)
        elif provider_name.lower() == "anthropic":
            return bool(model_config.anthropic_api_key)
        elif provider_name.lower() == "google":
            return bool(model_config.google_api_key)
        elif provider_name.lower() == "ollama":
            # Ollama không cần API key, chỉ cần kiểm tra xem Ollama có chạy không
            return True  # Sẽ kiểm tra khi khởi tạo
        else:
            return False

