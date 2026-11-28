"""Adaptive learning utilities."""

from .classifier import classify_mistake, supported_categories
from .engine import recommend_next
from .srs import schedule_review

__all__ = ["classify_mistake", "schedule_review", "recommend_next", "supported_categories"]
