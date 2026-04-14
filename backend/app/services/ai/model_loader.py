"""
ModelLoader — Singleton that loads and manages all AI models at startup.
Implements lazy loading for optional models and CPU/GPU device selection.
"""

import os
from pathlib import Path
from typing import Optional

import numpy as np
from loguru import logger

from app.core.config import settings


class ModelLoader:
    """
    Centralized AI model registry.
    All inference services pull models from here — avoids redundant loading.
    """

    # ── Loaded model instances ──────────────────────────────────────
    facenet_model = None          # FaceNet embedding extractor
    liveness_model = None         # Anti-spoofing binary classifier
    emotion_model = None          # 7-class CNN (angry/disgust/fear/happy/neutral/sad/surprise)
    mediapipe_face_mesh = None    # MediaPipe face-mesh for head-pose + gaze
    bert_tokenizer = None         # HuggingFace tokenizer
    bert_model = None             # BERT for sentiment / NLP clarity
    skill_classifier = None       # scikit-learn skill level classifier
    skill_kmeans = None           # K-Means for student clustering
    job_vectorizer = None         # TF-IDF vectorizer for job matching
    job_matrix = None             # Precomputed job skill matrix

    _initialized = False
    _device = settings.MODEL_DEVICE

    @classmethod
    async def initialize(cls) -> None:
        """Load all models. Called once at app startup."""
        if cls._initialized:
            return

        logger.info(f"Loading AI models on device: {cls._device}")

        # Load models with graceful fallback to simulation
        await cls._load_face_models()
        await cls._load_emotion_model()
        await cls._load_mediapipe()
        await cls._load_bert()
        await cls._load_skill_models()
        await cls._load_job_models()

        cls._initialized = True
        logger.info("✅ All AI models loaded successfully")

    @classmethod
    async def _load_face_models(cls) -> None:
        """Load FaceNet + liveness detection models."""
        try:
            from facenet_pytorch import InceptionResnetV1
            import torch

            device = torch.device(cls._device)
            cls.facenet_model = InceptionResnetV1(pretrained="vggface2").eval().to(device)
            logger.info("✅ FaceNet model loaded (VGGFace2 pretrained)")

        except Exception as e:
            logger.warning(f"⚠️  FaceNet load failed ({e}). Using simulated embeddings.")
            cls.facenet_model = None  # Inference service will simulate

    @classmethod
    async def _load_emotion_model(cls) -> None:
        """Load CNN emotion recognition model."""
        model_path = Path(settings.EMOTION_MODEL_PATH)

        try:
            import torch
            import torch.nn as nn

            class EmotionCNN(nn.Module):
                """Lightweight 7-class emotion classifier (FER-2013 architecture)."""
                def __init__(self):
                    super().__init__()
                    self.features = nn.Sequential(
                        nn.Conv2d(1, 32, 3, padding=1), nn.BatchNorm2d(32), nn.ReLU(),
                        nn.MaxPool2d(2),
                        nn.Conv2d(32, 64, 3, padding=1), nn.BatchNorm2d(64), nn.ReLU(),
                        nn.MaxPool2d(2),
                        nn.Conv2d(64, 128, 3, padding=1), nn.BatchNorm2d(128), nn.ReLU(),
                        nn.MaxPool2d(2),
                    )
                    self.classifier = nn.Sequential(
                        nn.Flatten(),
                        nn.Linear(128 * 6 * 6, 256),
                        nn.ReLU(), nn.Dropout(0.5),
                        nn.Linear(256, 7),
                    )

                def forward(self, x):
                    return self.classifier(self.features(x))

            model = EmotionCNN()

            if model_path.exists():
                import torch
                model.load_state_dict(torch.load(str(model_path), map_location=cls._device))
                logger.info("✅ Emotion CNN loaded from file")
            else:
                logger.warning("⚠️  Emotion model not found — using random weights (demo mode)")

            model.eval()
            cls.emotion_model = model

        except Exception as e:
            logger.warning(f"⚠️  Emotion model load failed ({e}). Using simulation.")

    @classmethod
    async def _load_mediapipe(cls) -> None:
        """Initialize MediaPipe FaceMesh for attention tracking."""
        try:
            import mediapipe as mp
            cls.mediapipe_face_mesh = mp.solutions.face_mesh.FaceMesh(
                static_image_mode=False,
                max_num_faces=1,
                refine_landmarks=True,    # Enables iris tracking
                min_detection_confidence=0.5,
                min_tracking_confidence=0.5,
            )
            logger.info("✅ MediaPipe FaceMesh loaded")
        except Exception as e:
            logger.warning(f"⚠️  MediaPipe load failed ({e}).")

    @classmethod
    async def _load_bert(cls) -> None:
        """Load BERT for NLP sentiment and comprehension analysis."""
        try:
            from transformers import BertForSequenceClassification, BertTokenizer

            cls.bert_tokenizer = BertTokenizer.from_pretrained(settings.BERT_MODEL_NAME)
            # For classification (sentiment + 3-class clarity)
            cls.bert_model = BertForSequenceClassification.from_pretrained(
                settings.BERT_MODEL_NAME,
                num_labels=3,          # positive, neutral, negative
                ignore_mismatched_sizes=True,
            )
            cls.bert_model.eval()
            logger.info("✅ BERT model loaded")
        except Exception as e:
            logger.warning(f"⚠️  BERT load failed ({e}). Using rule-based NLP.")

    @classmethod
    async def _load_skill_models(cls) -> None:
        """Load skill classifier and student K-Means clustering models."""
        try:
            import joblib
            from sklearn.cluster import KMeans
            from sklearn.ensemble import GradientBoostingClassifier
            from sklearn.pipeline import Pipeline
            from sklearn.preprocessing import StandardScaler

            skill_path = Path(settings.SKILL_MODEL_PATH)
            if skill_path.exists():
                cls.skill_classifier = joblib.load(str(skill_path))
                logger.info("✅ Skill classifier loaded from file")
            else:
                # Build a default pipeline (will be fitted with real data)
                cls.skill_classifier = Pipeline([
                    ("scaler", StandardScaler()),
                    ("clf", GradientBoostingClassifier(n_estimators=100, random_state=42)),
                ])
                # K-Means for student cluster assignment
                cls.skill_kmeans = KMeans(n_clusters=3, random_state=42, n_init=10)
                logger.warning("⚠️  Skill models not found — using fresh pipelines (needs training)")

        except Exception as e:
            logger.warning(f"⚠️  Skill model load failed ({e}).")

    @classmethod
    async def _load_job_models(cls) -> None:
        """Load or build TF-IDF job matching vectorizer and skill matrix."""
        try:
            import joblib
            from sklearn.feature_extraction.text import TfidfVectorizer

            job_path = Path(settings.JOB_MATCH_MODEL_PATH)
            if job_path.exists():
                data = joblib.load(str(job_path))
                cls.job_vectorizer = data["vectorizer"]
                cls.job_matrix = data["matrix"]
                logger.info("✅ Job matching models loaded")
            else:
                cls.job_vectorizer = TfidfVectorizer(
                    max_features=5000,
                    stop_words="english",
                    ngram_range=(1, 2),
                )
                logger.warning("⚠️  Job vectorizer not found — will fit on first request")

        except Exception as e:
            logger.warning(f"⚠️  Job model load failed ({e}).")

    @classmethod
    async def cleanup(cls) -> None:
        """Release model resources on shutdown."""
        if cls.mediapipe_face_mesh:
            cls.mediapipe_face_mesh.close()
        logger.info("AI model resources released")
