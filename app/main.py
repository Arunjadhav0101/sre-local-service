import logging
import os

from fastapi import FastAPI
from pydantic import BaseModel

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger("sre-local-service")

SERVICE_NAME = os.getenv("SERVICE_NAME", "sre-local-service")
SERVICE_VERSION = os.getenv("SERVICE_VERSION", "1.0.0")


class RootResponse(BaseModel):
    service: str
    version: str
    message: str


class HealthResponse(BaseModel):
    status: str


app = FastAPI(
    title=SERVICE_NAME,
    version=SERVICE_VERSION,
    description="Small production-minded HTTP service for local SRE verification.",
)


@app.get("/", response_model=RootResponse)
def read_root() -> RootResponse:
    """Return service metadata and a status message."""
    return RootResponse(
        service=SERVICE_NAME,
        version=SERVICE_VERSION,
        message="Service is running",
    )


@app.get("/health", response_model=HealthResponse, status_code=200)
def health_check() -> HealthResponse:
    """Return service health status for Docker and local readiness checks."""
    return HealthResponse(status="healthy")
