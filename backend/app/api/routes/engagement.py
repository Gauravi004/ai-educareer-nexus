"""
Engagement API Routes

POST /engagement/analyze-frame   → Real-time frame analysis (emotion + attention)
POST /engagement/submit-quiz     → Submit quiz response for NLP analysis
POST /engagement/session-end     → Finalize session, compute aggregate scores
GET  /engagement/{student_id}    → Student's engagement history
GET  /engagement/heatmap/{course}→ Teacher's live engagement heatmap
GET  /engagement/alerts          → Active low-engagement alerts
"""

import base64
from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_db, require_role
from app.models.models import EngagementRecord, QuizResponse
from app.schemas.schemas import (
    FrameAnalysisRequest, FrameAnalysisResponse,
    QuizSubmitRequest, QuizSubmitResponse,
    SessionEndRequest, EngagementSummary,
)
from app.services.ai.engagement import EngagementService

router = APIRouter()


@router.post("/analyze-frame", response_model=FrameAnalysisResponse)
async def analyze_frame(
    request: FrameAnalysisRequest,
    current_user=Depends(get_current_user),
):
    """
    Real-time engagement analysis for a single webcam frame.
    Called every ~5 seconds from the client.
    Returns emotion distribution + attention score for live dashboard.
    """
    # Decode base64 image
    image_bytes = FaceRecognitionServiceFromAI.decode_base64_image(request.image_base64)

    # Analyze emotion via CNN
    emotion_score, emotion_probs = EngagementService.analyze_emotion(image_bytes)

    # Analyze attention via MediaPipe
    attention_score = EngagementService.analyze_attention(image_bytes)

    # Partial engagement score (without quiz/participation data)
    snapshot = EngagementService.compute_engagement_score(
        emotion_score=emotion_score,
        attention_score=attention_score,
        quiz_score=request.current_quiz_score or 50.0,
        participation_score=request.current_participation_score or 50.0,
        nlp_clarity_score=50.0,
    )

    return FrameAnalysisResponse(
        emotion_score=emotion_score,
        attention_score=attention_score,
        overall_score=snapshot.overall_score,
        dominant_emotions=emotion_probs,
        is_low_engagement=snapshot.is_low_engagement,
        alert_reason=snapshot.alert_reason,
        timestamp=datetime.now(),
    )


@router.post("/submit-quiz", response_model=QuizSubmitResponse)
async def submit_quiz_response(
    request: QuizSubmitRequest,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """
    Submit student quiz/poll response.
    Runs BERT NLP analysis to score conceptual clarity.
    """
    clarity_score, sentiment = EngagementService.analyze_text_response(request.response_text)

    # Auto-score if expected answer provided
    is_correct = None
    score = None
    if request.expected_answer:
        # Simple similarity check (can be enhanced with semantic similarity)
        is_correct = request.expected_answer.lower().strip() in request.response_text.lower()
        score = 100.0 if is_correct else 30.0

    response_record = QuizResponse(
        engagement_record_id=request.engagement_record_id,
        question_text=request.question_text,
        response_text=request.response_text,
        is_correct=is_correct,
        score=score,
        nlp_sentiment=sentiment,
        nlp_confidence=0.85,
        conceptual_clarity=clarity_score,
    )
    db.add(response_record)
    await db.commit()

    return QuizSubmitResponse(
        success=True,
        clarity_score=clarity_score,
        sentiment=sentiment,
        feedback=_generate_feedback(clarity_score, sentiment),
    )


@router.post("/session-end", response_model=EngagementSummary)
async def finalize_session(
    request: SessionEndRequest,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """
    Called at the end of a class session to aggregate all frame analyses
    and quiz responses into a final EngagementRecord.
    """
    # Average all frame scores
    frame_data = request.frame_scores  # List of {emotion, attention} dicts
    avg_emotion    = sum(f["emotion_score"] for f in frame_data) / len(frame_data) if frame_data else 50
    avg_attention  = sum(f["attention_score"] for f in frame_data) / len(frame_data) if frame_data else 50

    # Quiz performance
    avg_quiz = request.quiz_score or 50.0
    participation = request.participation_score or 50.0

    # NLP clarity average from quiz responses
    quiz_responses = request.nlp_scores or []
    avg_nlp = sum(quiz_responses) / len(quiz_responses) if quiz_responses else 50.0

    # Compute final score
    snapshot = EngagementService.compute_engagement_score(
        emotion_score=avg_emotion,
        attention_score=avg_attention,
        quiz_score=avg_quiz,
        participation_score=participation,
        nlp_clarity_score=avg_nlp,
    )

    # Persist EngagementRecord
    record = EngagementRecord(
        student_id         = request.student_id,
        course_id          = request.course_id,
        session_date       = datetime.now(),
        duration_minutes   = request.duration_minutes,
        emotion_score      = avg_emotion,
        attention_score    = avg_attention,
        quiz_score         = avg_quiz,
        participation_score= participation,
        nlp_clarity_score  = avg_nlp,
        overall_score      = snapshot.overall_score,
        alerts_triggered   = request.alerts_triggered or 0,
    )
    db.add(record)
    await db.commit()
    await db.refresh(record)

    return EngagementSummary(
        record_id          = str(record.id),
        overall_score      = snapshot.overall_score,
        emotion_score      = avg_emotion,
        attention_score    = avg_attention,
        quiz_score         = avg_quiz,
        participation_score= participation,
        nlp_clarity_score  = avg_nlp,
        session_date       = record.session_date,
    )


@router.get("/heatmap/{course_id}")
async def get_engagement_heatmap(
    course_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("teacher", "admin")),
):
    """
    Returns live engagement matrix for teacher dashboard.
    Format: [{student_id, student_name, current_score, alert}]
    """
    from sqlalchemy import select, func
    from app.models.models import Student, Enrollment

    # Get latest engagement score per student
    stmt = (
        select(
            Student.id,
            Student.full_name,
            func.avg(EngagementRecord.overall_score).label("avg_score"),
            func.max(EngagementRecord.alerts_triggered).label("alerts"),
        )
        .join(Enrollment, Enrollment.student_id == Student.id)
        .outerjoin(
            EngagementRecord,
            (EngagementRecord.student_id == Student.id) &
            (EngagementRecord.course_id == course_id)
        )
        .where(Enrollment.course_id == course_id, Enrollment.status == "active")
        .group_by(Student.id, Student.full_name)
        .order_by(func.avg(EngagementRecord.overall_score).asc())
    )
    result = await db.execute(stmt)
    rows = result.all()

    return {
        "heatmap": [
            {
                "student_id": str(r.id),
                "student_name": r.full_name,
                "engagement_score": round(float(r.avg_score or 50), 1),
                "is_alert": (r.avg_score or 50) < 40,
                "alerts_count": r.alerts or 0,
            }
            for r in rows
        ]
    }


def _generate_feedback(clarity_score: float, sentiment: str) -> str:
    if clarity_score >= 70:
        return "Excellent answer! Great conceptual clarity."
    elif clarity_score >= 50:
        return "Good attempt. Try to be more specific in your explanation."
    else:
        return "Review the topic again. Ask your teacher for clarification."


# Import here to avoid circular import
from app.services.ai.face_recognition import FaceRecognitionService as FaceRecognitionServiceFromAI
