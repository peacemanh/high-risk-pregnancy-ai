from typing import List, Dict, Any
from app.knowledge.indexer import GuidelineIndexer
from app.core.config import settings
from app.core.logger import logger

class RetrieverService:
    def __init__(self, indexer: GuidelineIndexer):
        self.indexer = indexer
    
    def retrieve(self, query: str, k: int = None) -> List[Dict[str, Any]]:
        if k is None:
            k = settings.RETRIEVAL_K
        
        if not self.indexer.vector_store:
            return []
        
        results = self.indexer.vector_store.similarity_search_with_score(query, k=k)
        
        retrieved_chunks = []
        for doc, score in results:
            # Extract detailed metadata
            metadata = doc.metadata
            retrieved_chunks.append({
                'text': doc.page_content,
                'source': metadata.get('source', 'Unknown'),
                'filename': metadata.get('filename', 'Unknown'),
                'section': str(metadata.get('chunk_id', 'Unknown')),
                'total_chunks': metadata.get('total_chunks', 'Unknown'),
                'relevance_score': float(score)
            })
        
        logger.info(f"Retrieved {len(retrieved_chunks)} chunks")
        return retrieved_chunks
    
    def retrieve_with_context(self, query: str, k: int = None) -> Dict[str, Any]:
        chunks = self.retrieve(query, k)
        
        if not chunks:
            return {"context_text": "", "chunks": [], "sources": []}
        
        # Include filename and source in context
        context_parts = []
        for chunk in chunks:
            context_parts.append(
                f"[Document: {chunk['filename']} | Source: {chunk['source']} | Section: {chunk['section']}]\n{chunk['text']}"
            )
        
        context_text = "\n\n---\n\n".join(context_parts)
        
        return {
            "context_text": context_text,
            "chunks": chunks,
            "sources": list(set([f"{c['filename']} ({c['source']})" for c in chunks]))
        }