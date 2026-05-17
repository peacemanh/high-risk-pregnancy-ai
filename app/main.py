from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.schemas.request import PatientCase
from app.schemas.response import DiagnosisResponse, HealthResponse
from app.services.orchestrator import OrchestratorService
from app.core.logger import logger

# Global orchestrator instance
orchestrator = OrchestratorService()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    logger.info("Starting High-Risk Pregnancy AI Agent...")
    await orchestrator.initialize()
    yield
    logger.info("Shutting down AI Agent...")

# Create FastAPI app
app = FastAPI(
    title="High-Risk Pregnancy AI Agent",
    description="Explainable AI for high-risk pregnancy management using RAG and clinical guidelines",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/", tags=["Health"])
async def root():
    """Root endpoint"""
    return {
        "service": "High-Risk Pregnancy AI Agent",
        "version": "1.0.0",
        "status": "running",
        "documentation": "/docs"
    }

@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check():
    """Health check endpoint"""
    return await orchestrator.get_health_status()

@app.post("/load-guidelines", tags=["Admin"])
async def load_guidelines():
    """Load and index guidelines (admin endpoint)"""
    success = await orchestrator.load_guidelines()
    if success:
        return {"message": "Guidelines loaded successfully", "sources": orchestrator.guidelines_loaded}
    raise HTTPException(status_code=500, detail="Failed to load guidelines")

@app.post("/analyze", response_model=DiagnosisResponse, tags=["Clinical"])
async def analyze_case(case: PatientCase):
    if not orchestrator.pipeline:
        raise HTTPException(status_code=503, detail="AI Agent not initialized")
    
    result = await orchestrator.process_case(case)
    if not result:
        raise HTTPException(status_code=500, detail="Processing failed")
    
    return result