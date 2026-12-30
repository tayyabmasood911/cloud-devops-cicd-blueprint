"""FastAPI sample service for the Cloud DevOps CI/CD Blueprint."""

from __future__ import annotations

from datetime import datetime, timezone
import os
import platform
import socket

from fastapi import FastAPI
from fastapi.responses import JSONResponse


APP_NAME = os.getenv("APP_NAME", "cloud-devops-cicd-blueprint")
APP_VERSION = os.getenv("APP_VERSION", "1.0.0")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    service = FastAPI(
        title=APP_NAME,
        version=APP_VERSION,
        description="Minimal HTTP API used to exercise the container, Kubernetes, and CI/CD blueprint.",
    )

    @service.get("/", tags=["meta"])
    def root() -> dict[str, object]:
        return {
            "service": APP_NAME,
            "version": APP_VERSION,
            "environment": os.getenv("ENVIRONMENT", "development"),
            "status": "ok",
            "endpoints": ["/healthz", "/readyz", "/api/info"],
        }

    @service.get("/healthz", tags=["probes"])
    def healthz() -> dict[str, str]:
        return {
            "status": "ok",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    @service.get("/readyz", tags=["probes"])
    def readyz() -> JSONResponse:
        ready = os.getenv("APP_READY", "true").lower() not in {"0", "false", "no"}
        payload = {
            "status": "ready" if ready else "not_ready",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        return JSONResponse(content=payload, status_code=200 if ready else 503)

    @service.get("/api/info", tags=["meta"])
    def api_info() -> dict[str, str]:
        return {
            "service": APP_NAME,
            "version": APP_VERSION,
            "environment": os.getenv("ENVIRONMENT", "development"),
            "log_level": os.getenv("LOG_LEVEL", "info"),
            "python_version": platform.python_version(),
            "hostname": socket.gethostname(),
        }

    return service


app = create_app()
