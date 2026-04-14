"""
JobMatchingService — Content-based recommendation system.

Pipeline:
  Student skill profile → feature text → TF-IDF vector
  Job listings          → skill text   → TF-IDF vectors (pre-computed)
  Cosine similarity     → top-N matches
  Gap analysis          → missing skills + resources
"""

from dataclasses import dataclass
from typing import Optional

import numpy as np
from loguru import logger
from sklearn.metrics.pairwise import cosine_similarity

from app.services.ai.model_loader import ModelLoader


@dataclass
class JobMatch:
    job_id: str
    title: str
    company: str
    location: str
    match_score: float          # 0.0 - 1.0
    matched_skills: list[str]
    missing_skills: list[str]
    salary_range: Optional[str]
    job_type: str
    apply_url: Optional[str]


@dataclass
class CareerRecommendation:
    recommended_roles: list[str]
    missing_skills: list[dict]       # [{"skill": "TF", "importance": "High", "course": "..."}]
    learning_resources: list[dict]   # [{"title": "...", "url": "...", "platform": "..."}]
    career_roadmap: list[dict]       # [{"step": 1, "action": "...", "timeline": "..."}]
    top_matches: list[JobMatch]


# Curated learning resource library for common skill gaps
LEARNING_RESOURCES = {
    "python":        {"platform": "Coursera",  "title": "Python for Everybody",           "url": "https://coursera.org/learn/python"},
    "machine learning": {"platform": "Coursera", "title": "ML Specialization (Stanford)",  "url": "https://coursera.org/specializations/machine-learning-introduction"},
    "deep learning": {"platform": "fast.ai",    "title": "Practical Deep Learning",        "url": "https://course.fast.ai"},
    "sql":           {"platform": "Mode",        "title": "SQL Tutorial",                   "url": "https://mode.com/sql-tutorial"},
    "data analysis": {"platform": "DataCamp",   "title": "Data Analyst Career Track",      "url": "https://datacamp.com/career-tracks/data-analyst"},
    "javascript":    {"platform": "freeCodeCamp","title": "JavaScript Algorithms & DS",    "url": "https://freecodecamp.org/learn/javascript-algorithms-and-data-structures"},
    "react":         {"platform": "Scrimba",    "title": "Learn React for Free",           "url": "https://scrimba.com/learn/learnreact"},
    "tensorflow":    {"platform": "TensorFlow", "title": "TensorFlow Developer Certificate","url": "https://tensorflow.org/certificate"},
    "communication": {"platform": "LinkedIn",   "title": "Communication Foundations",      "url": "https://linkedin.com/learning"},
    "docker":        {"platform": "Docker",     "title": "Docker Getting Started",         "url": "https://docker.com/get-started"},
    "aws":           {"platform": "AWS",        "title": "AWS Cloud Practitioner",         "url": "https://aws.amazon.com/certification/certified-cloud-practitioner"},
}

# Job role → required skill keywords
ROLE_SKILL_MAP = {
    "Data Scientist":      ["python", "machine learning", "statistics", "sql", "tensorflow", "data analysis"],
    "ML Engineer":         ["python", "tensorflow", "pytorch", "mlops", "docker", "kubernetes"],
    "Frontend Developer":  ["javascript", "react", "html", "css", "typescript", "git"],
    "Backend Developer":   ["python", "nodejs", "sql", "rest api", "docker", "git"],
    "Data Analyst":        ["sql", "excel", "python", "tableau", "data analysis", "statistics"],
    "DevOps Engineer":     ["docker", "kubernetes", "aws", "ci/cd", "linux", "terraform"],
    "Software Engineer":   ["python", "algorithms", "data structures", "git", "system design"],
    "AI Researcher":       ["python", "deep learning", "mathematics", "pytorch", "research"],
    "Product Manager":     ["communication", "agile", "analytics", "roadmapping", "stakeholder management"],
    "Cloud Architect":     ["aws", "azure", "docker", "kubernetes", "networking", "security"],
}


class JobMatchingService:

    # ── Student Profile → Text ─────────────────────────────────────

    @staticmethod
    def profile_to_text(skill_entries: list[dict]) -> str:
        """
        Convert a student's skill entries into a searchable text document.
        Weights Advanced skills higher by repeating them.
        """
        parts = []
        for entry in skill_entries:
            name = entry.get("skill_name", "").lower()
            level = entry.get("level", "Beginner")
            score = entry.get("score", 0)

            if level == "Advanced" or score >= 70:
                parts.extend([name] * 3)
            elif level == "Intermediate" or score >= 40:
                parts.extend([name] * 2)
            else:
                parts.append(name)

        return " ".join(parts)

    # ── Content-Based Matching ─────────────────────────────────────

    @classmethod
    def match_jobs(
        cls,
        student_skill_entries: list[dict],
        job_listings: list[dict],
        top_n: int = 10,
    ) -> list[JobMatch]:
        """
        Rank job listings by cosine similarity to student's skill profile.

        job_listings: list of dicts from JobListing model
        Returns top_n JobMatch objects sorted by match_score desc.
        """
        if not job_listings:
            return []

        vectorizer = ModelLoader.job_vectorizer
        student_text = cls.profile_to_text(student_skill_entries)

        try:
            # Build corpus: student profile + all job descriptions
            job_texts = [
                " ".join(j.get("required_skills", []) + j.get("preferred_skills", []) or [])
                for j in job_listings
            ]
            corpus = [student_text] + job_texts

            if hasattr(vectorizer, "vocabulary_"):
                # Already fitted — transform only
                vectors = vectorizer.transform(corpus)
            else:
                # First run — fit and transform
                vectors = vectorizer.fit_transform(corpus)

            student_vec = vectors[0]
            job_vecs    = vectors[1:]

            scores = cosine_similarity(student_vec, job_vecs)[0]

        except Exception as e:
            logger.warning(f"TF-IDF matching failed: {e} — using keyword overlap")
            scores = cls._keyword_overlap_scores(student_text, job_listings)

        # Build results
        matches = []
        student_skill_names = {e["skill_name"].lower() for e in student_skill_entries if e.get("score", 0) >= 40}

        for i, job in enumerate(job_listings):
            required = [s.lower() for s in (job.get("required_skills") or [])]
            matched  = [s for s in required if s in student_skill_names]
            missing  = [s for s in required if s not in student_skill_names]

            sal_min = job.get("salary_min")
            sal_max = job.get("salary_max")
            salary_range = f"${sal_min:,}–${sal_max:,}" if sal_min and sal_max else None

            matches.append(JobMatch(
                job_id       = str(job.get("id", i)),
                title        = job.get("title", "Unknown"),
                company      = job.get("company", "Unknown"),
                location     = job.get("location", "Remote"),
                match_score  = round(float(scores[i]), 3),
                matched_skills = matched,
                missing_skills = missing,
                salary_range = salary_range,
                job_type     = job.get("job_type", "full_time"),
                apply_url    = job.get("apply_url"),
            ))

        matches.sort(key=lambda m: m.match_score, reverse=True)
        return matches[:top_n]

    @staticmethod
    def _keyword_overlap_scores(student_text: str, jobs: list[dict]) -> np.ndarray:
        """Simple keyword overlap scoring as TF-IDF fallback."""
        student_words = set(student_text.lower().split())
        scores = []
        for job in jobs:
            req = " ".join(job.get("required_skills", []) or []).lower().split()
            job_words = set(req)
            if not job_words:
                scores.append(0.0)
            else:
                overlap = len(student_words & job_words) / len(job_words)
                scores.append(overlap)
        return np.array(scores)

    # ── Career Recommendation ──────────────────────────────────────

    @classmethod
    def generate_career_recommendation(
        cls,
        skill_entries: list[dict],
        top_job_matches: list[JobMatch],
    ) -> CareerRecommendation:
        """
        Generate a holistic career recommendation:
          - Top matching roles
          - Missing skills with courses
          - Step-by-step career roadmap
        """
        student_skills = {e["skill_name"].lower(): e["score"] for e in skill_entries}

        # Identify best-fit roles based on skill overlap
        role_scores = {}
        for role, required in ROLE_SKILL_MAP.items():
            matched = sum(1 for s in required if s in student_skills and student_skills[s] >= 40)
            role_scores[role] = matched / len(required)

        sorted_roles = sorted(role_scores.items(), key=lambda x: x[1], reverse=True)
        top_roles = [r for r, _ in sorted_roles[:3]]

        # Aggregate missing skills from top 5 job matches
        all_missing: dict[str, int] = {}
        for match in top_job_matches[:5]:
            for skill in match.missing_skills:
                all_missing[skill.lower()] = all_missing.get(skill.lower(), 0) + 1

        missing_skills_ranked = sorted(all_missing.items(), key=lambda x: x[1], reverse=True)

        # Build missing skill objects with resources
        missing_with_resources = []
        for skill, freq in missing_skills_ranked[:8]:
            resource = LEARNING_RESOURCES.get(skill, {
                "platform": "YouTube",
                "title": f"Learn {skill.title()}",
                "url": f"https://youtube.com/results?search_query=learn+{skill.replace(' ', '+')}",
            })
            missing_with_resources.append({
                "skill": skill.title(),
                "importance": "High" if freq >= 3 else "Medium" if freq >= 2 else "Low",
                "platform": resource["platform"],
                "course": resource["title"],
                "url": resource["url"],
            })

        # Learning resources (top 5 unique)
        seen_platforms = set()
        resources = []
        for item in missing_with_resources[:5]:
            if item["platform"] not in seen_platforms:
                resources.append({
                    "title": item["course"],
                    "platform": item["platform"],
                    "url": item["url"],
                    "skill": item["skill"],
                })
                seen_platforms.add(item["platform"])

        # Career roadmap (role-specific)
        target_role = top_roles[0] if top_roles else "Software Engineer"
        roadmap = cls._build_roadmap(target_role, missing_with_resources[:3])

        return CareerRecommendation(
            recommended_roles  = top_roles,
            missing_skills     = missing_with_resources,
            learning_resources = resources,
            career_roadmap     = roadmap,
            top_matches        = top_job_matches,
        )

    @staticmethod
    def _build_roadmap(target_role: str, missing_skills: list[dict]) -> list[dict]:
        """Generate a 4-step career development roadmap."""
        skill_names = [s["skill"] for s in missing_skills[:3]]
        return [
            {
                "step": 1,
                "phase": "Skill Gap Closure",
                "action": f"Complete courses for: {', '.join(skill_names) or 'core skills'}",
                "timeline": "0–3 months",
                "milestone": "Project portfolio or certification",
            },
            {
                "step": 2,
                "phase": "Portfolio Building",
                "action": "Build 2–3 domain-specific projects on GitHub",
                "timeline": "3–6 months",
                "milestone": "Public GitHub profile with starred repos",
            },
            {
                "step": 3,
                "phase": "Industry Exposure",
                "action": f"Apply for internship or junior {target_role} positions",
                "timeline": "6–9 months",
                "milestone": "First interview or offer",
            },
            {
                "step": 4,
                "phase": "Career Launch",
                "action": f"Join a company as {target_role}. Continue upskilling.",
                "timeline": "9–12 months",
                "milestone": f"Full-time {target_role} role",
            },
        ]
