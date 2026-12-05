from pydantic import BaseModel, Field, model_validator, ConfigDict
from typing import Optional, Literal
from datetime import date

from app.schemas.participant import ParticipantOut
from app.schemas.trainer import TrainerOut


class TrainingReportSchema(BaseModel):
    summary: str = Field(..., min_length=1, max_length=10000)
    challenges: str = Field(default="", max_length=10000)
    recommendations: str = Field(default="", max_length=10000)


class SessionCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=300)
    program_id: Optional[str] = Field(None, min_length=1, max_length=100)
    county: str = Field(..., min_length=2, max_length=100)
    facility: str = Field(..., min_length=2, max_length=300)
    venue: Optional[str] = Field(None, max_length=300)
    funding_source: Optional[str] = Field(None, max_length=200)
    sponsor_id: Optional[str] = Field(None, max_length=100)
    start_date: date
    end_date: date
    status: Literal["UPCOMING", "IN_PROGRESS"] = "UPCOMING"

    @model_validator(mode="after")
    def validate_date_range(self) -> "SessionCreate":
        if self.start_date > self.end_date:
            raise ValueError("start_date must be before or equal to end_date.")
        return self


class SessionUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=3, max_length=300)
    program_id: Optional[str] = Field(None, min_length=1, max_length=100)
    county: Optional[str] = Field(None, min_length=2, max_length=100)
    facility: Optional[str] = Field(None, min_length=2, max_length=300)
    venue: Optional[str] = Field(None, max_length=300)
    funding_source: Optional[str] = Field(None, max_length=200)
    sponsor_id: Optional[str] = Field(None, max_length=100)
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    status: Optional[Literal["UPCOMING", "IN_PROGRESS"]] = None


class RejectSessionRequest(BaseModel):
    note: str = Field(..., min_length=1, max_length=2000)


class RejectReportRequest(BaseModel):
    note: str = Field(..., min_length=1, max_length=2000)


class SessionOut(BaseModel):
    id: str
    title: str
    created_by: Optional[str] = None
    program_id: Optional[str] = None
    program_code: Optional[str] = None
    program_name: Optional[str] = None
    county: str
    facility: str
    venue: Optional[str] = None
    funding_source: Optional[str] = None
    sponsor_id: Optional[str] = None
    sponsor_name: Optional[str] = None
    trainee_count: int
    start_date: date
    end_date: date
    status: str
    approval_status: str
    approval_note: Optional[str] = None
    approved_by: Optional[str] = None
    approved_by_name: Optional[str] = None
    report_summary: Optional[str] = None
    report_challenges: Optional[str] = None
    report_recommendations: Optional[str] = None
    report_submitted_at: Optional[date] = None
    report_approval_status: str
    report_approval_note: Optional[str] = None
    report_approved_by: Optional[str] = None
    report_approved_by_name: Optional[str] = None
    certificates_issued: bool
    certificates_signed: bool = False
    participants: list[ParticipantOut] = []
    trainers: list[TrainerOut] = []

    model_config = ConfigDict(from_attributes=True)


class SessionSummary(BaseModel):
    """List DTO — no nested participants/trainers (load those via GET /sessions/{id})."""
    id: str
    title: str
    program_id: Optional[str] = None
    program_code: Optional[str] = None
    program_name: Optional[str] = None
    county: str
    facility: str
    venue: Optional[str] = None
    funding_source: Optional[str] = None
    sponsor_id: Optional[str] = None
    sponsor_name: Optional[str] = None
    trainee_count: int
    start_date: date
    end_date: date
    status: str
    approval_status: str
    approval_note: Optional[str] = None
    approved_by: Optional[str] = None
    approved_by_name: Optional[str] = None
    report_submitted_at: Optional[date] = None
    report_approval_status: str
    report_approved_by: Optional[str] = None
    report_approved_by_name: Optional[str] = None
    certificates_issued: bool
    certificates_signed: bool = False

    model_config = ConfigDict(from_attributes=True)
