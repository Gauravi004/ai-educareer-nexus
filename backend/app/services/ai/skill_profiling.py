"""
SkillProfilingService — Converts engagement + quiz performance into:
  1. Individual skill scores (technical, soft, domain)
  2. Skill level labels (Beginner / Intermediate / Advanced)
  3. Student cluster assignment via K-Means
  4. Learning pattern classification
"""

from dataclasses import dataclass
from typing import Optional

import numpy as np
from loguru import logger

from app.services.ai.model_loader import ModelLoader


@dataclass
class StudentFeatureVector:
    """
    Fixed-length numerical representation of a student's performance.
    This is the input to all ML models.
    """
    avg_attention: float      # 0-100: mean attention score over sessions
    avg_emotion: float        # 0-100: mean positive emotion score
    avg_quiz_score: float     # 0-100: mean quiz percentage
    avg_participation: float  # 0-100: mean participation rate
    avg_nlp_clarity: float    # 0-100: mean text clarity score
    attendance_rate: float    # 0-100: percentage of classes attended
    session_count: int        # Number of sessions analyzed

    def to_array(self) -> np.ndarray:
        return np.array([
            self.avg_attention,
            self.avg_emotion,
            self.avg_quiz_score,
            self.avg_participation,
            self.avg_nlp_clarity,
            self.attendance_rate,
            min(self.session_count / 20.0, 1.0) * 100,  # Normalize
        ], dtype=np.float32)


@dataclass
class SkillProfileResult:
    # Individual skill scores
    technical_knowledge: float
    problem_solving: float
    conceptual_clarity: float
    communication: float
    focus: float
    consistency: float

    # Classified levels
    technical_level: str     # Beginner / Intermediate / Advanced
    soft_skill_level: str
    overall_level: str

    # Cluster
    cluster_id: int
    cluster_label: str       # "High Performer" / "Consistent Learner" / "At-Risk"
    learning_style: str      # "Visual" / "Analytical" / "Active"

    # Extracted skills list
    skill_entries: list      # [{"name": ..., "category": ..., "level": ..., "score": ...}]


# Cluster labels based on typical K-Means behavior
CLUSTER_LABELS = {
    0: ("At-Risk Learner",      "📕", "Active"),
    1: ("Consistent Learner",   "📗", "Analytical"),
    2: ("High Performer",       "📘", "Visual"),
}

LEVEL_THRESHOLDS = {
    "Beginner":     (0, 40),
    "Intermediate": (40, 70),
    "Advanced":     (70, 100),
}

# Domain skills mapped from course performance
DOMAIN_SKILL_MAP = [
    ("Data Analysis",       "avg_quiz_score",     "technical"),
    ("Problem Solving",     "avg_quiz_score",     "technical"),
    ("Critical Thinking",   "avg_nlp_clarity",    "technical"),
    ("Communication",       "avg_participation",  "soft"),
    ("Attention to Detail", "avg_attention",      "soft"),
    ("Conceptual Clarity",  "avg_nlp_clarity",    "soft"),
    ("Emotional Resilience","avg_emotion",         "soft"),
    ("Consistency",         "attendance_rate",     "soft"),
]


def score_to_level(score: float) -> str:
    for label, (lo, hi) in LEVEL_THRESHOLDS.items():
        if lo <= score < hi:
            return label
    return "Advanced"


class SkillProfilingService:

    # ── Feature Engineering ────────────────────────────────────────

    @staticmethod
    def build_feature_vector(
        engagement_records: list[dict],
        attendance_rate: float,
    ) -> StudentFeatureVector:
        """
        Aggregate multiple engagement session records into a single feature vector.

        engagement_records: list of dicts with keys matching EngagementRecord columns
        """
        if not engagement_records:
            return StudentFeatureVector(50, 50, 50, 50, 50, attendance_rate, 0)

        return StudentFeatureVector(
            avg_attention    = np.mean([r["attention_score"] for r in engagement_records]),
            avg_emotion      = np.mean([r["emotion_score"] for r in engagement_records]),
            avg_quiz_score   = np.mean([r["quiz_score"] for r in engagement_records]),
            avg_participation= np.mean([r["participation_score"] for r in engagement_records]),
            avg_nlp_clarity  = np.mean([r["nlp_clarity_score"] for r in engagement_records]),
            attendance_rate  = attendance_rate,
            session_count    = len(engagement_records),
        )

    # ── Skill Classification ───────────────────────────────────────

    @classmethod
    def classify_skills(cls, fv: StudentFeatureVector) -> SkillProfileResult:
        """
        Run the full skill profiling pipeline:
          1. Map features to individual skill scores
          2. Classify each skill to Beginner/Intermediate/Advanced
          3. Run K-Means cluster assignment
          4. Infer learning style
        """
        # ── Step 1: Map raw scores to skills ──────────────────────
        tech_score   = (fv.avg_quiz_score * 0.5 + fv.avg_nlp_clarity * 0.3 + fv.avg_attention * 0.2)
        problem_score= (fv.avg_quiz_score * 0.4 + fv.avg_nlp_clarity * 0.4 + fv.avg_participation * 0.2)
        clarity_score= fv.avg_nlp_clarity
        comm_score   = (fv.avg_participation * 0.6 + fv.avg_emotion * 0.4)
        focus_score  = (fv.avg_attention * 0.7 + fv.avg_emotion * 0.3)
        consistency  = (fv.attendance_rate * 0.6 + fv.avg_quiz_score * 0.4)

        # ── Step 2: Level thresholds ───────────────────────────────
        soft_avg = (comm_score + focus_score + consistency) / 3

        tech_level     = score_to_level(tech_score)
        soft_level     = score_to_level(soft_avg)
        overall_avg    = (tech_score + soft_avg) / 2
        overall_level  = score_to_level(overall_avg)

        # ── Step 3: K-Means cluster assignment ────────────────────
        cluster_id, cluster_label, learning_style = cls._assign_cluster(fv)

        # ── Step 4: Build flat skill entry list ───────────────────
        fv_dict = fv.__dict__
        skill_entries = []
        for skill_name, fv_field, category in DOMAIN_SKILL_MAP:
            raw_score = fv_dict.get(fv_field, 50.0)
            skill_entries.append({
                "skill_name": skill_name,
                "category":   category,
                "score":      round(float(raw_score), 1),
                "level":      score_to_level(float(raw_score)),
                "source":     "engagement_pipeline",
            })

        return SkillProfileResult(
            technical_knowledge = round(tech_score, 1),
            problem_solving     = round(problem_score, 1),
            conceptual_clarity  = round(clarity_score, 1),
            communication       = round(comm_score, 1),
            focus               = round(focus_score, 1),
            consistency         = round(consistency, 1),
            technical_level     = tech_level,
            soft_skill_level    = soft_level,
            overall_level       = overall_level,
            cluster_id          = cluster_id,
            cluster_label       = cluster_label,
            learning_style      = learning_style,
            skill_entries       = skill_entries,
        )

    @classmethod
    def _assign_cluster(cls, fv: StudentFeatureVector) -> tuple[int, str, str]:
        """
        Assign student to a K-Means cluster.
        Falls back to rule-based assignment if model not trained yet.
        """
        try:
            kmeans = ModelLoader.skill_kmeans
            if kmeans is None or not hasattr(kmeans, "cluster_centers_"):
                raise ValueError("K-Means not fitted")

            arr = fv.to_array().reshape(1, -1)
            cluster_id = int(kmeans.predict(arr)[0])
            label, _, style = CLUSTER_LABELS.get(cluster_id, (0, "Learner", "📗", "Analytical"))
            return cluster_id, label, style

        except Exception:
            # Rule-based fallback
            avg = float(np.mean(fv.to_array()))
            if avg >= 70:
                cid, label, style = 2, "High Performer", "Visual"
            elif avg >= 45:
                cid, label, style = 1, "Consistent Learner", "Analytical"
            else:
                cid, label, style = 0, "At-Risk Learner", "Active"
            return cid, label, style

    # ── K-Means Training ──────────────────────────────────────────

    @classmethod
    def train_kmeans(cls, all_feature_vectors: list[StudentFeatureVector]) -> None:
        """
        Fit K-Means on the full student population.
        Called by the admin retraining endpoint or Celery task.
        """
        from sklearn.cluster import KMeans
        from sklearn.preprocessing import StandardScaler

        X = np.array([fv.to_array() for fv in all_feature_vectors])
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)

        kmeans = KMeans(n_clusters=3, random_state=42, n_init=10)
        kmeans.fit(X_scaled)

        ModelLoader.skill_kmeans = kmeans
        logger.info(f"K-Means trained on {len(X)} students. Inertia: {kmeans.inertia_:.2f}")
