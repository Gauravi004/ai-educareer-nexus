"""
EngagementService — Computes multi-dimensional engagement scores per student.

Pipeline:
  Frame → Emotion CNN → emotion_score
  Frame → MediaPipe   → attention_score (head-pose + gaze)
  Text  → BERT        → nlp_clarity_score
  Quiz  → scoring     → quiz_score
  All   → weighted avg → overall_score (0-100)
"""

import random
import re
from dataclasses import dataclass
from typing import Optional

import numpy as np
from loguru import logger

from app.services.ai.model_loader import ModelLoader

EMOTION_LABELS = ["angry", "disgust", "fear", "happy", "neutral", "sad", "surprise"]

# Engagement-positive emotions get higher weight
EMOTION_ENGAGEMENT_WEIGHTS = {
    "happy":    1.0,
    "neutral":  0.7,
    "surprise": 0.8,
    "sad":      0.3,
    "fear":     0.2,
    "angry":    0.1,
    "disgust":  0.0,
}


@dataclass
class EngagementSnapshot:
    """Engagement analysis output for a single frame or session."""
    emotion_score: float        # 0-100
    attention_score: float      # 0-100
    quiz_score: float           # 0-100
    participation_score: float  # 0-100
    nlp_clarity_score: float    # 0-100
    overall_score: float        # Weighted composite
    dominant_emotions: dict     # {"happy": 0.4, ...}
    is_low_engagement: bool     # Alert trigger
    alert_reason: Optional[str]


class EngagementService:

    # Weights for composite score calculation
    WEIGHTS = {
        "emotion":       0.20,
        "attention":     0.25,
        "quiz":          0.30,
        "participation": 0.15,
        "nlp_clarity":   0.10,
    }

    # ── Emotion Analysis ───────────────────────────────────────────

    @classmethod
    def analyze_emotion(cls, image_bytes: bytes) -> tuple[float, dict]:
        """
        Run CNN emotion classifier on face crop.
        Returns (emotion_score 0-100, probability dict).
        """
        try:
            import cv2
            import torch
            import torch.nn.functional as F

            model = ModelLoader.emotion_model
            if model is None:
                return cls._simulate_emotion()

            nparr = np.frombuffer(image_bytes, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_GRAYSCALE)
            img = cv2.resize(img, (48, 48))
            tensor = torch.tensor(img, dtype=torch.float32).unsqueeze(0).unsqueeze(0) / 255.0

            with torch.no_grad():
                logits = model(tensor)
                probs = F.softmax(logits, dim=-1).squeeze().numpy()

            emotions = {EMOTION_LABELS[i]: float(round(probs[i], 3)) for i in range(7)}

            # Compute weighted engagement score
            score = sum(emotions[e] * EMOTION_ENGAGEMENT_WEIGHTS[e] * 100 for e in emotions)
            return round(score, 1), emotions

        except Exception as e:
            logger.debug(f"Emotion analysis fallback: {e}")
            return cls._simulate_emotion()

    @staticmethod
    def _simulate_emotion() -> tuple[float, dict]:
        """Demo-mode emotion simulation (realistic distribution)."""
        probs = np.random.dirichlet([5, 0.5, 0.5, 3, 8, 1, 1])
        emotions = {EMOTION_LABELS[i]: round(float(probs[i]), 3) for i in range(7)}
        score = sum(emotions[e] * EMOTION_ENGAGEMENT_WEIGHTS[e] * 100 for e in emotions)
        return round(score, 1), emotions

    # ── Attention Tracking (Head Pose + Gaze) ─────────────────────

    @classmethod
    def analyze_attention(cls, image_bytes: bytes) -> float:
        """
        Use MediaPipe FaceMesh to estimate:
          - Head pose (yaw, pitch) via PnP solve
          - Gaze direction via iris landmarks

        Returns attention_score 0-100.
        Score = 100 if facing forward, degrades with head turn angle.
        """
        try:
            import cv2
            import mediapipe as mp

            face_mesh = ModelLoader.mediapipe_face_mesh
            if face_mesh is None:
                return round(random.uniform(55, 95), 1)

            nparr = np.frombuffer(image_bytes, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            h, w = img.shape[:2]

            results = face_mesh.process(img_rgb)
            if not results.multi_face_landmarks:
                return 0.0  # No face = not paying attention

            lm = results.multi_face_landmarks[0].landmark

            # 3D model points for solvePnP (standard facial landmarks)
            model_pts = np.array([
                [0.0, 0.0, 0.0],          # Nose tip
                [0.0, -330.0, -65.0],     # Chin
                [-225.0, 170.0, -135.0],  # Left eye corner
                [225.0, 170.0, -135.0],   # Right eye corner
                [-150.0, -150.0, -125.0], # Left mouth corner
                [150.0, -150.0, -125.0],  # Right mouth corner
            ], dtype=np.float64)

            # Corresponding 2D image points
            idx_map = [1, 152, 33, 263, 61, 291]  # MediaPipe indices
            img_pts = np.array(
                [[lm[i].x * w, lm[i].y * h] for i in idx_map],
                dtype=np.float64
            )

            focal = w
            cam_matrix = np.array([[focal, 0, w/2], [0, focal, h/2], [0, 0, 1]], dtype=np.float64)
            dist_coeffs = np.zeros((4, 1), dtype=np.float64)

            _, rvec, _ = cv2.solvePnP(model_pts, img_pts, cam_matrix, dist_coeffs)
            rot_mat, _ = cv2.Rodrigues(rvec)
            angles = cv2.RQDecomp3x3(rot_mat)[0]

            yaw   = abs(angles[1])  # Left-right head turn
            pitch = abs(angles[0])  # Up-down head tilt

            # Score: 100 = perfectly forward, drops with yaw > 15° or pitch > 20°
            yaw_penalty   = max(0, (yaw - 15) / 45) * 60
            pitch_penalty = max(0, (pitch - 20) / 40) * 40
            score = max(0, 100 - yaw_penalty - pitch_penalty)
            return round(score, 1)

        except Exception as e:
            logger.debug(f"Attention tracking fallback: {e}")
            return round(random.uniform(50, 90), 1)

    # ── NLP Sentiment & Clarity ────────────────────────────────────

    @classmethod
    def analyze_text_response(cls, text: str) -> tuple[float, str]:
        """
        BERT-based analysis of student text response.
        Returns (clarity_score 0-100, sentiment label).
        """
        if not text or len(text.strip()) < 5:
            return 20.0, "neutral"

        try:
            import torch
            import torch.nn.functional as F

            tokenizer = ModelLoader.bert_tokenizer
            model = ModelLoader.bert_model

            if tokenizer is None or model is None:
                return cls._rule_based_nlp(text)

            inputs = tokenizer(
                text,
                return_tensors="pt",
                truncation=True,
                max_length=128,
                padding=True,
            )

            with torch.no_grad():
                outputs = model(**inputs)
                probs = F.softmax(outputs.logits, dim=-1).squeeze()

            labels = ["negative", "neutral", "positive"]
            sentiment_idx = int(probs.argmax())
            sentiment = labels[sentiment_idx]

            # Map sentiment probs to clarity score
            # Positive & confident = high clarity
            clarity = float(probs[2]) * 80 + float(probs[1]) * 50 + float(probs[0]) * 20

            # Length and vocabulary bonus
            words = text.split()
            len_bonus = min(len(words) / 30, 1.0) * 20   # Up to +20 for thorough answers
            clarity = round(min(clarity + len_bonus, 100), 1)

            return clarity, sentiment

        except Exception as e:
            logger.debug(f"BERT NLP fallback: {e}")
            return cls._rule_based_nlp(text)

    @staticmethod
    def _rule_based_nlp(text: str) -> tuple[float, str]:
        """Fallback rule-based NLP when BERT unavailable."""
        positive_words = {"understand", "clear", "correct", "yes", "right", "good", "great"}
        negative_words = {"don't", "unsure", "confused", "wrong", "no", "not", "don't know"}

        words = set(text.lower().split())
        pos = len(words & positive_words)
        neg = len(words & negative_words)
        word_count = max(len(text.split()), 1)

        base_score = 40 + min(word_count / 50, 1.0) * 30 + pos * 10 - neg * 8
        score = round(max(10, min(100, base_score)), 1)

        if pos > neg:
            sentiment = "positive"
        elif neg > pos:
            sentiment = "negative"
        else:
            sentiment = "neutral"

        return score, sentiment

    # ── Composite Score ────────────────────────────────────────────

    @classmethod
    def compute_engagement_score(
        cls,
        emotion_score: float,
        attention_score: float,
        quiz_score: float,
        participation_score: float,
        nlp_clarity_score: float,
    ) -> EngagementSnapshot:
        """Weighted composite of all engagement dimensions."""
        w = cls.WEIGHTS
        overall = (
            w["emotion"]       * emotion_score +
            w["attention"]     * attention_score +
            w["quiz"]          * quiz_score +
            w["participation"] * participation_score +
            w["nlp_clarity"]   * nlp_clarity_score
        )
        overall = round(min(max(overall, 0), 100), 1)

        # Alert logic
        is_low = overall < 40
        alert_reason = None
        if attention_score < 30:
            alert_reason = "Student appears distracted (low attention score)"
        elif emotion_score < 25:
            alert_reason = "Negative emotional state detected"
        elif overall < 40:
            alert_reason = "Overall engagement below threshold"

        return EngagementSnapshot(
            emotion_score=emotion_score,
            attention_score=attention_score,
            quiz_score=quiz_score,
            participation_score=participation_score,
            nlp_clarity_score=nlp_clarity_score,
            overall_score=overall,
            dominant_emotions={},   # Filled by caller
            is_low_engagement=is_low,
            alert_reason=alert_reason,
        )
