from typing import List, Optional

from pydantic import BaseModel, Field


class PatientMetadata(BaseModel):
    age: Optional[int] = Field(None, description="Approximate age of the patient")
    sex: Optional[str] = Field(None, description="Sex of the patient")


class GeneratedReport(BaseModel):
    summary: str
    strengths: List[str]
    problems: List[str]
    hypotheses: List[str]
    recommendations: List[str]
    raw_report: str
    disclaimer: str


class AnalyzeResponse(BaseModel):
    extracted_text: str
    metadata: Optional[PatientMetadata]
    report: GeneratedReport
