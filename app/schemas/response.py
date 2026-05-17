from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

class GuidelineSource(BaseModel):
    source: str
    section: Optional[str] = None
    relevance_score: float
    excerpt: str

class Diagnosis(BaseModel):
    condition: str
    confidence: str = Field(..., pattern=r'^(High|Moderate|Low)$')
    supporting_evidence: List[str]

class DiagnosisResponse(BaseModel):
    case_id: Optional[str]
    timestamp: datetime
    diagnoses: List[Diagnosis]
    summary_explanation: str
    guideline_sources: List[GuidelineSource]
    disclaimer: str = "This is an AI-assisted analysis. Always verify with clinical judgment."

class HealthResponse(BaseModel):
    status: str
    version: str
    chroma_db_ready: bool
    ollama_ready: bool
    guidelines_loaded: List[str]
    uptime_seconds: float