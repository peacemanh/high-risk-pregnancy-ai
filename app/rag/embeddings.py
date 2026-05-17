from typing import List, Dict, Any
from app.knowledge.indexer import GuidelineIndexer
from app.core.logger import logger

class EmbeddingService:
    """Service for generating embeddings"""
    
    def __init__(self, indexer: GuidelineIndexer):
        self.indexer = indexer
    
    def get_embedding(self, text: str) -> List[float]:
        """Get embedding for a single text"""
        return self.indexer.embeddings.embed_query(text)
    
    def get_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """Get embeddings for multiple texts"""
        return self.indexer.embeddings.embed_documents(texts)