from typing import List, Dict, Any, Optional
from langchain_community.vectorstores import Chroma
from sentence_transformers import SentenceTransformer
from app.core.config import settings
from app.core.logger import logger
from app.core.exceptions import KnowledgeBaseException
import os
import shutil

class HuggingFaceEmbeddingsWrapper:
    """Wrapper to make sentence-transformers compatible with LangChain"""
    def __init__(self, model_name: str):
        # Load model from cache without internet check
        self.model = SentenceTransformer(model_name, local_files_only=True)
        self.model_name = model_name
    
    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """Embed a list of documents"""
        return self.model.encode(texts, normalize_embeddings=True).tolist()
    
    def embed_query(self, text: str) -> List[float]:
        """Embed a single query"""
        return self.model.encode([text], normalize_embeddings=True)[0].tolist()

class GuidelineIndexer:
    def __init__(self):
        self.embeddings = None
        self.vector_store = None
        self._initialize_embeddings()
    
    def _initialize_embeddings(self):
        try:
            logger.info(f"Loading embedding model from cache: {settings.EMBEDDING_MODEL}")
            self.embeddings = HuggingFaceEmbeddingsWrapper(settings.EMBEDDING_MODEL)
        except Exception as e:
            logger.error(f"Failed to load embedding model: {e}")
            raise KnowledgeBaseException(f"Embedding model loading failed: {e}")
    
    def index_chunks(self, chunks: List[Dict[str, Any]], collection_name: str = "guidelines"):
        """Index chunks into ChromaDB with persistence"""
        try:
            texts = [chunk["text"] for chunk in chunks]
            metadatas = [chunk["metadata"] for chunk in chunks]
            
            # Ensure directory exists
            settings.CHROMA_DB_DIR.mkdir(parents=True, exist_ok=True)
            
            # Create persistent ChromaDB instance
            self.vector_store = Chroma.from_texts(
                texts=texts,
                embedding=self.embeddings,
                metadatas=metadatas,
                persist_directory=str(settings.CHROMA_DB_DIR),
                collection_name=collection_name
            )
            
            # Force persist to disk
            self.vector_store.persist()
            
            logger.info(f"Indexed {len(chunks)} chunks to {settings.CHROMA_DB_DIR}")
            
            # Verify by checking collection count
            if hasattr(self.vector_store, '_collection'):
                count = self.vector_store._collection.count()
                logger.info(f"Verified: Collection contains {count} vectors")
            
        except Exception as e:
            logger.error(f"Failed to index chunks: {e}")
            raise KnowledgeBaseException(f"Indexing failed: {e}")
    
    def add_chunks(self, chunks: List[Dict[str, Any]]):
        """Add chunks to existing index incrementally"""
        if self.vector_store is None:
            logger.warning("No existing index found. Creating new index instead.")
            self.index_chunks(chunks)
            return
        
        try:
            texts = [chunk["text"] for chunk in chunks]
            metadatas = [chunk["metadata"] for chunk in chunks]
            
            # Add to existing vector store
            self.vector_store.add_texts(texts=texts, metadatas=metadatas)
            
            # Persist to disk
            self.vector_store.persist()
            
            logger.info(f"Added {len(chunks)} chunks to existing index")
            
            # Verify
            if hasattr(self.vector_store, '_collection'):
                count = self.vector_store._collection.count()
                logger.info(f"Verified: Collection now contains {count} vectors")
            
        except Exception as e:
            logger.error(f"Failed to add chunks: {e}")
            raise KnowledgeBaseException(f"Failed to add chunks: {e}")
    
    def load_existing_index(self, collection_name: str = "guidelines") -> bool:
        """Load existing ChromaDB index from disk"""
        try:
            if settings.CHROMA_DB_DIR.exists() and any(settings.CHROMA_DB_DIR.iterdir()):
                logger.info(f"Loading existing index from {settings.CHROMA_DB_DIR}")
                
                self.vector_store = Chroma(
                    persist_directory=str(settings.CHROMA_DB_DIR),
                    embedding_function=self.embeddings,
                    collection_name=collection_name
                )
                
                # Verify it has data
                if hasattr(self.vector_store, '_collection'):
                    count = self.vector_store._collection.count()
                    logger.info(f"Loaded index with {count} vectors")
                    return count > 0
                else:
                    logger.warning("Vector store loaded but cannot access collection")
                    return True
            else:
                logger.warning(f"No existing index found at {settings.CHROMA_DB_DIR}")
                return False
        except Exception as e:
            logger.warning(f"Could not load existing index: {e}")
            return False
    
    def clear_index(self):
        """Clear the entire index"""
        if settings.CHROMA_DB_DIR.exists():
            logger.info(f"Clearing ChromaDB at {settings.CHROMA_DB_DIR}")
            shutil.rmtree(settings.CHROMA_DB_DIR)
            settings.CHROMA_DB_DIR.mkdir(parents=True, exist_ok=True)
            self.vector_store = None
            logger.info("Index cleared successfully")