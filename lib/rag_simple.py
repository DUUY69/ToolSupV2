"""
Simple RAG Pipeline - chỉ gọi LLM, không cần vector store
Hỗ trợ nhiều AI providers: OpenAI, Anthropic, Google, Ollama
Tích hợp caching và advanced analysis (novelty, research gaps)
"""
try:
    from langchain_core.prompts import PromptTemplate
except ImportError:
    from langchain.prompts import PromptTemplate

from config import ModelConfig
from multi_model import ModelFactory
from caching import cache_manager
import hashlib

class SimpleRAGPipeline:
    """Simplified RAG pipeline chỉ để gọi LLM - hỗ trợ nhiều providers"""
    
    def __init__(self, config: ModelConfig, use_cache: bool = True):
        self.config = config
        self.use_cache = use_cache
        
        # Lấy provider từ ModelFactory
        try:
            self.model_provider = ModelFactory.get_provider(config.model_provider)
        except ValueError as e:
            raise ValueError(f"Error initializing model provider: {e}")
        
        # Kiểm tra API key (Ollama không cần API key)
        if config.model_provider.lower() != "ollama":
            if not ModelFactory.check_api_key(config.model_provider, config):
                raise ValueError(
                    f"API key for {config.model_provider} is not set. "
                    f"Please set it in .env file or config.json"
                )
        
        # Setup LLM
        try:
            self.llm = self.model_provider.get_llm(config)
            print(f"✅ Initialized {self.model_provider.provider_name} with model: {config.llm_model}")
        except Exception as e:
            raise ValueError(f"Error initializing LLM: {e}")
    
    def call_llm(self, prompt: str, cache_expiration: int = 3600, file_path: str = None) -> str:
        """
        Gọi LLM với prompt và trả về response (với caching)
        
        Args:
            prompt: Prompt text
            cache_expiration: Cache expiration time in seconds (default: 1 hour)
            file_path: Optional file path to include in cache key (prevents cache reuse when file is deleted)
            
        Returns:
            Response từ LLM
        """
        # Generate cache key - include file path if provided to prevent cache reuse when file is deleted
        if file_path:
            cache_key = f"llm:{hashlib.md5((prompt + file_path).encode()).hexdigest()}"
        else:
            cache_key = f"llm:{hashlib.md5(prompt.encode()).hexdigest()}"
        
        # Check cache
        if self.use_cache and cache_manager.has(cache_key):
            print("💾 Using cached response")
            cached_response = cache_manager.get(cache_key)
            
            # Validate cached response
            if not cached_response or (isinstance(cached_response, str) and len(cached_response.strip()) < 10):
                print("⚠️ Cached response seems invalid, ignoring cache and calling LLM...")
                # Delete invalid cache
                cache_manager.delete(cache_key)
            else:
                # Nếu cached response có format object representation, extract content
                if isinstance(cached_response, str) and cached_response.startswith("content="):
                    import re
                    content_match = re.search(r"content=['\"](.*?)['\"]", cached_response, re.DOTALL)
                    if content_match:
                        content = content_match.group(1)
                        # Unescape
                        content = content.replace("\\n", "\n").replace("\\'", "'").replace('\\"', '"')
                        # Validate extracted content
                        if len(content.strip()) > 10 and ("{" in content or "[" in content):
                            return content
                        else:
                            print("⚠️ Extracted content from cache seems invalid, ignoring cache...")
                            cache_manager.delete(cache_key)
                    else:
                        print("⚠️ Could not extract content from cached response, ignoring cache...")
                        cache_manager.delete(cache_key)
                else:
                    # Validate normal cached response
                    if isinstance(cached_response, str) and len(cached_response.strip()) > 10:
                        return cached_response
                    else:
                        print("⚠️ Cached response seems invalid, ignoring cache...")
                        cache_manager.delete(cache_key)
        
        # Call LLM (direct invoke for newer langchain versions)
        try:
            # Try direct invoke (newer langchain)
            print(f"   [DEBUG] Calling LLM with prompt length: {len(prompt)} chars")
            try:
                response_obj = self.llm.invoke(prompt)
                print(f"   [DEBUG] Received response type: {type(response_obj)}")
            except Exception as llm_error:
                # Check if it's a connection error
                error_str = str(llm_error).lower()
                if "connection" in error_str or "refused" in error_str or "timeout" in error_str:
                    print(f"\n❌ ERROR: Cannot connect to LLM server!")
                    if "ollama" in str(type(self.llm)).lower():
                        print("   Ollama server may not be running.")
                        print("   Please start Ollama: ollama serve")
                        print("   Or check: python check_ollama.py")
                    raise ConnectionError(f"LLM connection failed: {llm_error}") from llm_error
                else:
                    raise
            
            # Extract content from response object
            # Response có thể là AIMessage, str, hoặc dict
            if hasattr(response_obj, 'content'):
                # LangChain AIMessage object
                response = str(response_obj.content)
                print(f"   [DEBUG] Extracted content length: {len(response)} chars")
            elif isinstance(response_obj, dict):
                # Dict response
                response = response_obj.get('content', str(response_obj))
            else:
                # String hoặc other - có thể là object với string representation
                response_str = str(response_obj)
                # Nếu response_str có format "content='{...}'", extract content
                if response_str.startswith("content=") and "'" in response_str:
                    import re
                    content_match = re.search(r"content=['\"](.*?)['\"]", response_str, re.DOTALL)
                    if content_match:
                        content = content_match.group(1)
                        # Unescape
                        content = content.replace("\\n", "\n").replace("\\'", "'").replace('\\"', '"')
                        response = content
                    else:
                        response = response_str
                else:
                    response = response_str
                
        except AttributeError:
            # Fallback to chain (older langchain)
            try:
                from langchain.chains.llm import LLMChain
                prompt_template = PromptTemplate.from_template("{prompt}")
                chain = LLMChain(llm=self.llm, prompt=prompt_template)
                response_obj = chain.run(prompt=prompt)
                
                # Extract content
                if hasattr(response_obj, 'content'):
                    response = str(response_obj.content)
                elif isinstance(response_obj, dict):
                    response = response_obj.get('content', str(response_obj))
                else:
                    # String hoặc other - có thể là object với string representation
                    response_str = str(response_obj)
                    # Nếu response_str có format "content='{...}'", extract content
                    if response_str.startswith("content=") and "'" in response_str:
                        import re
                        content_match = re.search(r"content=['\"](.*?)['\"]", response_str, re.DOTALL)
                        if content_match:
                            content = content_match.group(1)
                            # Unescape
                            content = content.replace("\\n", "\n").replace("\\'", "'").replace('\\"', '"')
                            response = content
                        else:
                            response = response_str
                    else:
                        response = response_str
                    
            except ImportError:
                # Last resort: use invoke with formatted prompt
                prompt_template = PromptTemplate.from_template("{prompt}")
                formatted = prompt_template.format(prompt=prompt)
                response_obj = self.llm.invoke(formatted)
                
                # Extract content
                if hasattr(response_obj, 'content'):
                    response = str(response_obj.content)
                elif isinstance(response_obj, dict):
                    response = response_obj.get('content', str(response_obj))
                else:
                    # String hoặc other - có thể là object với string representation
                    response_str = str(response_obj)
                    # Nếu response_str có format "content='{...}'", extract content
                    if response_str.startswith("content=") and "'" in response_str:
                        import re
                        content_match = re.search(r"content=['\"](.*?)['\"]", response_str, re.DOTALL)
                        if content_match:
                            content = content_match.group(1)
                            # Unescape
                            content = content.replace("\\n", "\n").replace("\\'", "'").replace('\\"', '"')
                            response = content
                        else:
                            response = response_str
                    else:
                        response = response_str
        
        # Validate response trước khi cache
        if not response or (isinstance(response, str) and len(response.strip()) < 10):
            print("⚠️ Warning: Response seems invalid, not caching")
        else:
            # Cache response
            if self.use_cache:
                cache_manager.set(cache_key, response, expiration=cache_expiration)
                print(f"💾 Response cached ({len(response)} chars)")
        
        return response
    
    def analyze_novelty(self, text: str) -> str:
        """
        Phân tích tính mới của paper
        
        Args:
            text: Text cần phân tích
            
        Returns:
            Novelty analysis
        """
        novelty_prompt = f"""Analyze the novelty and unique contributions of this research paper.

Text:
{text[:3000]}

Provide a concise analysis (2-3 sentences) of:
1. What makes this paper novel or different from previous work
2. Key innovative contributions
3. Unique approaches or methodologies

Write in Vietnamese."""
        
        cache_key = f"novelty:{hashlib.md5(text.encode()).hexdigest()}"
        if self.use_cache and cache_manager.has(cache_key):
            return cache_manager.get(cache_key)
        
        result = self.call_llm(novelty_prompt, cache_expiration=7200)
        
        if self.use_cache:
            cache_manager.set(cache_key, result, expiration=7200)
        
        return result
    
    def identify_research_gaps(self, text: str) -> str:
        """
        Xác định research gaps và future work
        
        Args:
            text: Text cần phân tích
            
        Returns:
            Research gaps analysis
        """
        gaps_prompt = f"""Identify potential research gaps and future work opportunities mentioned in this paper.

Text:
{text[:3000]}

Provide a concise analysis (2-3 sentences) of:
1. Research gaps or limitations mentioned
2. Future work directions suggested
3. Open questions or areas for further investigation

Write in Vietnamese."""
        
        cache_key = f"gaps:{hashlib.md5(text.encode()).hexdigest()}"
        if self.use_cache and cache_manager.has(cache_key):
            return cache_manager.get(cache_key)
        
        result = self.call_llm(gaps_prompt, cache_expiration=7200)
        
        if self.use_cache:
            cache_manager.set(cache_key, result, expiration=7200)
        
        return result

