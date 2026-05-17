import time
from typing import Optional
from app.schemas.request import PatientCase
from app.schemas.response import DiagnosisResponse, HealthResponse
from app.knowledge.indexer import GuidelineIndexer
from app.knowledge.loader import GuidelineLoader
from app.knowledge.chunker import GuidelineChunker
from app.rag.retriever import RetrieverService
from app.rag.generator import GeneratorService
from app.rag.pipeline import RAGPipeline
from app.core.logger import logger
from app.core.exceptions import KnowledgeBaseException

class OrchestratorService:
    """Main orchestrator connecting all components"""
    
    def __init__(self):
        self.indexer = None
        self.pipeline = None
        self.start_time = time.time()
        self.guidelines_loaded = []
    
    async def initialize(self):
        """Initialize all components"""
        logger.info("Initializing AI Agent orchestrator...")
        
        # Initialize indexer
        self.indexer = GuidelineIndexer()
        
        # Try to load existing index
        if not self.indexer.load_existing_index():
            logger.info("No existing index found. Will need to load guidelines.")
        
        # Initialize RAG components
        retriever = RetrieverService(self.indexer)
        generator = GeneratorService()
        self.pipeline = RAGPipeline(retriever, generator)
        
        logger.info("Orchestrator initialized successfully")
    
    async def load_guidelines(self) -> bool:
        """Load and index guidelines"""
        try:
            logger.info("Loading guidelines...")
            
            # Load PDFs
            documents = GuidelineLoader.load_all_guidelines()
            
            # Chunk documents
            chunker = GuidelineChunker()
            chunks = chunker.chunk_all_documents(documents)
            
            # Index chunks
            self.indexer.index_chunks(chunks)
            
            # Track loaded guidelines
            self.guidelines_loaded = list(set([doc['metadata']['source'] for doc in documents]))
            
            logger.info(f"Successfully loaded {len(self.guidelines_loaded)} guideline sources")
            return True
            
        except KnowledgeBaseException as e:
            logger.error(f"Failed to load guidelines: {e}")
            return False
    
    async def process_case(self, case: PatientCase) -> Optional[DiagnosisResponse]:
        """Process a patient case"""
        if not self.pipeline:
            logger.error("Pipeline not initialized")
            return None
        
        return await self.pipeline.process(case)
    
    async def get_health_status(self) -> HealthResponse:
        """Get system health status"""
        from app.rag.generator import GeneratorService
        generator = GeneratorService()
        
        return HealthResponse(
            status="healthy",
            version="1.0.0",
            chroma_db_ready=self.indexer and self.indexer.vector_store is not None,
            ollama_ready=generator._check_ollama_health(),
            guidelines_loaded=self.guidelines_loaded,
            uptime_seconds=time.time() - self.start_time
        )