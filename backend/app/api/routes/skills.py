"""
Skills API Routes

GET  /skills/{student_id}         → Get student skill profile
POST /skills/generate/{student_id}→ Trigger ML pipeline to generate profile
GET  /skills/leaderboard          → Class skill rankings
GET  /skills/analytics/{course}   → Course-level skill analytics
"""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_db, require_role
from app.models.models import AttendanceRecord, Course, EngagementRecord, SkillEntry, SkillProfile, Student
from app.services.ai.skill_profiling import SkillProfilingService

router = APIRouter()


@router.get("/{student_id}")
async def get_skill_profile(
    student_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Get a student's complete skill profile with all skill entries."""
    profile_stmt = select(SkillProfile).where(SkillProfile.student_id == student_id)
    profile_result = await db.execute(profile_stmt)
    profile = profile_result.scalar_one_or_none()

    if not profile:
        raise HTTPException(status_code=404, detail="Skill profile not yet generated")

    entries_stmt = select(SkillEntry).where(SkillEntry.skill_profile_id == profile.id)
    entries_result = await db.execute(entries_stmt)
    entries = entries_result.scalars().all()

    return {
        "student_id": str(student_id),
        "cluster_label": profile.cluster_label,
        "learning_style": profile.learning_style,
        "overall_level": profile.cluster_label,
        "technical_knowledge_score": profile.technical_knowledge_score,
        "problem_solving_score": profile.problem_solving_score,
        "conceptual_clarity_score": profile.conceptual_clarity_score,
        "communication_level": profile.communication_level,
        "focus_level": profile.focus_level,
        "last_updated": profile.last_updated,
        "skills": [
            {
                "name": e.skill_name,
                "category": e.category,
                "level": e.level,
                "score": e.score,
            }
            for e in entries
        ],
    }


@router.post("/generate/{student_id}")
async def generate_skill_profile(
    student_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """
    Run the full skill profiling ML pipeline for a student.
    Aggregates all engagement records and computes a skill profile.
    """
    # Load engagement history
    eng_stmt = select(EngagementRecord).where(EngagementRecord.student_id == student_id)
    eng_result = await db.execute(eng_stmt)
    eng_records = eng_result.scalars().all()

    if not eng_records:
        raise HTTPException(
            status_code=422,
            detail="No engagement data found. Student needs at least one class session."
        )

    # Compute attendance rate
    att_stmt = select(AttendanceRecord).where(AttendanceRecord.student_id == student_id)
    att_result = await db.execute(att_stmt)
    att_records = att_result.scalars().all()
    total = len(att_records)
    present = sum(1 for r in att_records if r.status in ("present", "late"))
    attendance_rate = (present / total * 100) if total > 0 else 0

    # Build feature vector
    eng_dicts = [
        {
            "attention_score": r.attention_score,
            "emotion_score": r.emotion_score,
            "quiz_score": r.quiz_score,
            "participation_score": r.participation_score,
            "nlp_clarity_score": r.nlp_clarity_score,
        }
        for r in eng_records
    ]
    fv = SkillProfilingService.build_feature_vector(eng_dicts, attendance_rate)

    # Run skill classification
    result = SkillProfilingService.classify_skills(fv)

    # Upsert SkillProfile
    existing_stmt = select(SkillProfile).where(SkillProfile.student_id == student_id)
    existing_result = await db.execute(existing_stmt)
    profile = existing_result.scalar_one_or_none()

    if profile is None:
        profile = SkillProfile(student_id=student_id)
        db.add(profile)

    profile.cluster_id = result.cluster_id
    profile.cluster_label = result.cluster_label
    profile.learning_style = result.learning_style
    profile.communication_level = result.soft_skill_level
    profile.focus_level = result.soft_skill_level
    profile.technical_knowledge_score = result.technical_knowledge
    profile.problem_solving_score = result.problem_solving
    profile.conceptual_clarity_score = result.conceptual_clarity
    profile.profile_vector = fv.to_array().tolist()

    await db.flush()

    # Delete old entries and insert fresh ones
    old_entries_stmt = select(SkillEntry).where(SkillEntry.skill_profile_id == profile.id)
    old_result = await db.execute(old_entries_stmt)
    for old in old_result.scalars().all():
        await db.delete(old)

    for entry_data in result.skill_entries:
        entry = SkillEntry(
            skill_profile_id=profile.id,
            skill_name=entry_data["skill_name"],
            category=entry_data["category"],
            level=entry_data["level"],
            score=entry_data["score"],
            source=entry_data["source"],
        )
        db.add(entry)

    await db.commit()

    return {
        "success": True,
        "message": "Skill profile generated",
        "cluster_label": result.cluster_label,
        "overall_level": result.overall_level,
        "skills_extracted": len(result.skill_entries),
    }


@router.get("/leaderboard/{course_id}")
async def get_skill_leaderboard(
    course_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("teacher", "admin")),
):
    """Top students by skill score for a course."""
    from sqlalchemy import func
    from app.models.models import Enrollment

    stmt = (
        select(
            Student.id,
            Student.full_name,
            SkillProfile.technical_knowledge_score,
            SkillProfile.cluster_label,
            func.avg(EngagementRecord.overall_score).label("avg_engagement"),
        )
        .join(Enrollment, Enrollment.student_id == Student.id)
        .outerjoin(SkillProfile, SkillProfile.student_id == Student.id)
        .outerjoin(EngagementRecord, (EngagementRecord.student_id == Student.id) & (EngagementRecord.course_id == course_id))
        .where(Enrollment.course_id == course_id, Enrollment.status == "active")
        .group_by(Student.id, Student.full_name, SkillProfile.technical_knowledge_score, SkillProfile.cluster_label)
        .order_by(SkillProfile.technical_knowledge_score.desc().nullslast())
        .limit(50)
    )
    result = await db.execute(stmt)
    rows = result.all()

    return {
        "leaderboard": [
            {
                "rank": i + 1,
                "student_id": str(r.id),
                "student_name": r.full_name,
                "skill_score": round(float(r.technical_knowledge_score or 0), 1),
                "cluster_label": r.cluster_label or "Not profiled",
                "avg_engagement": round(float(r.avg_engagement or 0), 1),
            }
            for i, r in enumerate(rows)
        ]
    }
