from pydantic import BaseModel
from typing import Optional, List


# =========================================================
# TREND REQUEST
# =========================================================

class TrendRequest(BaseModel):

    patient_id: str

    vital: str

    values: Optional[List[float]] = None


# =========================================================
# SAFETY REQUEST
# =========================================================

class SafetyRequest(BaseModel):

    patient_id: str

    heart_rate: Optional[float] = None

    systolic_bp: Optional[float] = None

    diastolic_bp: Optional[float] = None

    respiratory_rate: Optional[float] = None

    oxygen_saturation: Optional[float] = None

    temperature: Optional[float] = None


# =========================================================
# FEEDBACK REQUEST
# =========================================================

class FeedbackRequest(BaseModel):

    patient_id: str

    recommendation: Optional[str] = None

    clinician_decision: Optional[str] = None

    feedback: Optional[str] = None

    accepted: Optional[bool] = None