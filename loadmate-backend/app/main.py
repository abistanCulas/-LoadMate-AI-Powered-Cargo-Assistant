import uuid
from fastapi import FastAPI, Request, status, Depends
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging import setup_logging, logger
from app.api.deps import get_db
from app.api.v1.router import api_router

setup_logging()

app = FastAPI(
    title="LoadMate API",
    version="1.0.0",
    description="Multilingual Voice-Based Micro-Freight Dispatch Authoritative Backend",
    openapi_url="/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Configure CORS
origins = settings.CORS_ORIGINS if isinstance(settings.CORS_ORIGINS, list) else [settings.CORS_ORIGINS]
if "http://localhost:5173" not in origins:
    origins.append("http://localhost:5173")

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Standardized Error Exception Handlers
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    fields = []
    error_messages = []
    sanitized_errors = []
    for err in exc.errors():
        field_path = " -> ".join(str(loc) for loc in err.get("loc", []))
        fields.append(field_path)
        msg_str = str(err.get("msg", "invalid value"))
        error_messages.append(f"{field_path}: {msg_str}")
        sanitized_errors.append({
            "type": str(err.get("type", "")),
            "loc": [str(l) for l in err.get("loc", [])],
            "msg": msg_str,
            "input": str(err.get("input", "")),
        })

    req_id = f"req-{uuid.uuid4().hex[:8]}"
    msg = "; ".join(error_messages)
    details = {"errors": sanitized_errors, "fields": fields, "request_id": req_id}
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "code": "VALIDATION_ERROR",
            "message": msg,
            "details": details,
            "error": {
                "code": "VALIDATION_ERROR",
                "message": msg,
                "fields": fields,
                "request_id": req_id,
            }
        },
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    req_id = f"req-{uuid.uuid4().hex[:8]}"
    detail = exc.detail
    if isinstance(detail, dict) and "code" in detail:
        code = detail.get("code", "HTTP_ERROR")
        message = detail.get("message", "An error occurred")
        details = detail.get("details", {})
        fields = detail.get("fields", [])
    elif isinstance(detail, str):
        code = "HTTP_ERROR"
        message = detail
        details = {}
        fields = []
    else:
        code = "HTTP_ERROR"
        message = str(detail)
        details = {}
        fields = []

    if not details and fields:
        details = {"fields": fields}

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "code": code,
            "message": message,
            "details": details,
            "error": {
                "code": code,
                "message": message,
                "fields": fields,
                "details": details,
                "request_id": req_id,
            }
        },
    )


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    req_id = f"req-{uuid.uuid4().hex[:8]}"
    logger.error(f"Unhandled server error [ID: {req_id}]: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "code": "INTERNAL_SERVER_ERROR",
            "message": "An unexpected internal server error occurred.",
            "details": {"request_id": req_id},
            "error": {
                "code": "INTERNAL_SERVER_ERROR",
                "message": "An unexpected internal server error occurred.",
                "fields": [],
                "request_id": req_id,
            }
        },
    )


# Root health check endpoint
@app.get("/health", tags=["health"])
def root_health():
    return {
        "status": "ok",
        "service": "loadmate-api",
        "version": "1.0.0"
    }


@app.get("/health/ready", tags=["health"])
def root_health_ready(db: Session = Depends(get_db)):
    from sqlalchemy import text
    try:
        db.execute(text("SELECT 1"))
        return {
            "status": "ready",
            "service": "loadmate-api",
            "database": "connected"
        }
    except Exception as e:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "code": "DATABASE_UNAVAILABLE",
                "message": "Database ping failed",
                "details": {"error": str(e)},
                "error": {
                    "code": "DATABASE_UNAVAILABLE",
                    "message": "Database ping failed",
                    "fields": [],
                    "request_id": f"req-{uuid.uuid4().hex[:8]}"
                }
            }
        )


# Include API v1 routes
app.include_router(api_router, prefix=settings.API_V1_PREFIX)

