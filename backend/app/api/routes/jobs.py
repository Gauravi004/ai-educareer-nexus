"""
Jobs & Career API Routes

GET  /jobs/                        → Browse all active job listings
GET  /jobs/recommend/{student_id}  → AI-powered job recommendations
GET  /jobs/career-plan/{student_id}→ Full career development plan
POST /jobs/apply/{job_id}          → Express interest / apply
GET  /jobs/applications            → Student's application history
POST /jobs/admin/seed              → Admin: seed job listings from dataset
"""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_db, require_role
from app.models.models import JobApplication, JobListing, SkillEntry, SkillProfile, Student
from app.schemas.schemas import (
    CareerPlanResponse, JobListingSchema, JobRecommendationResponse,
)
from app.services.ai.job_matching import JobMatchingService

router = APIRouter()


@router.get("/", response_model=list[JobListingSchema])
async def list_jobs(
    job_type: str = Query(None, description="full_time|internship|part_time"),
    location: str = Query(None),
    limit: int = Query(20, le=100),
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Browse all active job listings with optional filters."""
    stmt = select(JobListing).where(JobListing.is_active == True)

    if job_type:
        stmt = stmt.where(JobListing.job_type == job_type)
    if location:
        stmt = stmt.where(JobListing.location.ilike(f"%{location}%"))

    stmt = stmt.offset(offset).limit(limit).order_by(JobListing.created_at.desc())
    result = await db.execute(stmt)
    jobs = result.scalars().all()
    return jobs


@router.get("/recommend/{student_id}", response_model=JobRecommendationResponse)
async def get_job_recommendations(
    student_id: UUID,
    top_n: int = Query(10, le=50),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """
    AI-powered job recommendations for a student.
    Uses content-based filtering with TF-IDF cosine similarity.
    """
    # Load student's skill profile
    profile_stmt = select(SkillProfile).where(SkillProfile.student_id == student_id)
    profile_result = await db.execute(profile_stmt)
    skill_profile = profile_result.scalar_one_or_none()

    if not skill_profile:
        raise HTTPException(
            status_code=404,
            detail="Skill profile not found. The student needs at least one engagement session."
        )

    # Load skill entries
    entries_stmt = select(SkillEntry).where(SkillEntry.skill_profile_id == skill_profile.id)
    entries_result = await db.execute(entries_stmt)
    skill_entries = [
        {
            "skill_name": e.skill_name,
            "level": e.level,
            "score": e.score,
            "category": e.category,
        }
        for e in entries_result.scalars().all()
    ]

    # Load all active job listings
    jobs_stmt = select(JobListing).where(JobListing.is_active == True)
    jobs_result = await db.execute(jobs_stmt)
    job_dicts = [
        {
            "id": str(j.id),
            "title": j.title,
            "company": j.company,
            "location": j.location,
            "job_type": j.job_type,
            "required_skills": j.required_skills or [],
            "preferred_skills": j.preferred_skills or [],
            "salary_min": j.salary_min,
            "salary_max": j.salary_max,
            "apply_url": j.apply_url,
        }
        for j in jobs_result.scalars().all()
    ]

    if not job_dicts:
        # Return empty with helpful message
        return JobRecommendationResponse(
            student_id=str(student_id),
            matches=[],
            total_jobs_analyzed=0,
        )

    # Run content-based matching
    matches = JobMatchingService.match_jobs(skill_entries, job_dicts, top_n=top_n)

    return JobRecommendationResponse(
        student_id=str(student_id),
        matches=[m.__dict__ for m in matches],
        total_jobs_analyzed=len(job_dicts),
    )


@router.get("/career-plan/{student_id}", response_model=CareerPlanResponse)
async def get_career_plan(
    student_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """
    Generate a complete career development plan including:
    - Recommended job roles
    - Missing skills analysis
    - Learning resources
    - Step-by-step career roadmap
    """
    # Get skill profile + entries
    profile_stmt = select(SkillProfile).where(SkillProfile.student_id == student_id)
    profile_result = await db.execute(profile_stmt)
    skill_profile = profile_result.scalar_one_or_none()

    if not skill_profile:
        raise HTTPException(status_code=404, detail="Skill profile not found")

    entries_stmt = select(SkillEntry).where(SkillEntry.skill_profile_id == skill_profile.id)
    entries_result = await db.execute(entries_stmt)
    skill_entries = [
        {"skill_name": e.skill_name, "level": e.level, "score": e.score, "category": e.category}
        for e in entries_result.scalars().all()
    ]

    # Get top job matches (reuse matching logic)
    jobs_stmt = select(JobListing).where(JobListing.is_active == True)
    jobs_result = await db.execute(jobs_stmt)
    job_dicts = [
        {
            "id": str(j.id), "title": j.title, "company": j.company,
            "location": j.location, "job_type": j.job_type,
            "required_skills": j.required_skills or [],
            "preferred_skills": j.preferred_skills or [],
            "salary_min": j.salary_min, "salary_max": j.salary_max,
            "apply_url": j.apply_url,
        }
        for j in jobs_result.scalars().all()
    ]

    top_matches = JobMatchingService.match_jobs(skill_entries, job_dicts, top_n=5)

    # Generate career recommendation
    plan = JobMatchingService.generate_career_recommendation(skill_entries, top_matches)

    return CareerPlanResponse(
        student_id          = str(student_id),
        recommended_roles   = plan.recommended_roles,
        missing_skills      = plan.missing_skills,
        learning_resources  = plan.learning_resources,
        career_roadmap      = plan.career_roadmap,
        top_job_matches     = [m.__dict__ for m in plan.top_matches],
        generated_at        = datetime.now(),
    )


@router.post("/apply/{job_id}")
async def apply_to_job(
    job_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Mark student as interested in / applied to a job."""
    # Verify job exists
    job = await db.get(JobListing, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    # Get student profile for current user
    student_stmt = select(Student).where(Student.user_id == current_user.id)
    student_result = await db.execute(student_stmt)
    student = student_result.scalar_one_or_none()
    if not student:
        raise HTTPException(status_code=403, detail="Only students can apply to jobs")

    application = JobApplication(
        student_id = student.id,
        job_id     = job_id,
        status     = "applied",
        applied_at = datetime.now(),
    )
    db.add(application)
    await db.commit()

    return {"success": True, "message": f"Applied to {job.title} at {job.company}"}


@router.post("/admin/seed")
async def seed_job_listings(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin")),
):
    """Seed database with sample job listings."""
    from app.utils.seed_jobs import SAMPLE_JOBS

    added = 0
    for job_data in SAMPLE_JOBS:
        job = JobListing(**job_data)
        db.add(job)
        added += 1

    await db.commit()
    return {"success": True, "jobs_added": added}
