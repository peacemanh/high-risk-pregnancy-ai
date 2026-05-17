from typing import List
from pathlib import Path

from app.schemas.request import PatientCase
from app.schemas.response import Diagnosis, DiagnosisResponse, GuidelineSource
from app.rag.retriever import RetrieverService
from app.rag.generator import GeneratorService
from app.core.logger import logger
from datetime import datetime
import re


class RAGPipeline:
    def __init__(self, retriever: RetrieverService, generator: GeneratorService):
        self.retriever = retriever
        self.generator = generator

    # ============================================================
    # LOAD PROMPT
    # ============================================================
    def load_prompt(self) -> str:
        path = Path("app/prompts/antenatal_diagnosis_prompt.txt")

        if not path.exists():
            raise FileNotFoundError(f"Prompt file not found: {path}")

        return path.read_text(encoding="utf-8")

    async def process(self, case: PatientCase) -> DiagnosisResponse:
        logger.info(f"Processing case: {case.case_id}")

        # ============================================================
        # STEP 1: RETRIEVE GUIDELINES
        # ============================================================
        retrieval_result = self.retriever.retrieve_with_context(case.case_text)

        has_guidelines = len(retrieval_result["chunks"]) > 0

        context_for_llm = (
            retrieval_result["context_text"]
            if has_guidelines
            else "No specific guidelines retrieved."
        )

        # ============================================================
        # STEP 2: BUILD PROMPT
        # ============================================================
        template = self.load_prompt()

        prompt = template.format(
            context=context_for_llm,
            case_text=case.case_text
        )

        # ============================================================
        # STEP 3: LLM CALL
        # ============================================================
        llm_response = self.generator.generate(prompt)
        logger.info(f"LLM Response:\n{llm_response}")

        # ============================================================
        # STEP 4: PARSE DIAGNOSES (BLOCK-BASED)
        # ============================================================
        diagnosis_objects: List[Diagnosis] = []

        blocks = llm_response.split("Diagnosis/Condition:")

        def normalize_confidence(value: str) -> str:
            v = value.strip().lower()

            if v == "high":
                return "High"
            if v in ["moderate", "medium"]:
                return "Moderate"
            if v == "low":
                return "Low"

            return "Low"

        for block in blocks[1:]:  # skip empty first part

            try:
                lines = block.strip().split("\n")

                condition = lines[0].strip() if lines else ""

                confidence = ""
                explanation_parts = []
                source = ""

                for line in lines[1:]:
                    line = line.strip()

                    if line.startswith("Confidence:"):
                        confidence = line.replace("Confidence:", "").strip()

                    elif line.startswith("Explanation:"):
                        explanation_parts.append(
                            line.replace("Explanation:", "").strip()
                        )

                    elif line.startswith("Source:"):
                        source = line.replace("Source:", "").strip()

                    else:
                        if line:
                            explanation_parts.append(line)

                diagnosis_objects.append(
                    Diagnosis(
                        condition=condition,
                        confidence=normalize_confidence(confidence),
                        supporting_evidence=[
                            " ".join(explanation_parts) + f" | Source: {source}"
                        ]
                    )
                )

            except Exception as e:
                logger.warning(f"Failed parsing block: {e}")
                continue

        # ============================================================
        # FALLBACK SAFETY
        # ============================================================
        if not diagnosis_objects:
            diagnosis_objects.append(
                Diagnosis(
                    condition="Unable to determine diagnosis",
                    confidence="Low",
                    supporting_evidence=["Parsing failed or invalid output"]
                )
            )

        # ============================================================
        # STEP 5: RETURN ORDER (PRIMARY FIRST ASSUMED BY MODEL)
        # ============================================================
        # No re-ranking needed if model follows prompt correctly

        # ============================================================
        # STEP 6: GUIDELINES (GLOBAL ONLY)
        # ============================================================
        sources: List[GuidelineSource] = []

        if has_guidelines:
            for chunk in retrieval_result["chunks"][:5]:
                sources.append(
                    GuidelineSource(
                        source=chunk.get("source", "Unknown"),
                        section=chunk.get("section", "Unknown"),
                        relevance_score=chunk.get("relevance_score", 0.0),
                        excerpt=chunk.get("text", "")[:300]
                    )
                )
        else:
            sources.append(
                GuidelineSource(
                    source="Internal Knowledge",
                    section="No guidelines available",
                    relevance_score=0.0,
                    excerpt="No external guidelines retrieved"
                )
            )

        # ============================================================
        # STEP 7: RESPONSE
        # ============================================================
        return DiagnosisResponse(
            case_id=case.case_id,
            timestamp=datetime.now(),
            diagnoses=diagnosis_objects,
            summary_explanation="",  # intentionally removed
            guideline_sources=sources
        )