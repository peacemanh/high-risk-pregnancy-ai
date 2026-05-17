class AIAgentException(Exception):
    """Base exception for AI Agent"""
    pass

class KnowledgeBaseException(AIAgentException):
    """Raised when knowledge base operations fail"""
    pass

class RetrievalException(AIAgentException):
    """Raised when document retrieval fails"""
    pass

class GenerationException(AIAgentException):
    """Raised when LLM generation fails"""
    pass

class ValidationException(AIAgentException):
    """Raised when input validation fails"""
    pass

class OllamaConnectionException(AIAgentException):
    """Raised when Ollama is not available"""
    pass