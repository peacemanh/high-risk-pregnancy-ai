from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class PatientCase(BaseModel):
    case_id: Optional[str] = None
    case_text: str = Field(..., description="Free text description of the patient case")
    timestamp: Optional[datetime] = datetime.now()
    
    class Config:
        json_schema_extra = {
            "example": {
                "case_id": "HRP001",
                "case_text": "34-year-old G2P1 at 32 weeks gestation with chronic hypertension. Presents with severe headache, visual disturbances, and epigastric pain. BP 165/105, platelets 95,000, proteinuria +3."
            }
        }