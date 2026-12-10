"""FastAPI HTTP route definitions (kept separate from crawling and SEO logic)."""

from __future__ import annotations

import logging

from fastapi import APIRouter, status
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.crawler.crawler import CrawlNetworkError, CrawlTimeoutError
from app.crawler.url_utils import SSRFSecurityError, URLValidationError
from app.schemas.audit import AuditRequest, AuditResponse, ErrorResponse
from app.services.audit_service import run_website_audit

logger = logging.getLogger(__name__)

router = APIRouter()


def _error_response(status_code: int, error: str, detail: str) -> JSONResponse:
    payload = ErrorResponse(error=error, detail=detail, status_code=status_code)
    return JSONResponse(status_code=status_code, content=payload.model_dump())


@router.get("/health", tags=["Health"], summary="Application health check")
def health_check() -> dict[str, object]:
    """Return service health status without exposing secrets."""
    settings = get_settings()
    api_key = settings.gemini_api_key.strip().lower()
    gemini_configured = bool(api_key) and api_key not in {"your_api_key_here", "replace_me"}
    return {
        "status": "healthy",
        "service": "AI Marketing Intelligence Assistant",
        "gemini_configured": gemini_configured,
    }


@router.post(
    "/api/audit",
    tags=["SEO Audit"],
    summary="Run a website SEO audit",
    response_model=AuditResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid or unsafe URL"},
        502: {"model": ErrorResponse, "description": "Target website unreachable or returned error"},
        504: {"model": ErrorResponse, "description": "Target website request timed out"},
    },
)
def create_audit(request: AuditRequest):
    """Crawl the supplied website URL, evaluate five SEO metrics, and return recommendations."""
    try:
        return run_website_audit(request)
    except URLValidationError as exc:
        logger.info("Invalid URL rejected: %s", exc)
        return _error_response(status.HTTP_400_BAD_REQUEST, "invalid_url", str(exc))
    except SSRFSecurityError as exc:
        logger.warning("Unsafe URL blocked by SSRF policy: %s", exc)
        return _error_response(status.HTTP_400_BAD_REQUEST, "blocked_url", str(exc))
    except CrawlTimeoutError as exc:
        logger.warning("Crawl timed out for %s: %s", request.url, exc)
        return _error_response(status.HTTP_504_GATEWAY_TIMEOUT, "crawl_timeout", str(exc))
    except CrawlNetworkError as exc:
        logger.warning("Crawl network error for %s: %s", request.url, exc)
        return _error_response(status.HTTP_502_BAD_GATEWAY, "crawl_failed", str(exc))
    except Exception as exc:
        logger.exception("Unexpected error during SEO audit")
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "internal_error",
            f"Unexpected server error: {type(exc).__name__}",
        )
