"""
E-Commerce Big Data Platform — FastAPI Application Entry Point
"""
import time
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.core.exceptions import (
    NotFoundError, not_found_handler, general_exception_handler
)
from app.api import auth, users, products, recommendations, analytics, segments, streaming, system
from app.db.database import engine

settings = get_settings()
configure_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown lifecycle."""
    logger.info("Starting E-Commerce Big Data Platform", version=settings.APP_VERSION)
    yield
    logger.info("Shutting down")
    await engine.dispose()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="""
## E-Commerce Big Data Recommendation System

Production-style Big Data analytics and recommendation platform.

**Technologies:** Apache Spark · Hadoop HDFS · Apache Kafka · PostgreSQL · Redis

**Features:**
- ALS Collaborative Filtering recommendations
- K-Means customer segmentation
- Real-time streaming analytics
- Sales intelligence & reporting
    """,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

# ── Middleware ────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:3001",
        "http://localhost:3002",
        "http://localhost:3003",
        "http://localhost:3004",
        "http://localhost:3005",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:3001",
        "http://127.0.0.1:3005",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)


@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    start = time.monotonic()
    request_id = request.headers.get("X-Request-ID", f"{time.time():.0f}")
    response = await call_next(request)
    latency = (time.monotonic() - start) * 1000
    logger.info(
        "request",
        method=request.method,
        path=request.url.path,
        status=response.status_code,
        latency_ms=round(latency, 2),
        request_id=request_id,
    )
    response.headers["X-Request-ID"]    = request_id
    response.headers["X-Response-Time"] = f"{latency:.2f}ms"
    return response


# ── Exception handlers ────────────────────────────
app.add_exception_handler(NotFoundError, not_found_handler)
app.add_exception_handler(Exception,     general_exception_handler)

# ── Routers ───────────────────────────────────────
PREFIX = settings.API_V1_PREFIX

app.include_router(auth.router,            prefix=PREFIX)
app.include_router(users.router,           prefix=PREFIX)
app.include_router(products.router,        prefix=PREFIX)
app.include_router(recommendations.router, prefix=PREFIX)
app.include_router(analytics.router,       prefix=PREFIX)
app.include_router(segments.router,        prefix=PREFIX)
app.include_router(streaming.router,       prefix=PREFIX)
app.include_router(system.router,          prefix=PREFIX)


# ── Root ──────────────────────────────────────────
@app.get("/", include_in_schema=False)
async def root():
    return {
        "name":    settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs":    "/docs",
        "health":  f"{PREFIX}/system/health",
    }


@app.get(f"{PREFIX}/system/health/simple", include_in_schema=False)
async def simple_health():
    return {"status": "ok"}
