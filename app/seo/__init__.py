"""SEO analysis and scoring package."""

from app.seo.broken_links import analyze_broken_links
from app.seo.headings import analyze_headings
from app.seo.images import analyze_images
from app.seo.scoring import METRIC_WEIGHTS, calculate_overall_score
from app.seo.structured_data import analyze_structured_data
from app.seo.title_meta import analyze_title_and_meta

__all__ = [
    "METRIC_WEIGHTS",
    "analyze_broken_links",
    "analyze_headings",
    "analyze_images",
    "analyze_structured_data",
    "analyze_title_and_meta",
    "calculate_overall_score",
]
