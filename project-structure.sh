#!/bin/bash

# Single script to generate complete High-Risk Pregnancy AI Agent project
# Save this as generate_project.sh and run: bash generate_project.sh

set -e  # Exit on error

PROJECT_NAME="high-risk-pregnancy-ai"
PROJECT_DIR="$HOME/$PROJECT_NAME"

echo "🚀 Generating High-Risk Pregnancy AI Agent project..."
echo "📁 Project location: $PROJECT_DIR"
echo ""

# Create project directory
mkdir -p "$PROJECT_DIR"
cd "$PROJECT_DIR"

# Create directory structure
echo "📁 Creating directory structure..."
mkdir -p app/{core,rag,knowledge,schemas,services,utils,prompts}
mkdir -p data/{guidelines,sample_cases,processed}
mkdir -p chroma_db scripts tests logs

# ============================================
# REQUIREMENTS.TXT
# ============================================
cat > requirements.txt << 'EOF'
# Core
fastapi==0.104.1
uvicorn[standard]==0.24.0
pydantic==2.5.0
pydantic-settings==2.1.0

# RAG & LLM
langchain==0.1.0
langchain-community==0.0.10
chromadb==0.4.22
sentence-transformers==2.2.2
ollama==0.1.0
transformers==4.36.0
torch==2.1.0

# PDF Processing
pypdf2==3.0.1
pdfplumber==0.10.3

# Utilities
python-multipart==0.0.6
python-dotenv==1.0.0
tenacity==8.2.3
cachetools==5.3.1
loguru==0.7.2
numpy==1.24.3

# Monitoring
prometheus-fastapi-instrumentator==6.1.0

# Testing
pytest==7.4.3
pytest-asyncio==0.21.1
httpx==0.25.1
EOF

# ============================================
# .ENV
# ============================================
cat > .env << 'EOF'
# API Configuration
API_HOST=0.0.0.0
API_PORT=8000

# Model Configuration
EMBEDDING_MODEL=BAAI/bge-large-en-v1.5
LLM_MODEL=tinyllama:latest
LLM_TEMPERATURE=0.1
LLM_MAX_TOKENS=1000

# RAG Configuration
CHUNK_SIZE=1000
CHUNK_OVERLAP=200
RETRIEVAL_K=5
RETRIEVAL_SCORE_THRESHOLD=0.7

# Feature Flags
ENABLE_CACHE=true
ENABLE_METRICS=true
ENABLE_LOGGING=true
EOF

# ============================================
# APP/CORE/CONFIG.PY
# ============================================
cat > app/core/config.py << 'EOF'
from pydantic_settings import BaseSettings
from pydantic import Field
from typing import List, Optional
from pathlib import Path

class Settings(BaseSettings):
    # Project paths
    BASE_DIR: Path = Path(__file__).resolve().parent.parent.parent
    DATA_DIR: Path = BASE_DIR / "data"
    GUIDELINES_DIR: Path = DATA_DIR / "guidelines"
    PROCESSED_DIR: Path = DATA_DIR / "processed"
    CHROMA_DB_DIR: Path = BASE_DIR / "chroma_db"
    LOGS_DIR: Path = BASE_DIR / "logs"
    
    # Model configurations
    EMBEDDING_MODEL: str = "BAAI/bge-large-en-v1.5"
    LLM_MODEL: str = "tinyllama:latest"
    LLM_TEMPERATURE: float = 0.1
    LLM_MAX_TOKENS: int = 1000
    LLM_TIMEOUT: int = 60
    
    # RAG parameters
    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 200
    RETRIEVAL_K: int = 5
    RETRIEVAL_SCORE_THRESHOLD: float = 0.7
    CACHE_TTL: int = 3600
    
    # API settings
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    API_WORKERS: int = 4
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_PERIOD: int = 60
    
    # Ollama settings
    OLLAMA_URL: str = "http://localhost:11434"
    OLLAMA_GENERATE_ENDPOINT: str = "/api/generate"
    
    # Feature flags
    ENABLE_CACHE: bool = True
    ENABLE_METRICS: bool = True
    ENABLE_LOGGING: bool = True
    
    # Guideline sources
    GUIDELINE_SOURCES: List[str] = ["WHO", "NICE", "ADA", "ACOG"]
    
    class Config:
        env_file = ".env"
        case_sensitive = False

settings = Settings()

# Create directories if they don't exist
for dir_path in [settings.LOGS_DIR, settings.PROCESSED_DIR, settings.CHROMA_DB_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)
EOF

# ============================================
# APP/CORE/LOGGER.PY
# ============================================
cat > app/core/logger.py << 'EOF'
from loguru import logger
import sys
from app.core.config import settings

def setup_logger():
    """Configure loguru logger"""
    logger.remove()
    
    # Console logging
    logger.add(
        sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level="INFO"
    )
    
    # File logging
    logger.add(
        settings.LOGS_DIR / "ai_agent_{time:YYYY-MM-DD}.log",
        rotation="1 day",
        retention="30 days",
        compression="zip",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        level="DEBUG"
    )
    
    # Error logging
    logger.add(
        settings.LOGS_DIR / "errors_{time:YYYY-MM-DD}.log",
        rotation="1 week",
        level="ERROR",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}"
    )
    
    return logger

logger = setup_logger()
EOF

# ============================================
# APP/CORE/EXCEPTIONS.PY
# ============================================
cat > app/core/exceptions.py << 'EOF'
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
EOF

# ============================================
# APP/CORE/__INIT__.PY
# ============================================
cat > app/core/__init__.py << 'EOF'
# Core module
EOF

# ============================================
# APP/SCHEMAS/REQUEST.PY
# ============================================
cat > app/schemas/request.py << 'EOF'
from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any
from datetime import datetime

class PatientDemographics(BaseModel):
    age: int = Field(..., ge=12, le=60, description="Patient age in years")
    gestational_weeks: int = Field(..., ge=0, le=42, description="Gestational age in weeks")
    parity: Optional[str] = Field(None, regex=r'^G\d+P\d+$', description="Gravida/Parity")
    
    @validator('age')
    def validate_age(cls, v):
        if v < 12:
            raise ValueError(f"Age {v} is too young for pregnancy")
        if v > 60:
            raise ValueError(f"Age {v} is beyond typical reproductive range")
        return v

class VitalSigns(BaseModel):
    blood_pressure_systolic: Optional[int] = Field(None, ge=60, le=250)
    blood_pressure_diastolic: Optional[int] = Field(None, ge=30, le=150)
    heart_rate: Optional[int] = Field(None, ge=40, le=200)
    temperature: Optional[float] = Field(None, ge=35.0, le=42.0)
    respiratory_rate: Optional[int] = Field(None, ge=8, le=40)
    
    @validator('blood_pressure_systolic')
    def validate_bp(cls, v, values):
        if v and values.get('blood_pressure_diastolic'):
            if v <= values['blood_pressure_diastolic']:
                raise ValueError("Systolic BP must be greater than diastolic BP")
        return v

class LabResults(BaseModel):
    hemoglobin: Optional[float] = Field(None, ge=5, le=20)
    platelets: Optional[int] = Field(None, ge=10000, le=1000000)
    proteinuria: Optional[str] = Field(None, regex=r'^[0-9\+]+$')
    liver_enzymes: Optional[Dict[str, float]] = None
    creatinine: Optional[float] = None
    glucose: Optional[float] = None

class PatientCase(BaseModel):
    case_id: Optional[str] = None
    timestamp: Optional[datetime] = datetime.now()
    demographics: PatientDemographics
    vital_signs: Optional[VitalSigns] = None
    symptoms: List[str] = Field(default_factory=list)
    lab_results: Optional[LabResults] = None
    medical_history: List[str] = Field(default_factory=list)
    medications: List[str] = Field(default_factory=list)
    additional_notes: Optional[str] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "case_id": "HRP001",
                "demographics": {
                    "age": 32,
                    "gestational_weeks": 34,
                    "parity": "G2P1"
                },
                "vital_signs": {
                    "blood_pressure_systolic": 155,
                    "blood_pressure_diastolic": 95
                },
                "symptoms": ["headache", "vision changes", "epigastric pain"],
                "lab_results": {
                    "platelets": 85000,
                    "proteinuria": "+2"
                },
                "medical_history": ["chronic hypertension"]
            }
        }
EOF

# ============================================
# APP/SCHEMAS/RESPONSE.PY
# ============================================
cat > app/schemas/response.py << 'EOF'
from pydantic import BaseModel, Field
from typing import List, Dict, Optional
from datetime import datetime

class GuidelineSource(BaseModel):
    source: str
    section: Optional[str] = None
    relevance_score: float
    excerpt: str

class Diagnosis(BaseModel):
    condition: str
    confidence: str = Field(..., regex=r'^(High|Moderate|Low)$')
    supporting_evidence: List[str]

class DiagnosisResponse(BaseModel):
    case_id: Optional[str]
    timestamp: datetime
    diagnoses: List[Diagnosis]
    summary_explanation: str
    guideline_sources: List[GuidelineSource]
    disclaimer: str = "This is an AI-assisted analysis. Always verify with clinical judgment."
    
    class Config:
        json_schema_extra = {
            "example": {
                "case_id": "HRP001",
                "timestamp": "2024-01-01T12:00:00",
                "diagnoses": [
                    {
                        "condition": "Severe Preeclampsia",
                        "confidence": "High",
                        "supporting_evidence": [
                            "BP >160/110 mmHg",
                            "Thrombocytopenia (platelets <100,000)",
                            "Epigastric pain"
                        ]
                    }
                ],
                "summary_explanation": "Based on ACOG guidelines...",
                "guideline_sources": [
                    {
                        "source": "ACOG",
                        "section": "Hypertension in Pregnancy",
                        "relevance_score": 0.92,
                        "excerpt": "Severe features include BP ≥160/110..."
                    }
                ]
            }
        }

class HealthResponse(BaseModel):
    status: str
    version: str
    chroma_db_ready: bool
    ollama_ready: bool
    guidelines_loaded: List[str]
    uptime_seconds: float
EOF

# ============================================
# APP/SCHEMAS/__INIT__.PY
# ============================================
cat > app/schemas/__init__.py << 'EOF'
# Schemas module
EOF

# ============================================
# APP/KNOWLEDGE/LOADER.PY
# ============================================
cat > app/knowledge/loader.py << 'EOF'
from pathlib import Path
from typing import List, Dict, Any
import pdfplumber
from app.core.logger import logger
from app.core.exceptions import KnowledgeBaseException
from app.core.config import settings

class GuidelineLoader:
    @staticmethod
    def load_pdf(pdf_path: Path) -> Dict[str, Any]:
        try:
            with pdfplumber.open(pdf_path) as pdf:
                text = ""
                metadata = {
                    "filename": pdf_path.name,
                    "source": pdf_path.stem.split('_')[0] if '_' in pdf_path.stem else pdf_path.stem,
                    "num_pages": len(pdf.pages)
                }
                
                for page_num, page in enumerate(pdf.pages, 1):
                    page_text = page.extract_text()
                    if page_text:
                        text += f"\n--- Page {page_num} ---\n{page_text}"
                
                return {"text": text, "metadata": metadata}
        except Exception as e:
            logger.error(f"Failed to load PDF {pdf_path}: {e}")
            raise KnowledgeBaseException(f"PDF loading failed: {e}")
    
    @staticmethod
    def load_all_guidelines() -> List[Dict[str, Any]]:
        if not settings.GUIDELINES_DIR.exists():
            raise KnowledgeBaseException(f"Guidelines directory not found: {settings.GUIDELINES_DIR}")
        
        pdf_files = list(settings.GUIDELINES_DIR.glob("*.pdf"))
        if not pdf_files:
            raise KnowledgeBaseException(f"No PDF files found in {settings.GUIDELINES_DIR}")
        
        documents = []
        for pdf_path in pdf_files:
            logger.info(f"Loading {pdf_path.name}")
            doc = GuidelineLoader.load_pdf(pdf_path)
            documents.append(doc)
        
        logger.info(f"Loaded {len(documents)} guideline documents")
        return documents
EOF

# ============================================
# APP/KNOWLEDGE/CHUNKER.PY
# ============================================
cat > app/knowledge/chunker.py << 'EOF'
from typing import List, Dict, Any
from langchain.text_splitter import RecursiveCharacterTextSplitter
from app.core.config import settings
from app.core.logger import logger

class GuidelineChunker:
    def __init__(self):
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
            length_function=len,
            separators=["\n\n## ", "\n### ", "\n\n", "\n", " ", ""]
        )
    
    def chunk_document(self, document: Dict[str, Any]) -> List[Dict[str, Any]]:
        text = document["text"]
        metadata = document["metadata"]
        
        chunks = self.text_splitter.split_text(text)
        
        chunk_objects = []
        for idx, chunk in enumerate(chunks):
            chunk_objects.append({
                "text": chunk,
                "metadata": {
                    **metadata,
                    "chunk_id": idx,
                    "total_chunks": len(chunks),
                    "chunk_size": len(chunk)
                }
            })
        
        logger.debug(f"Created {len(chunks)} chunks from {metadata['filename']}")
        return chunk_objects
    
    def chunk_all_documents(self, documents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        all_chunks = []
        for doc in documents:
            chunks = self.chunk_document(doc)
            all_chunks.extend(chunks)
        
        logger.info(f"Total chunks created: {len(all_chunks)}")
        return all_chunks
EOF

# ============================================
# APP/KNOWLEDGE/INDEXER.PY
# ============================================
cat > app/knowledge/indexer.py << 'EOF'
from typing import List, Dict, Any
from langchain_community.vectorstores import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from app.core.config import settings
from app.core.logger import logger
from app.core.exceptions import KnowledgeBaseException

class GuidelineIndexer:
    def __init__(self):
        self.embeddings = None
        self.vector_store = None
        self._initialize_embeddings()
    
    def _initialize_embeddings(self):
        try:
            logger.info(f"Loading embedding model: {settings.EMBEDDING_MODEL}")
            self.embeddings = HuggingFaceEmbeddings(
                model_name=settings.EMBEDDING_MODEL,
                model_kwargs={'device': 'cpu'},
                encode_kwargs={'normalize_embeddings': True}
            )
        except Exception as e:
            logger.error(f"Failed to load embedding model: {e}")
            raise KnowledgeBaseException(f"Embedding model loading failed: {e}")
    
    def index_chunks(self, chunks: List[Dict[str, Any]]):
        try:
            texts = [chunk["text"] for chunk in chunks]
            metadatas = [chunk["metadata"] for chunk in chunks]
            
            self.vector_store = Chroma.from_texts(
                texts=texts,
                embedding=self.embeddings,
                metadatas=metadatas,
                persist_directory=str(settings.CHROMA_DB_DIR)
            )
            self.vector_store.persist()
            
            logger.info(f"Indexed {len(chunks)} chunks in ChromaDB")
        except Exception as e:
            logger.error(f"Failed to index chunks: {e}")
            raise KnowledgeBaseException(f"Indexing failed: {e}")
    
    def load_existing_index(self) -> bool:
        try:
            if settings.CHROMA_DB_DIR.exists() and any(settings.CHROMA_DB_DIR.iterdir()):
                self.vector_store = Chroma(
                    persist_directory=str(settings.CHROMA_DB_DIR),
                    embedding_function=self.embeddings
                )
                logger.info("Loaded existing ChromaDB index")
                return True
        except Exception as e:
            logger.warning(f"Could not load existing index: {e}")
        return False
EOF

# ============================================
# APP/KNOWLEDGE/__INIT__.PY
# ============================================
cat > app/knowledge/__init__.py << 'EOF'
# Knowledge module
EOF

# ============================================
# APP/RAG/RETRIEVER.PY
# ============================================
cat > app/rag/retriever.py << 'EOF'
from typing import List, Dict, Any
from cachetools import TTLCache
from app.knowledge.indexer import GuidelineIndexer
from app.core.config import settings
from app.core.logger import logger
from app.core.exceptions import RetrievalException

class RetrieverService:
    def __init__(self, indexer: GuidelineIndexer):
        self.indexer = indexer
        self.cache = TTLCache(maxsize=1000, ttl=settings.CACHE_TTL)
    
    def retrieve(self, query: str, k: int = None) -> List[Dict[str, Any]]:
        if k is None:
            k = settings.RETRIEVAL_K
        
        try:
            if not self.indexer.vector_store:
                raise RetrievalException("Vector store not initialized")
            
            results = self.indexer.vector_store.similarity_search_with_score(query, k=k)
            
            filtered_results = [
                {
                    'text': doc.page_content,
                    'source': doc.metadata.get('source', 'Unknown'),
                    'section': doc.metadata.get('chunk_id', 'Unknown'),
                    'relevance_score': float(score),
                    'filename': doc.metadata.get('filename', 'Unknown')
                }
                for doc, score in results
                if score >= settings.RETRIEVAL_SCORE_THRESHOLD
            ]
            
            logger.info(f"Retrieved {len(filtered_results)} relevant chunks")
            return filtered_results
            
        except Exception as e:
            logger.error(f"Retrieval failed: {e}")
            raise RetrievalException(f"Failed to retrieve context: {e}")
    
    def retrieve_with_context(self, query: str, k: int = None) -> Dict[str, Any]:
        chunks = self.retrieve(query, k)
        
        if not chunks:
            return {"context_text": "No relevant guidelines found.", "chunks": [], "sources": []}
        
        context_text = "\n\n---\n\n".join([
            f"[Source: {chunk['source']}, Score: {chunk['relevance_score']:.2f}]\n{chunk['text']}"
            for chunk in chunks
        ])
        
        sources = list(set([chunk['source'] for chunk in chunks]))
        
        return {"context_text": context_text, "chunks": chunks, "sources": sources}
EOF

# ============================================
# APP/RAG/GENERATOR.PY
# ============================================
cat > app/rag/generator.py << 'EOF'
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
                    "max_tokens": settings.LLM_MAX_TOKENS,
                    "top_p": 0.9,
                    "top_k": 40
                },
                timeout=settings.LLM_TIMEOUT
            )
            
            if response.status_code == 200:
                return response.json().get("response", "")
            else:
                raise GenerationException(f"Ollama returned {response.status_code}")
                
        except requests.exceptions.Timeout:
            logger.error("Ollama request timed out")
            raise GenerationException("LLM generation timed out")
        except Exception as e:
            logger.error(f"Generation failed: {e}")
            raise GenerationException(f"Failed to generate response: {e}")
    
    def format_prompt(self, patient_case: str, context: str) -> str:
        return f"""You are a clinical AI assistant specialized in high-risk pregnancy. 
Your responses must be based ONLY on the provided clinical guidelines.

## CLINICAL GUIDELINES (AUTHORITATIVE SOURCES):
{context}

## PATIENT CASE:
{patient_case}

## TASK:
1. Identify ALL relevant high-risk conditions based on the guidelines
2. For each condition, provide the supporting evidence from the guidelines
3. Rate confidence as High/Moderate/Low
4. Provide a clear, step-by-step explanation

## RESPONSE FORMAT (MANDATORY):
DIAGNOSES:
- [Condition Name] (Confidence: High/Moderate/Low)
  Evidence: [Specific guideline criteria met]

EXPLANATION:
[Step-by-step reasoning with explicit guideline citations]

DISCLAIMER: This is an AI-assisted analysis. Clinical judgment is required.

Now analyze the patient case:"""
EOF

# ============================================
# APP/RAG/PIPELINE.PY
# ============================================
cat > app/rag/pipeline.py << 'EOF'
from typing import Dict, Any
from app.schemas.request import PatientCase
from app.schemas.response import Diagnosis, DiagnosisResponse, GuidelineSource
from app.rag.retriever import RetrieverService
from app.rag.generator import GeneratorService
from app.core.logger import logger
from datetime import datetime

class RAGPipeline:
    def __init__(self, retriever: RetrieverService, generator: GeneratorService):
        self.retriever = retriever
        self.generator = generator
    
    def _format_patient_case(self, case: PatientCase) -> str:
        formatted = f"""Age: {case.demographics.age} years
Gestational Age: {case.demographics.gestational_weeks} weeks"""
        
        if case.demographics.parity:
            formatted += f"\nParity: {case.demographics.parity}"
        
        if case.vital_signs and case.vital_signs.blood_pressure_systolic:
            formatted += f"\nBlood Pressure: {case.vital_signs.blood_pressure_systolic}/{case.vital_signs.blood_pressure_diastolic} mmHg"
        
        if case.symptoms:
            formatted += f"\nSymptoms: {', '.join(case.symptoms)}"
        
        if case.lab_results:
            labs = []
            if case.lab_results.platelets:
                labs.append(f"Platelets: {case.lab_results.platelets}")
            if case.lab_results.proteinuria:
                labs.append(f"Proteinuria: {case.lab_results.proteinuria}")
            if case.lab_results.hemoglobin:
                labs.append(f"Hemoglobin: {case.lab_results.hemoglobin}")
            if labs:
                formatted += f"\nLab Results: {'; '.join(labs)}"
        
        if case.medical_history:
            formatted += f"\nMedical History: {', '.join(case.medical_history)}"
        
        if case.additional_notes:
            formatted += f"\nAdditional Notes: {case.additional_notes}"
        
        return formatted
    
    def _parse_response(self, response: str, retrieved_chunks: list) -> DiagnosisResponse:
        diagnoses = []
        explanation = "Unable to parse response"
        
        if "DIAGNOSES:" in response:
            diag_section = response.split("EXPLANATION:")[0] if "EXPLANATION:" in response else response
            diag_lines = diag_section.replace("DIAGNOSES:", "").strip().split("\n")
            
            current_diagnosis = None
            for line in diag_lines:
                if line.strip().startswith("-"):
                    line_clean = line.strip("- ").strip()
                    if "Confidence:" in line_clean:
                        parts = line_clean.split("Confidence:")
                        condition = parts[0].strip()
                        confidence = parts[1].strip().split("\n")[0].strip()
                        confidence = confidence.replace(")", "").strip()
                        if confidence not in ["High", "Moderate", "Low"]:
                            confidence = "Moderate"
                        
                        current_diagnosis = Diagnosis(
                            condition=condition,
                            confidence=confidence,
                            supporting_evidence=[]
                        )
                        diagnoses.append(current_diagnosis)
                elif line.strip() and current_diagnosis and "Evidence:" in line:
                    evidence = line.strip().replace("Evidence:", "").strip()
                    current_diagnosis.supporting_evidence.append(evidence)
        
        if "EXPLANATION:" in response:
            explanation = response.split("EXPLANATION:")[1].strip()
            if "DISCLAIMER:" in explanation:
                explanation = explanation.split("DISCLAIMER:")[0].strip()
        
        guideline_sources = []
        for chunk in retrieved_chunks[:3]:
            guideline_sources.append(
                GuidelineSource(
                    source=chunk.get('source', 'Unknown'),
                    section=f"Section {chunk.get('section', 'N/A')}",
                    relevance_score=chunk.get('relevance_score', 0.0),
                    excerpt=chunk.get('text', '')[:200]
                )
            )
        
        return DiagnosisResponse(
            case_id=None,
            timestamp=datetime.now(),
            diagnoses=diagnoses if diagnoses else [
                Diagnosis(condition="Unable to determine", confidence="Low", supporting_evidence=[])
            ],
            summary_explanation=explanation[:1000],
            guideline_sources=guideline_sources
        )
    
    async def process(self, case: PatientCase) -> DiagnosisResponse:
        case_text = self._format_patient_case(case)
        logger.info(f"Processing case: {case.case_id}")
        
        retrieval_result = self.retriever.retrieve_with_context(case_text)
        
        prompt = self.generator.format_prompt(
            patient_case=case_text,
            context=retrieval_result['context_text']
        )
        
        response = self.generator.generate(prompt)
        result = self._parse_response(response, retrieval_result['chunks'])
        result.case_id = case.case_id
        
        logger.info(f"Successfully processed case {case.case_id}")
        return result
EOF

# ============================================
# APP/RAG/__INIT__.PY
# ============================================
cat > app/rag/__init__.py << 'EOF'
# RAG module
EOF

# ============================================
# APP/SERVICES/ORCHESTRATOR.PY
# ============================================
cat > app/services/orchestrator.py << 'EOF'
from typing import Optional
import time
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
    def __init__(self):
        self.indexer = None
        self.pipeline = None
        self.start_time = time.time()
        self.guidelines_loaded = []
    
    async def initialize(self):
        logger.info("Initializing AI Agent orchestrator...")
        self.indexer = GuidelineIndexer()
        
        if not self.indexer.load_existing_index():
            logger.info("No existing index found. Will need to load guidelines.")
        
        retriever = RetrieverService(self.indexer)
        generator = GeneratorService()
        self.pipeline = RAGPipeline(retriever, generator)
        
        logger.info("Orchestrator initialized successfully")
    
    async def load_guidelines(self) -> bool:
        try:
            logger.info("Loading guidelines...")
            documents = GuidelineLoader.load_all_guidelines()
            chunker = GuidelineChunker()
            chunks = chunker.chunk_all_documents(documents)
            self.indexer.index_chunks(chunks)
            self.guidelines_loaded = list(set([doc['metadata']['source'] for doc in documents]))
            logger.info(f"Successfully loaded {len(self.guidelines_loaded)} guideline sources")
            return True
        except KnowledgeBaseException as e:
            logger.error(f"Failed to load guidelines: {e}")
            return False
    
    async def process_case(self, case: PatientCase) -> Optional[DiagnosisResponse]:
        if not self.pipeline:
            logger.error("Pipeline not initialized")
            return None
        return await self.pipeline.process(case)
    
    async def get_health_status(self) -> HealthResponse:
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
EOF

# ============================================
# APP/SERVICES/__INIT__.PY
# ============================================
cat > app/services/__init__.py << 'EOF'
# Services module
EOF

# ============================================
# APP/UTILS/HELPERS.PY
# ============================================
cat > app/utils/helpers.py << 'EOF'
import hashlib
import json
from typing import Any, Dict

def generate_case_hash(case_data: Dict[str, Any]) -> str:
    """Generate a unique hash for a patient case"""
    case_str = json.dumps(case_data, sort_keys=True)
    return hashlib.md5(case_str.encode()).hexdigest()[:16]

def extract_guideline_citations(text: str) -> list:
    """Extract guideline citations from text"""
    citations = []
    sources = ["WHO", "NICE", "ACOG", "ADA", "FIGO", "RCOG"]
    for source in sources:
        if source in text:
            citations.append(source)
    return list(set(citations))
EOF

# ============================================
# APP/UTILS/__INIT__.PY
# ============================================
cat > app/utils/__init__.py << 'EOF'
# Utils module
EOF

# ============================================
# APP/MAIN.PY
# ============================================
cat > app/main.py << 'EOF'
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from app.schemas.request import PatientCase
from app.schemas.response import DiagnosisResponse, HealthResponse
from app.services.orchestrator import OrchestratorService
from app.core.logger import logger
from app.core.exceptions import AIAgentException

orchestrator = OrchestratorService()

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting High-Risk Pregnancy AI Agent...")
    await orchestrator.initialize()
    yield
    logger.info("Shutting down AI Agent...")

app = FastAPI(
    title="High-Risk Pregnancy AI Agent",
    description="Explainable AI for high-risk pregnancy management using RAG and clinical guidelines",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/", tags=["Health"])
async def root():
    return {
        "service": "High-Risk Pregnancy AI Agent",
        "version": "1.0.0",
        "status": "running",
        "documentation": "/docs"
    }

@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check():
    return await orchestrator.get_health_status()

@app.post("/load-guidelines", tags=["Admin"])
async def load_guidelines():
    success = await orchestrator.load_guidelines()
    if success:
        return {"message": "Guidelines loaded successfully", "sources": orchestrator.guidelines_loaded}
    raise HTTPException(status_code=500, detail="Failed to load guidelines")

@app.post("/analyze", response_model=DiagnosisResponse, tags=["Clinical"])
async def analyze_case(case: PatientCase):
    try:
        if not orchestrator.pipeline:
            raise HTTPException(status_code=503, detail="AI Agent not fully initialized")
        
        result = await orchestrator.process_case(case)
        if not result:
            raise HTTPException(status_code=500, detail="Processing failed")
        
        return result
    except AIAgentException as e:
        logger.error(f"Error processing case: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(status_code=500, content={"detail": "An unexpected error occurred"})
EOF

# ============================================
# APP/__INIT__.PY
# ============================================
cat > app/__init__.py << 'EOF'
# High-Risk Pregnancy AI Agent
__version__ = "1.0.0"
EOF

# ============================================
# SCRIPTS/INGEST_GUIDELINES.PY
# ============================================
cat > scripts/ingest_guidelines.py << 'EOF'
#!/usr/bin/env python3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.knowledge.loader import GuidelineLoader
from app.knowledge.chunker import GuidelineChunker
from app.knowledge.indexer import GuidelineIndexer
from app.core.logger import logger

async def main():
    logger.info("Starting guideline ingestion...")
    
    try:
        documents = GuidelineLoader.load_all_guidelines()
        logger.info(f"Loaded {len(documents)} documents")
        
        chunker = GuidelineChunker()
        chunks = chunker.chunk_all_documents(documents)
        logger.info(f"Created {len(chunks)} chunks")
        
        indexer = GuidelineIndexer()
        indexer.index_chunks(chunks)
        
        logger.info("✅ Ingestion completed successfully!")
        
    except Exception as e:
        logger.error(f"❌ Ingestion failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
EOF

# ============================================
# SCRIPTS/SETUP.SH
# ============================================
cat > scripts/setup.sh << 'EOF'
#!/bin/bash
set -e

echo "Setting up High-Risk Pregnancy AI Agent..."
echo "=========================================="

echo "📦 Creating virtual environment..."
python3 -m venv venv
source venv/bin/activate

echo "📦 Upgrading pip..."
pip install --upgrade pip

echo "📦 Installing Python packages..."
pip install -r requirements.txt

echo "🦙 Setting up Ollama..."
if ! command -v ollama &> /dev/null; then
    echo "Installing Ollama..."
    curl -fsSL https://ollama.com/install.sh | sh
fi

echo "🦙 Pulling TinyLlama model (this may take a few minutes)..."
ollama pull tinyllama:latest

echo "📁 Creating directories..."
mkdir -p data/guidelines data/sample_cases logs

echo "📄 Creating sample guidelines placeholder..."
cat > data/guidelines/README.md << 'EOF'
# Place your guideline PDFs here

Supported sources:
- WHO (World Health Organization)
- NICE (National Institute for Health and Care Excellence)
- ACOG (American College of Obstetricians and Gynecologists)
- ADA (American Diabetes Association)
EOF

echo "📋 Creating sample test case..."
cat > data/sample_cases/test_case_1.json << 'EOF'
{
  "case_id": "TEST001",
  "demographics": {
    "age": 34,
    "gestational_weeks": 32,
    "parity": "G2P1"
  },
  "vital_signs": {
    "blood_pressure_systolic": 165,
    "blood_pressure_diastolic": 105
  },
  "symptoms": ["severe headache", "visual disturbances"],
  "lab_results": {
    "platelets": 95000,
    "proteinuria": "+3"
  },
  "medical_history": ["chronic hypertension"]
}
EOF

chmod +x scripts/*.py

echo ""
echo "✅ Setup completed successfully!"
echo ""
echo "Next steps:"
echo "1. Add your guideline PDFs to: data/guidelines/"
echo "2. Run ingestion: python scripts/ingest_guidelines.py"
echo "3. Start the server: ./scripts/run.sh"
EOF

# ============================================
# SCRIPTS/RUN.SH
# ============================================
cat > scripts/run.sh << 'EOF'
#!/bin/bash
source venv/bin/activate
export PYTHONPATH="${PYTHONPATH}:${PWD}"
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload --log-level info
EOF

# ============================================
# TESTS/TEST_API.PY
# ============================================
cat > tests/test_api.py << 'EOF'
import pytest
import httpx
import asyncio

BASE_URL = "http://localhost:8000"

@pytest.mark.asyncio
async def test_health_check():
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"

@pytest.mark.asyncio
async def test_analyze_case():
    case = {
        "case_id": "TEST001",
        "demographics": {
            "age": 34,
            "gestational_weeks": 32,
            "parity": "G2P1"
        },
        "vital_signs": {
            "blood_pressure_systolic": 165,
            "blood_pressure_diastolic": 105
        },
        "symptoms": ["severe headache", "visual disturbances"],
        "lab_results": {
            "platelets": 95000,
            "proteinuria": "+3"
        },
        "medical_history": ["chronic hypertension"]
    }
    
    async with httpx.AsyncClient() as client:
        response = await client.post(f"{BASE_URL}/analyze", json=case)
        assert response.status_code == 200
        data = response.json()
        assert "diagnoses" in data

def run_tests():
    asyncio.run(test_health_check())
    asyncio.run(test_analyze_case())
    print("✅ All tests passed!")

if __name__ == "__main__":
    run_tests()
EOF

# ============================================
# MAKEFILE
# ============================================
cat > Makefile << 'EOF'
.PHONY: setup install ingest run test clean

setup:
	./scripts/setup.sh

install:
	pip install -r requirements.txt

ingest:
	python scripts/ingest_guidelines.py

run:
	./scripts/run.sh

test:
	python tests/test_api.py

clean:
	rm -rf chroma_db/*
	rm -rf logs/*
	find . -type d -name "__pycache__" -exec rm -rf {} +
EOF

# ============================================
# README.MD
# ============================================
cat > README.md << 'EOF'
# High-Risk Pregnancy AI Agent

An explainable AI agent for high-risk pregnancy management using RAG (Retrieval-Augmented Generation) with TinyLlama.

## Quick Start

```bash
# 1. Run setup (one time)
make setup

# 2. Add your guideline PDFs to data/guidelines/

# 3. Ingest guidelines
make ingest

# 4. Start the server
make run

# 5. Test (in another terminal)
make test