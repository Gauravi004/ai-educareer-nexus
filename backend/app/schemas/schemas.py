"""
Pydantic schemas — request validation and response serialization.
"""

from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


# ═══════════════════════════════════════════════════════════════════
# AUTH
# ═══════════════════════════════════════════════════════════════════

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str

class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    role: str = Field(pattern="^(student|teacher|admin)$")
    full_name: Optional[str] = None
    department: Optional[str] = None
    roll_number: Optional[str] = None
    year_of_study: Optional[int] = None
    employee_id: Optional[str] = None

class UserProfile(BaseModel):
    id: str
    email: str
    role: str
    name: str
    profile_id: Optional[str] = None
    is_active: bool


# ═══════════════════════════════════════════════════════════════════
# ATTENDANCE
# ═══════════════════════════════════════════════════════════════════

class AttendanceMarkResponse(BaseModel):
    success: bool
    message: str
    student_id: Optional[str] = None
    student_name: Optional[str] = None
    confidence_score: Optional[float] = None
    liveness_score: Optional[float] = None
    timestamp: Optional[datetime] = None

class AttendanceRecord(BaseModel):
    id: str
    student_id: str
    course_id: str
    date: datetime
    status: str
    marked_by: str
    confidence_score: Optional[float] = None

    class Config:
        from_attributes = True

class AttendanceStats(BaseModel):
    course_id: str
    total_sessions: int
    enrolled_count: int
    attendance_rate: float
    present_count: int
    absent_count: int
    late_count: int
    excused_count: int

class FaceMarkRequest(BaseModel):
    image_base64: str    # Base64 encoded webcam snapshot
    course_id: str


# ═══════════════════════════════════════════════════════════════════
# ENGAGEMENT
# ═══════════════════════════════════════════════════════════════════

class FrameAnalysisRequest(BaseModel):
    image_base64: str
    current_quiz_score: Optional[float] = None
    current_participation_score: Optional[float] = None

class FrameAnalysisResponse(BaseModel):
    emotion_score: float
    attention_score: float
    overall_score: float
    dominant_emotions: dict
    is_low_engagement: bool
    alert_reason: Optional[str] = None
    timestamp: datetime

class QuizSubmitRequest(BaseModel):
    engagement_record_id: Optional[str] = None
    question_text: str
    response_text: str
    expected_answer: Optional[str] = None

class QuizSubmitResponse(BaseModel):
    success: bool
    clarity_score: float
    sentiment: str
    feedback: str

class SessionEndRequest(BaseModel):
    student_id: str
    course_id: str
    duration_minutes: int
    frame_scores: list[dict]       # [{emotion_score, attention_score}]
    quiz_score: Optional[float] = None
    participation_score: Optional[float] = None
    nlp_scores: Optional[list[float]] = None
    alerts_triggered: Optional[int] = 0

class EngagementSummary(BaseModel):
    record_id: str
    overall_score: float
    emotion_score: float
    attention_score: float
    quiz_score: float
    participation_score: float
    nlp_clarity_score: float
    session_date: datetime


# ═══════════════════════════════════════════════════════════════════
# JOBS
# ═══════════════════════════════════════════════════════════════════

class JobListingSchema(BaseModel):
    id: str
    title: str
    company: str
    location: Optional[str] = None
    job_type: str
    description: Optional[str] = None
    required_skills: Optional[list[str]] = None
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    apply_url: Optional[str] = None
    deadline: Optional[datetime] = None

    class Config:
        from_attributes = True

class JobMatchSchema(BaseModel):
    job_id: str
    title: str
    company: str
    location: str
    match_score: float
    matched_skills: list[str]
    missing_skills: list[str]
    salary_range: Optional[str] = None
    job_type: str
    apply_url: Optional[str] = None

class JobRecommendationResponse(BaseModel):
    student_id: str
    matches: list[dict]
    total_jobs_analyzed: int

class CareerPlanResponse(BaseModel):
    student_id: str
    recommended_roles: list[str]
    missing_skills: list[dict]
    learning_resources: list[dict]
    career_roadmap: list[dict]
    top_job_matches: list[dict]
    generated_at: datetime
