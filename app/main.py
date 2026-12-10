"""FastAPI application entrypoint."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.config import configure_logging

configure_logging()

app = FastAPI(
    title="AI Marketing Intelligence Assistant API",
    description=(
        "Backend API for crawling product websites, evaluating five core SEO metrics, "
        "calculating an overall 0-100 SEO score, and generating prioritized recommendations."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

app.include_router(router)
