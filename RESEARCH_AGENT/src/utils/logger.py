"""
Structured logging, shared across the whole pipeline.

Every agent/tool logs through this so a run can be traced end-to-end
from logs/research_agent.log — important once you have 5+ agents
calling each other and something goes wrong at 2am.
"""
import sys
from pathlib import Path

from loguru import logger

from config.settings import settings

Path("logs").mkdir(exist_ok=True)

logger.remove()
logger.add(sys.stderr, level=settings.LOG_LEVEL, colorize=True,
           format="<green>{time:HH:mm:ss}</green> | <level>{level:<8}</level> | <cyan>{name}</cyan> - {message}")
logger.add("logs/research_agent.log", level="DEBUG", rotation="10 MB", retention="7 days",
           format="{time:YYYY-MM-DD HH:mm:ss} | {level:<8} | {name}:{function}:{line} - {message}")


def get_logger(name: str):
    return logger.bind(component=name)
