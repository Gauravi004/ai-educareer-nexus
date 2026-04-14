"""
Backend test suite — FastAPI endpoints.

Run: pytest tests/ -v
"""

import pytest
import asyncio
from httpx import AsyncClient, ASGITransport
from unittest.mock import AsyncMock, patch


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
async def client():
    """Async test client using in-memory SQLite for isolation."""
    import os
    os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
    os.environ.setdefault("SECRET_KEY", "test-secret-key-min-32-chars-padding")
    os.environ.setdefault("REDIS_URL", "redis://localhost:6379/1")

    from app.main import app
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac


class TestHealth:
    """Health check endpoint tests."""

    @pytest.mark.asyncio
    async def test_health_check(self, client):
        response = await client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data


class TestAuth:
    """Authentication endpoint tests."""

    @pytest.mark.asyncio
    async def test_login_invalid_credentials(self, client):
        response = await client.post(
            "/api/v1/auth/login",
            data={"username": "notexist@test.com", "password": "wrongpass"},
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_get_me_unauthenticated(self, client):
        response = await client.get("/api/v1/auth/me")
        assert response.status_code == 401


class TestFaceRecognition:
    """Face recognition service unit tests."""

    def test_cosine_similarity_identical(self):
        from app.services.ai.face_recognition import FaceRecognitionService
        import numpy as np

        vec = np.random.randn(512).tolist()
        sim = FaceRecognitionService.compute_similarity(vec, vec)
        assert abs(sim - 1.0) < 1e-5

    def test_cosine_similarity_orthogonal(self):
        from app.services.ai.face_recognition import FaceRecognitionService
        import numpy as np

        v1 = [1.0] + [0.0] * 511
        v2 = [0.0, 1.0] + [0.0] * 510
        sim = FaceRecognitionService.compute_similarity(v1, v2)
        assert abs(sim) < 1e-5

    def test_match_identity_finds_best(self):
        from app.services.ai.face_recognition import FaceRecognitionService
        import numpy as np

        query = np.zeros(512)
        query[0] = 1.0
        query = query.tolist()

        stored = [
            {"student_id": "student-1", "encoding": query},           # perfect match
            {"student_id": "student-2", "encoding": [0.0] * 511 + [1.0]},  # orthogonal
        ]

        result = FaceRecognitionService.match_identity(query, stored, threshold=0.5)
        assert result is not None
        student_id, sim = result
        assert student_id == "student-1"
        assert sim >= 0.99

    def test_match_identity_below_threshold(self):
        from app.services.ai.face_recognition import FaceRecognitionService

        query = [1.0] + [0.0] * 511
        stored = [{"student_id": "s1", "encoding": [0.0] * 511 + [1.0]}]

        result = FaceRecognitionService.match_identity(query, stored, threshold=0.9)
        assert result is None

    def test_decode_base64(self):
        from app.services.ai.face_recognition import FaceRecognitionService
        import base64

        data = b"test image bytes"
        b64 = base64.b64encode(data).decode()
        decoded = FaceRecognitionService.decode_base64_image(b64)
        assert decoded == data

    def test_decode_base64_with_data_uri(self):
        from app.services.ai.face_recognition import FaceRecognitionService
        import base64

        data = b"test image bytes"
        b64 = "data:image/jpeg;base64," + base64.b64encode(data).decode()
        decoded = FaceRecognitionService.decode_base64_image(b64)
        assert decoded == data


class TestEngagementService:
    """Engagement analysis unit tests."""

    def test_compute_engagement_score_high(self):
        from app.services.ai.engagement import EngagementService

        result = EngagementService.compute_engagement_score(
            emotion_score=85.0,
            attention_score=90.0,
            quiz_score=88.0,
            participation_score=80.0,
            nlp_clarity_score=82.0,
        )
        assert result.overall_score > 70
        assert result.is_low_engagement is False
        assert result.alert_reason is None

    def test_compute_engagement_score_low(self):
        from app.services.ai.engagement import EngagementService

        result = EngagementService.compute_engagement_score(
            emotion_score=15.0,
            attention_score=20.0,
            quiz_score=25.0,
            participation_score=18.0,
            nlp_clarity_score=22.0,
        )
        assert result.overall_score < 40
        assert result.is_low_engagement is True
        assert result.alert_reason is not None

    def test_rule_based_nlp_positive(self):
        from app.services.ai.engagement import EngagementService

        score, sentiment = EngagementService._rule_based_nlp(
            "I understand this concept clearly and it makes sense"
        )
        assert score > 30
        assert sentiment in ("positive", "neutral")

    def test_rule_based_nlp_negative(self):
        from app.services.ai.engagement import EngagementService

        score, sentiment = EngagementService._rule_based_nlp("I don't understand")
        assert sentiment in ("negative", "neutral")

    def test_rule_based_nlp_empty(self):
        from app.services.ai.engagement import EngagementService
        score, sentiment = EngagementService._rule_based_nlp("")
        # Short text gets low score
        assert score <= 60


class TestSkillProfiling:
    """Skill profiling pipeline unit tests."""

    def test_build_feature_vector_no_data(self):
        from app.services.ai.skill_profiling import SkillProfilingService

        fv = SkillProfilingService.build_feature_vector([], attendance_rate=80.0)
        assert fv.avg_attention == 50
        assert fv.attendance_rate == 80.0
        assert fv.session_count == 0

    def test_build_feature_vector_with_data(self):
        from app.services.ai.skill_profiling import SkillProfilingService

        records = [
            {"attention_score": 80, "emotion_score": 70, "quiz_score": 85,
             "participation_score": 75, "nlp_clarity_score": 78},
            {"attention_score": 75, "emotion_score": 65, "quiz_score": 80,
             "participation_score": 70, "nlp_clarity_score": 72},
        ]
        fv = SkillProfilingService.build_feature_vector(records, attendance_rate=90.0)
        assert fv.avg_attention == pytest.approx(77.5)
        assert fv.session_count == 2

    def test_classify_skills_high_performer(self):
        from app.services.ai.skill_profiling import SkillProfilingService, StudentFeatureVector

        fv = StudentFeatureVector(
            avg_attention=85, avg_emotion=80, avg_quiz_score=88,
            avg_participation=82, avg_nlp_clarity=80,
            attendance_rate=95, session_count=20,
        )
        result = SkillProfilingService.classify_skills(fv)
        assert result.technical_level == "Advanced"
        assert result.skill_entries  # non-empty list

    def test_classify_skills_at_risk(self):
        from app.services.ai.skill_profiling import SkillProfilingService, StudentFeatureVector

        fv = StudentFeatureVector(
            avg_attention=25, avg_emotion=30, avg_quiz_score=22,
            avg_participation=20, avg_nlp_clarity=25,
            attendance_rate=45, session_count=8,
        )
        result = SkillProfilingService.classify_skills(fv)
        assert result.technical_level == "Beginner"

    def test_score_to_level_boundaries(self):
        from app.services.ai.skill_profiling import score_to_level

        assert score_to_level(0) == "Beginner"
        assert score_to_level(39) == "Beginner"
        assert score_to_level(40) == "Intermediate"
        assert score_to_level(69) == "Intermediate"
        assert score_to_level(70) == "Advanced"
        assert score_to_level(100) == "Advanced"


class TestJobMatching:
    """Job matching engine unit tests."""

    def test_profile_to_text_weights_advanced(self):
        from app.services.ai.job_matching import JobMatchingService

        skills = [
            {"skill_name": "Python", "level": "Advanced", "score": 90},
            {"skill_name": "SQL",    "level": "Beginner", "score": 25},
        ]
        text = JobMatchingService.profile_to_text(skills)
        # Advanced Python appears 3x, Beginner SQL appears 1x
        assert text.count("python") == 3
        assert text.count("sql") == 1

    def test_keyword_overlap_scoring(self):
        from app.services.ai.job_matching import JobMatchingService

        jobs = [
            {"required_skills": ["python", "sql", "tensorflow"]},
            {"required_skills": ["javascript", "react"]},
        ]
        student_text = "python sql machine learning"
        scores = JobMatchingService._keyword_overlap_scores(student_text, jobs)

        assert len(scores) == 2
        assert scores[0] > scores[1]  # Python/SQL job should score higher

    def test_match_jobs_returns_sorted(self):
        from app.services.ai.job_matching import JobMatchingService

        skills = [
            {"skill_name": "Python",  "level": "Advanced",     "score": 90},
            {"skill_name": "SQL",     "level": "Intermediate",  "score": 65},
            {"skill_name": "ML",      "level": "Intermediate",  "score": 60},
        ]
        jobs = [
            {"id": "1", "title": "JS Dev",   "company": "A", "location": "NY", "job_type": "full_time",
             "required_skills": ["javascript", "react"], "preferred_skills": []},
            {"id": "2", "title": "Data Sci", "company": "B", "location": "SF", "job_type": "full_time",
             "required_skills": ["python", "sql", "ml"],  "preferred_skills": []},
        ]
        matches = JobMatchingService.match_jobs(skills, jobs, top_n=5)

        assert len(matches) > 0
        # Data Science job should rank higher for Python/SQL student
        if len(matches) == 2:
            assert matches[0].title == "Data Sci"

    def test_generate_career_recommendation(self):
        from app.services.ai.job_matching import JobMatchingService, JobMatch

        skills = [
            {"skill_name": "Python",  "score": 85, "level": "Advanced"},
            {"skill_name": "SQL",     "score": 60, "level": "Intermediate"},
        ]
        matches = [
            JobMatch("1", "Data Scientist", "TechCorp", "SF", 0.85,
                     ["python"], ["tensorflow", "sql"], "$100k", "full_time", None),
        ]

        rec = JobMatchingService.generate_career_recommendation(skills, matches)
        assert len(rec.recommended_roles) > 0
        assert len(rec.career_roadmap) == 4
        assert rec.career_roadmap[0]["step"] == 1
