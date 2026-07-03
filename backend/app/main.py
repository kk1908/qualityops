"""
QualityOps — FastAPI Application Entry Point

Startup sequence:
  1. App created with metadata
  2. CORS configured for local React dev server
  3. Routes mounted
  4. /health endpoint registered
  5. Startup event: log config summary
"""

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routes.qualityops import router

settings = get_settings()
logging.basicConfig(level=getattr(logging, settings.log_level.upper(), logging.INFO))
logger = logging.getLogger("qualityops")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("=== QualityOps API starting ===")
    logger.info(f"  env:              {settings.app_env}")
    logger.info(f"  AI evaluator:     {'enabled (OpenAI)' if settings.use_ai_evaluator else 'mock (no API key)'}")
    logger.info(f"  database:         {settings.database_url[:40]}...")
    yield
    logger.info("=== QualityOps API shutting down ===")


app = FastAPI(
    title="QualityOps API",
    description=(
        "Quality decision engine for generated video jobs. "
        "Evaluates outputs across five dimensions and returns a structured verdict."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ---- CORS ----
# Allows the React dev server (port 3000 or 5173) to call the API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---- Routes ----
app.include_router(router)


# ---- Health check ----
@app.get("/health", tags=["Health"])
def health():
    return {
        "status": "ok",
        "service": "qualityops",
        "version": "1.0.0",
        "ai_evaluator": settings.use_ai_evaluator,
    }


@app.get("/", tags=["Root"])
def root():
    return {
        "message": "QualityOps API is running.",
        "docs": "/docs",
        "health": "/health",
    }
