"""
seed_data.py — Seed the database with demo users, courses, and sample data.

Usage:
  docker-compose exec backend python scripts/seed_data.py
"""

import asyncio
import uuid
from passlib.context import CryptContext

pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")

SEED_DATA = {
    "users": [
        {"email": "admin@nexus.edu",   "password": "Admin@123",   "role": "admin"},
        {"email": "teacher@nexus.edu", "password": "Teacher@123", "role": "teacher"},
        {"email": "student@nexus.edu", "password": "Student@123", "role": "student"},
    ],
    "students": [
        {"email": "alice@nexus.edu",   "full_name": "Alice Johnson",  "roll": "CS2021001", "dept": "Computer Science", "year": 3},
        {"email": "bob@nexus.edu",     "full_name": "Bob Smith",      "roll": "CS2021002", "dept": "Computer Science", "year": 3},
        {"email": "carol@nexus.edu",   "full_name": "Carol Williams", "roll": "IT2021001", "dept": "Information Tech",  "year": 3},
    ],
    "courses": [
        {"code": "CS-ML101",  "title": "Machine Learning Fundamentals", "dept": "Computer Science"},
        {"code": "CS-DS201",  "title": "Data Structures and Algorithms", "dept": "Computer Science"},
        {"code": "IT-DB301",  "title": "Database Management Systems",    "dept": "Information Tech"},
    ],
    "jobs": "see app/utils/seed_jobs.py SAMPLE_JOBS",
}


async def seed():
    """Run database seed via SQLAlchemy async session."""
    import sys
    sys.path.insert(0, "/app")

    from app.db.session import init_db, async_session_factory
    from app.models.models import User, Student, Teacher, Course

    await init_db()

    async with async_session_factory() as session:
        # Demo admin user
        admin = User(
            id=uuid.uuid4(),
            email="admin@nexus.edu",
            hashed_password=pwd.hash("Admin@123"),
            role="admin",
        )

        # Demo teacher
        teacher_user = User(
            id=uuid.uuid4(),
            email="teacher@nexus.edu",
            hashed_password=pwd.hash("Teacher@123"),
            role="teacher",
        )

        # Demo student user
        student_user = User(
            id=uuid.uuid4(),
            email="student@nexus.edu",
            hashed_password=pwd.hash("Student@123"),
            role="student",
        )

        session.add_all([admin, teacher_user, student_user])
        await session.flush()

        teacher_profile = Teacher(
            user_id=teacher_user.id,
            full_name="Dr. Jane Smith",
            department="Computer Science",
            employee_id="EMP001",
            specialization="Machine Learning",
        )
        session.add(teacher_profile)
        await session.flush()

        student_profile = Student(
            user_id=student_user.id,
            full_name="Alice Johnson",
            roll_number="CS2021001",
            department="Computer Science",
            year_of_study=3,
            graduation_year=2025,
        )
        session.add(student_profile)
        await session.flush()

        # Demo course
        course = Course(
            teacher_id=teacher_profile.id,
            course_code="CS-ML101",
            title="Machine Learning Fundamentals",
            department="Computer Science",
            credits=4,
            semester="2024-Fall",
            is_active=True,
        )
        session.add(course)

        # Seed job listings
        from app.utils.seed_jobs import SAMPLE_JOBS
        from app.models.models import JobListing
        for job_data in SAMPLE_JOBS:
            session.add(JobListing(**job_data))

        await session.commit()
        print("✅ Database seeded successfully!")
        print("   Admin:   admin@nexus.edu / Admin@123")
        print("   Teacher: teacher@nexus.edu / Teacher@123")
        print("   Student: student@nexus.edu / Student@123")


if __name__ == "__main__":
    asyncio.run(seed())
