"""AI recommendation generation package."""

from app.ai.recommendations import (
    generate_recommendations,
    generate_rule_based_recommendations,
)

__all__ = [
    "generate_recommendations",
    "generate_rule_based_recommendations",
]
