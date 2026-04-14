"""Structured logging setup with loguru."""
import sys
from loguru import logger


def setup_logging():
    logger.remove()
    logger.add(
        sys.stderr,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{line}</cyan> — <level>{message}</level>",
        level="DEBUG",
        colorize=True,
    )
    logger.add("logs/nexus.log", rotation="10 MB", retention="7 days", level="INFO")
    return logger
