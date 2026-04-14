"""
SQLAlchemy ORM Models — Complete database schema for AI EduCareer Nexus.

Tables:
  users, students, teachers, courses, enrollments,
  attendance_records, face_encodings,
  engagement_records, quiz_responses,
  skill_profiles, skill_entries,
  job_listings, job_applications, career_recommendations
"""

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Boolean, Column, DateTime, Enum, Float, ForeignKey,
    Integer, JSON, String, Text, UniqueConstraint, Uuid, func,
)
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    __allow_unmapped__ = True

    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)


# ═══════════════════════════════════════════════════════════════════
# USERS & ROLES
# ═══════════════════════════════════════════════════════════════════

class User(Base):
    """Base user — stores credentials and role for all user types."""
    __tablename__ = "users"

    id = Column(Uuid, primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    role = Column(Enum("student", "teacher", "admin", name="user_role"), nullable=False)
    is_active = Column(Boolean, default=True)
    last_login = Column(DateTime, nullable=True)

    # Relationships
    student_profile = relationship("Student", back_populates="user", uselist=False)
    teacher_profile = relationship("Teacher", back_populates="user", uselist=False)


class Student(Base):
    """Extended profile for students."""
    __tablename__ = "students"

    id = Column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id = Column(Uuid, ForeignKey("users.id"), unique=True, nullable=False)
    roll_number = Column(String(50), unique=True, nullable=False)
    full_name = Column(String(255), nullable=False)
    department = Column(String(100))
    year_of_study = Column(Integer)
    graduation_year = Column(Integer)
    phone = Column(String(20))
    profile_image_url = Column(String(500))

    # Relationships
    user = relationship("User", back_populates="student_profile")
    enrollments = relationship("Enrollment", back_populates="student")
    attendance_records = relationship("AttendanceRecord", back_populates="student")
    face_encodings = relationship("FaceEncoding", back_populates="student")
    engagement_records = relationship("EngagementRecord", back_populates="student")
    skill_profile = relationship("SkillProfile", back_populates="student", uselist=False)
    job_applications = relationship("JobApplication", back_populates="student")
    career_recommendations = relationship("CareerRecommendation", back_populates="student")


class Teacher(Base):
    """Extended profile for teachers."""
    __tablename__ = "teachers"

    id = Column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id = Column(Uuid, ForeignKey("users.id"), unique=True, nullable=False)
    full_name = Column(String(255), nullable=False)
    department = Column(String(100))
    employee_id = Column(String(50), unique=True)
    specialization = Column(String(255))

    user = relationship("User", back_populates="teacher_profile")
    courses = relationship("Course", back_populates="teacher")


# ═══════════════════════════════════════════════════════════════════
# COURSES & ENROLLMENT
# ═══════════════════════════════════════════════════════════════════

class Course(Base):
    __tablename__ = "courses"

    id = Column(Uuid, primary_key=True, default=uuid.uuid4)
    teacher_id = Column(Uuid, ForeignKey("teachers.id"), nullable=False)
    course_code = Column(String(20), unique=True, nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text)
    department = Column(String(100))
    credits = Column(Integer, default=3)
    semester = Column(String(20))
    schedule_json = Column(JSON)
    is_active = Column(Boolean, default=True)

    teacher = relationship("Teacher", back_populates="courses")
    enrollments = relationship("Enrollment", back_populates="course")
    attendance_records = relationship("AttendanceRecord", back_populates="course")
    engagement_records = relationship("EngagementRecord", back_populates="course")


class Enrollment(Base):
    __tablename__ = "enrollments"
    __table_args__ = (UniqueConstraint("student_id", "course_id", name="uq_student_course"),)

    id = Column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id = Column(Uuid, ForeignKey("students.id"), nullable=False)
    course_id = Column(Uuid, ForeignKey("courses.id"), nullable=False)
    enrollment_date = Column(DateTime, server_default=func.now())
    status = Column(Enum("active", "dropped", "completed", name="enrollment_status"), default="active")
    grade = Column(Float, nullable=True)

    student = relationship("Student", back_populates="enrollments")
    course = relationship("Course", back_populates="enrollments")


# ═══════════════════════════════════════════════════════════════════
# ATTENDANCE
# ═══════════════════════════════════════════════════════════════════

class FaceEncoding(Base):
    """Stores FaceNet embeddings for each student for recognition."""
    __tablename__ = "face_encodings"

    id = Column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id = Column(Uuid, ForeignKey("students.id"), nullable=False)
    encoding = Column(JSON, nullable=False)
    image_url = Column(String(500))
    is_primary = Column(Boolean, default=False)

    student = relationship("Student", back_populates="face_encodings")


class AttendanceRecord(Base):
    """Per-class attendance entry marked via face recognition or manual."""
    __tablename__ = "attendance_records"
    __table_args__ = (
        UniqueConstraint("student_id", "course_id", "date", name="uq_attendance_day"),
    )

    id = Column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id = Column(Uuid, ForeignKey("students.id"), nullable=False)
    course_id = Column(Uuid, ForeignKey("courses.id"), nullable=False)
    date = Column(DateTime, nullable=False)
    status = Column(
        Enum("present", "absent", "late", "excused", name="attendance_status"),
        nullable=False, default="absent"
    )
    marked_by = Column(Enum("face_recognition", "manual", "qr_code", name="mark_method"), default="manual")
    confidence_score = Column(Float, nullable=True)
    liveness_score = Column(Float, nullable=True)
    snapshot_url = Column(String(500))

    student = relationship("Student", back_populates="attendance_records")
    course = relationship("Course", back_populates="attendance_records")


# ═══════════════════════════════════════════════════════════════════
# ENGAGEMENT
# ═══════════════════════════════════════════════════════════════════

class EngagementRecord(Base):
    __tablename__ = "engagement_records"

    id = Column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id = Column(Uuid, ForeignKey("students.id"), nullable=False)
    course_id = Column(Uuid, ForeignKey("courses.id"), nullable=False)
    session_date = Column(DateTime, nullable=False)
    duration_minutes = Column(Integer)

    emotion_score = Column(Float, default=50.0)
    attention_score = Column(Float, default=50.0)
    quiz_score = Column(Float, default=50.0)
    participation_score = Column(Float, default=50.0)
    nlp_clarity_score = Column(Float, default=50.0)
    overall_score = Column(Float, default=50.0)

    dominant_emotions = Column(JSON)
    attention_timeline = Column(JSON)
    alerts_triggered = Column(Integer, default=0)

    student = relationship("Student", back_populates="engagement_records")
    course = relationship("Course", back_populates="engagement_records")
    quiz_responses = relationship("QuizResponse", back_populates="engagement_record")


class QuizResponse(Base):
    __tablename__ = "quiz_responses"

    id = Column(Uuid, primary_key=True, default=uuid.uuid4)
    engagement_record_id = Column(Uuid, ForeignKey("engagement_records.id"), nullable=False)
    question_text = Column(Text, nullable=False)
    response_text = Column(Text)
    is_correct = Column(Boolean, nullable=True)
    score = Column(Float, nullable=True)
    nlp_sentiment = Column(String(20))
    nlp_confidence = Column(Float)
    conceptual_clarity = Column(Float)

    engagement_record = relationship("EngagementRecord", back_populates="quiz_responses")


# ═══════════════════════════════════════════════════════════════════
# SKILLS
# ═══════════════════════════════════════════════════════════════════

class SkillProfile(Base):
    __tablename__ = "skill_profiles"

    id = Column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id = Column(Uuid, ForeignKey("students.id"), unique=True, nullable=False)

    cluster_id = Column(Integer)
    cluster_label = Column(String(50))

    communication_level = Column(String(20), default="Beginner")
    focus_level = Column(String(20), default="Beginner")
    collaboration_level = Column(String(20), default="Beginner")

    problem_solving_score = Column(Float, default=0.0)
    conceptual_clarity_score = Column(Float, default=0.0)
    technical_knowledge_score = Column(Float, default=0.0)

    learning_style = Column(String(50))
    last_updated = Column(DateTime, server_default=func.now())
    profile_vector = Column(JSON)

    student = relationship("Student", back_populates="skill_profile")
    skill_entries = relationship("SkillEntry", back_populates="skill_profile")


class SkillEntry(Base):
    __tablename__ = "skill_entries"

    id = Column(Uuid, primary_key=True, default=uuid.uuid4)
    skill_profile_id = Column(Uuid, ForeignKey("skill_profiles.id"), nullable=False)
    skill_name = Column(String(100), nullable=False)
    category = Column(Enum("technical", "soft", "domain", name="skill_category"))
    level = Column(Enum("Beginner", "Intermediate", "Advanced", name="skill_level"))
    score = Column(Float)
    source = Column(String(50))

    skill_profile = relationship("SkillProfile", back_populates="skill_entries")


# ═══════════════════════════════════════════════════════════════════
# JOBS & CAREERS
# ═══════════════════════════════════════════════════════════════════

class JobListing(Base):
    __tablename__ = "job_listings"

    id = Column(Uuid, primary_key=True, default=uuid.uuid4)
    title = Column(String(255), nullable=False)
    company = Column(String(255), nullable=False)
    location = Column(String(255))
    job_type = Column(String(50))
    description = Column(Text)
    required_skills = Column(JSON)
    preferred_skills = Column(JSON)
    min_experience_years = Column(Integer, default=0)
    salary_min = Column(Integer)
    salary_max = Column(Integer)
    salary_currency = Column(String(10), default="USD")
    apply_url = Column(String(500))
    source = Column(String(50), default="internal")
    skill_vector = Column(JSON)
    is_active = Column(Boolean, default=True)
    deadline = Column(DateTime, nullable=True)

    applications = relationship("JobApplication", back_populates="job")


class JobApplication(Base):
    __tablename__ = "job_applications"

    id = Column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id = Column(Uuid, ForeignKey("students.id"), nullable=False)
    job_id = Column(Uuid, ForeignKey("job_listings.id"), nullable=False)
    match_score = Column(Float)
    status = Column(String(50), default="interested")
    applied_at = Column(DateTime, nullable=True)

    student = relationship("Student", back_populates="job_applications")
    job = relationship("JobListing", back_populates="applications")


class CareerRecommendation(Base):
    __tablename__ = "career_recommendations"

    id = Column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id = Column(Uuid, ForeignKey("students.id"), nullable=False)
    recommended_roles = Column(JSON)
    missing_skills = Column(JSON)
    learning_resources = Column(JSON)
    career_roadmap = Column(JSON)
    generated_at = Column(DateTime, server_default=func.now())

    student = relationship("Student", back_populates="career_recommendations")