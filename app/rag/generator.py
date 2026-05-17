import requests
from tenacity import retry, stop_after_attempt, wait_exponential
from app.core.config import settings
from app.core.logger import logger
from app.core.exceptions import GenerationException, OllamaConnectionException

class GeneratorService:
    def __init__(self):
        self.ollama_url = f"{settings.OLLAMA_URL}{settings.OLLAMA_GENERATE_ENDPOINT}"
    
    def _check_ollama_health(self) -> bool:
        try:
            response = requests.get(f"{settings.OLLAMA_URL}/api/tags", timeout=5)
            return response.status_code == 200
        except:
            return False
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    def generate(self, prompt: str) -> str:
        if not self._check_ollama_health():
            raise OllamaConnectionException("Ollama service is not running")
        
        try:
            response = requests.post(
                self.ollama_url,
                json={
                    "model": settings.LLM_MODEL,
                    "prompt": prompt,
                    "stream": False,
                    "temperature": settings.LLM_TEMPERATURE,
                    "max_tokens": settings.LLM_MAX_TOKENS
                },
                timeout=settings.LLM_TIMEOUT
            )
            
            if response.status_code == 200:
                return response.json().get("response", "")
            else:
                raise GenerationException(f"Ollama returned {response.status_code}")
                
        except Exception as e:
            logger.error(f"Generation failed: {e}")
            raise GenerationException(f"Failed to generate response: {e}")