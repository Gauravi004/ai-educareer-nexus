"""
Attendance API Routes

POST /attendance/mark-face        → Mark attendance via webcam face recognition
POST /attendance/mark-manual      → Teacher manually marks attendance
GET  /attendance/{course_id}      → Get attendance records for a course
GET  /attendance/student/{id}     → Get a student's attendance summary
GET  /attendance/stats/{course_id}→ Attendance statistics dashboard
"""

import io
from datetime import datetime
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_db, require_role
from app.models.models import AttendanceRecord, FaceEncoding, Student
from app.schemas.schemas import (
    AttendanceMarkResponse, AttendanceRecord as AttendanceRecordSchema,
    AttendanceStats, FaceMarkRequest,
)
from app.services.ai.face_recognition import FaceRecognitionService
from app.core.config import settings

router = APIRouter()


@router.post("/mark-face", response_model=AttendanceMarkResponse)
async def mark_attendance_face(
    image: UploadFile = File(..., description="Webcam snapshot (JPEG/PNG)"),
    course_id: UUID = Form(...),
    db: AsyncSession = Depends(get_db),
):
    """
    Webcam-based attendance marking using FaceNet face recognition.
    Steps:
      1. Liveness check (anti-spoofing)
      2. Face embedding extraction
      3. Match against enrolled students
      4. Record attendance if confidence ≥ threshold
    """
    # ── Read image bytes ───────────────────────────────────────────
    image_bytes = await image.read()
    if len(image_bytes) > settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Image too large")

    # ── Step 1: Liveness detection ─────────────────────────────────
    is_live, liveness_score = FaceRecognitionService.detect_liveness(image_bytes)
    if not is_live:
        return AttendanceMarkResponse(
            success=False,
            message="Liveness check failed. Please ensure you are physically present.",
            liveness_score=liveness_score,
        )

    # ── Step 2: Extract face embedding ─────────────────────────────
    embedding = FaceRecognitionService.extract_embedding(image_bytes)
    if embedding is None:
        return AttendanceMarkResponse(
            success=False,
            message="No face detected in the image. Please face the camera directly.",
        )

    # ── Step 3: Load stored encodings for enrolled students ────────
    from sqlalchemy import select, join
    from app.models.models import Enrollment, FaceEncoding

    stmt = (
        select(FaceEncoding)
        .join(Student, FaceEncoding.student_id == Student.id)
        .join(Enrollment, Enrollment.student_id == Student.id)
        .where(Enrollment.course_id == course_id, Enrollment.status == "active")
    )
    result = await db.execute(stmt)
    face_encodings = result.scalars().all()

    if not face_encodings:
        raise HTTPException(
            status_code=404,
            detail="No enrolled students with registered faces found for this course"
        )

    stored = [{"student_id": str(fe.student_id), "encoding": fe.encoding} for fe in face_encodings]

    # ── Step 4: Match identity ─────────────────────────────────────
    match = FaceRecognitionService.match_identity(
        embedding, stored, threshold=settings.FACE_RECOGNITION_THRESHOLD
    )

    if not match:
        return AttendanceMarkResponse(
            success=False,
            message="Face not recognized. Please register your face or contact the teacher.",
            liveness_score=liveness_score,
        )

    student_id, confidence = match

    # ── Step 5: Record attendance ──────────────────────────────────
    today = datetime.now().date()
    existing_stmt = select(AttendanceRecord).where(
        AttendanceRecord.student_id == student_id,
        AttendanceRecord.course_id == course_id,
        # Check same date (date part only)
    )
    # Upsert logic: mark present
    record = AttendanceRecord(
        student_id       = student_id,
        course_id        = course_id,
        date             = datetime.now(),
        status           = "present",
        marked_by        = "face_recognition",
        confidence_score = confidence,
        liveness_score   = liveness_score,
    )
    db.add(record)
    await db.commit()

    # Fetch student name for response
    student = await db.get(Student, student_id)

    return AttendanceMarkResponse(
        success=True,
        student_id=student_id,
        student_name=student.full_name if student else "Unknown",
        message=f"✅ Attendance marked for {student.full_name if student else student_id}",
        confidence_score=confidence,
        liveness_score=liveness_score,
        timestamp=datetime.now(),
    )


@router.post("/register-face/{student_id}")
async def register_face(
    student_id: UUID,
    image: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Register a student's face for future recognition."""
    image_bytes = await image.read()

    embedding = FaceRecognitionService.extract_embedding(image_bytes)
    if embedding is None:
        raise HTTPException(status_code=422, detail="No face detected in image")

    face_enc = FaceEncoding(
        student_id  = student_id,
        encoding    = embedding,
        is_primary  = True,
    )
    db.add(face_enc)
    await db.commit()

    return {"success": True, "message": "Face registered successfully"}


@router.post("/mark-manual")
async def mark_manual_attendance(
    course_id: UUID = Form(...),
    student_id: UUID = Form(...),
    status: str = Form(...),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("teacher", "admin")),
):
    """Teacher manually marks attendance for a student."""
    valid_statuses = {"present", "absent", "late", "excused"}
    if status not in valid_statuses:
        raise HTTPException(status_code=422, detail=f"Status must be one of: {valid_statuses}")

    record = AttendanceRecord(
        student_id = student_id,
        course_id  = course_id,
        date       = datetime.now(),
        status     = status,
        marked_by  = "manual",
    )
    db.add(record)
    await db.commit()
    return {"success": True, "message": f"Attendance marked as {status}"}


@router.get("/stats/{course_id}", response_model=AttendanceStats)
async def get_attendance_stats(
    course_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("teacher", "admin")),
):
    """
    Attendance statistics for a course:
    - Overall attendance rate
    - Per-student breakdown
    - Trend over time
    """
    from sqlalchemy import func, select
    from app.models.models import Enrollment

    # Count total sessions
    total_sessions_result = await db.execute(
        select(func.count(func.distinct(AttendanceRecord.date)))
        .where(AttendanceRecord.course_id == course_id)
    )
    total_sessions = total_sessions_result.scalar() or 1

    # Count enrolled students
    enrolled_result = await db.execute(
        select(func.count(Enrollment.id))
        .where(Enrollment.course_id == course_id, Enrollment.status == "active")
    )
    enrolled_count = enrolled_result.scalar() or 0

    # Per-status counts
    status_result = await db.execute(
        select(AttendanceRecord.status, func.count(AttendanceRecord.id))
        .where(AttendanceRecord.course_id == course_id)
        .group_by(AttendanceRecord.status)
    )
    status_counts = {row[0]: row[1] for row in status_result}

    total = sum(status_counts.values()) or 1
    present_count = status_counts.get("present", 0) + status_counts.get("late", 0)
    attendance_rate = round(present_count / total * 100, 1)

    return AttendanceStats(
        course_id       = str(course_id),
        total_sessions  = total_sessions,
        enrolled_count  = enrolled_count,
        attendance_rate = attendance_rate,
        present_count   = status_counts.get("present", 0),
        absent_count    = status_counts.get("absent", 0),
        late_count      = status_counts.get("late", 0),
        excused_count   = status_counts.get("excused", 0),
    )
