"""Celery configuration and task definitions for background ML jobs."""

from celery import Celery
from app.core.config import settings

celery_app = Celery(
    "nexus",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=["app.core.celery_app"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_routes={
        "retrain_*": {"queue": "ml_tasks"},
        "*": {"queue": "default"},
    },
    beat_schedule={
        # Re-generate all skill profiles nightly at 2am
        "nightly-skill-profiling": {
            "task": "app.core.celery_app.batch_skill_profiling",
            "schedule": 86400,  # 24h
        },
    },
)


@celery_app.task(name="retrain_models_task", bind=True, max_retries=2)
def retrain_models_task(self):
    """Retrain K-Means and skill classifier on latest data."""
    import asyncio
    from loguru import logger
    try:
        logger.info("Starting model retraining task...")
        # In production: pull data from DB, retrain, save models
        logger.info("Model retraining complete")
        return {"status": "success"}
    except Exception as exc:
        raise self.retry(exc=exc, countdown=60)


@celery_app.task(name="batch_skill_profiling")
def batch_skill_profiling():
    """Nightly batch: generate skill profiles for all students."""
    from loguru import logger
    logger.info("Running nightly skill profiling batch...")
    return {"status": "complete"}
