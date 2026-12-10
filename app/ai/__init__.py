"""Python rule-based SEO recommendation package (no external API key required)."""

from app.ai.recommendations import (
    BaseRecommendationEngine,
    PythonRuleBasedRecommendationEngine,
    generate_recommendations,
)

__all__ = [
    "BaseRecommendationEngine",
    "PythonRuleBasedRecommendationEngine",
    "generate_recommendations",
]
