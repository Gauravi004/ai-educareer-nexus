"""Student, Teacher, and Admin route stubs."""

from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.core.dependencies import get_current_user, get_db, require_role
from app.models.models import Student, Teacher, Course, EngagementRecord, AttendanceRecord, SkillProfile

# ── Students ──────────────────────────────────────────────────────
students_router = APIRouter()

@students_router.get("/")
async def list_students(db: AsyncSession = Depends(get_db), current_user=Depends(require_role("teacher", "admin"))):
    result = await db.execute(select(Student).limit(100))
    students = result.scalars().all()
    return [{"id": str(s.id), "name": s.full_name, "roll": s.roll_number, "dept": s.department} for s in students]

@students_router.get("/{student_id}/dashboard")
async def student_dashboard(student_id: UUID, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_user)):
    """Aggregated dashboard data for a student."""
    # Attendance rate
    att_result = await db.execute(select(AttendanceRecord).where(AttendanceRecord.student_id == student_id))
    att_records = att_result.scalars().all()
    total = len(att_records)
    present = sum(1 for r in att_records if r.status in ("present", "late"))
    attendance_rate = round(present / total * 100, 1) if total > 0 else 0

    # Avg engagement
    eng_result = await db.execute(select(func.avg(EngagementRecord.overall_score)).where(EngagementRecord.student_id == student_id))
    avg_engagement = round(float(eng_result.scalar() or 0), 1)

    # Skill profile summary
    skill_result = await db.execute(select(SkillProfile).where(SkillProfile.student_id == student_id))
    skill = skill_result.scalar_one_or_none()

    return {
        "student_id": str(student_id),
        "attendance_rate": attendance_rate,
        "total_classes": total,
        "avg_engagement_score": avg_engagement,
        "skill_cluster": skill.cluster_label if skill else "Not profiled",
        "technical_score": skill.technical_knowledge_score if skill else 0,
        "communication_level": skill.communication_level if skill else "Beginner",
    }


# ── Teachers ──────────────────────────────────────────────────────
teachers_router = APIRouter()

@teachers_router.get("/my-courses")
async def get_my_courses(db: AsyncSession = Depends(get_db), current_user=Depends(require_role("teacher"))):
    result = await db.execute(
        select(Course).join(Teacher, Course.teacher_id == Teacher.id)
        .where(Teacher.user_id == current_user.id, Course.is_active == True)
    )
    courses = result.scalars().all()
    return [{"id": str(c.id), "code": c.course_code, "title": c.title, "semester": c.semester} for c in courses]

@teachers_router.get("/analytics/{course_id}")
async def course_analytics(course_id: UUID, db: AsyncSession = Depends(get_db), current_user=Depends(require_role("teacher", "admin"))):
    eng_result = await db.execute(
        select(
            func.avg(EngagementRecord.overall_score).label("avg_score"),
            func.avg(EngagementRecord.attention_score).label("avg_attention"),
            func.avg(EngagementRecord.quiz_score).label("avg_quiz"),
            func.count(EngagementRecord.id).label("session_count"),
        ).where(EngagementRecord.course_id == course_id)
    )
    row = eng_result.one()
    return {
        "course_id": str(course_id),
        "avg_engagement": round(float(row.avg_score or 0), 1),
        "avg_attention": round(float(row.avg_attention or 0), 1),
        "avg_quiz_score": round(float(row.avg_quiz or 0), 1),
        "total_sessions_analyzed": row.session_count,
    }


# ── Admin ─────────────────────────────────────────────────────────
admin_router = APIRouter()

@admin_router.get("/overview")
async def admin_overview(db: AsyncSession = Depends(get_db), current_user=Depends(require_role("admin"))):
    student_count = (await db.execute(select(func.count(Student.id)))).scalar()
    teacher_count = (await db.execute(select(func.count(Teacher.id)))).scalar()
    course_count  = (await db.execute(select(func.count(Course.id)))).scalar()
    avg_eng       = (await db.execute(select(func.avg(EngagementRecord.overall_score)))).scalar()
    return {
        "total_students": student_count,
        "total_teachers": teacher_count,
        "total_courses": course_count,
        "avg_platform_engagement": round(float(avg_eng or 0), 1),
    }

@admin_router.post("/retrain-models")
async def trigger_retrain(current_user=Depends(require_role("admin"))):
    """Trigger background ML model retraining via Celery."""
    from app.core.celery_app import retrain_models_task
    task = retrain_models_task.delay()
    return {"success": True, "task_id": str(task.id), "message": "Model retraining queued"}
