from app.schemas.schemas import (
    Token, UserCreate, UserProfile,
    AttendanceMarkResponse, AttendanceRecord, AttendanceStats, FaceMarkRequest,
    FrameAnalysisRequest, FrameAnalysisResponse, QuizSubmitRequest, QuizSubmitResponse,
    SessionEndRequest, EngagementSummary,
    JobListingSchema, JobMatchSchema, JobRecommendationResponse, CareerPlanResponse,
)

# Individual schema module aliases for cleaner imports in routes
from app.schemas import schemas as attendance
from app.schemas import schemas as engagement
from app.schemas import schemas as jobs
from app.schemas import schemas as auth
