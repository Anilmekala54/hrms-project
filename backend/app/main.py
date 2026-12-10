import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.datastructures import MutableHeaders
from sqlalchemy import text

from app.core.config import settings
from app.database import engine
from app.routes import (
    attendance, auth, dashboard, departments, designations, employees, holidays, leave, profile, reports,
)
from app.routes import settings as settings_routes  # "settings" is already the app config here

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("hrms")

# Swagger UI (/docs) and the OpenAPI schema are turned off in production
# unless ENABLE_API_DOCS=true, so the full API map is not public.
docs = settings.docs_enabled
app = FastAPI(
    title="HRMS API",
    description="Human Resource Management System",
    version="1.0.0",
    docs_url="/docs" if docs else None,
    redoc_url="/redoc" if docs else None,
    openapi_url="/openapi.json" if docs else None,
)

# Only the frontend URLs listed in CORS_ORIGINS may call the API from a browser.
# (In production the frontend and API share one domain behind Nginx, so this is
# a second line of defence.)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=False,  # we use Authorization headers, not cookies
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

class NoStoreApiResponses:
    """Adds "Cache-Control: no-store" to every /api response (unless a route set its own),
    so browsers, the installed app and any proxy never keep a copy of personal data,
    attendance, leave or tokens. Plain ASGI middleware, so file downloads stream as before."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not scope["path"].startswith("/api/"):
            await self.app(scope, receive, send)
            return

        async def send_with_header(message):
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                if "cache-control" not in headers:
                    headers["Cache-Control"] = "no-store"
            await send(message)

        await self.app(scope, receive, send_with_header)


app.add_middleware(NoStoreApiResponses)

# All API routes live under /api
app.include_router(auth.router, prefix="/api")
app.include_router(departments.router, prefix="/api")
app.include_router(designations.router, prefix="/api")
app.include_router(employees.router, prefix="/api")
app.include_router(dashboard.router, prefix="/api")
app.include_router(profile.router, prefix="/api")
app.include_router(attendance.router, prefix="/api")
app.include_router(leave.router, prefix="/api")
app.include_router(holidays.router, prefix="/api")
app.include_router(reports.router, prefix="/api")
app.include_router(settings_routes.router, prefix="/api")


@app.get("/")
def home():
    return {
        "message": "HRMS Backend is running successfully"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


@app.get("/health/db")
def check_database():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "success",
            "message": "MySQL database connected successfully"
        }

    except Exception:
        # Full details go to the server log only: the raw error can contain
        # the database host and user name, which must not be public.
        logger.exception("Database health check failed")
        return JSONResponse(
            status_code=503,
            content={"status": "error", "message": "Database is not reachable"},
        )


logger.info(
    "HRMS API started (environment=%s, docs=%s)",
    settings.environment, "on" if docs else "off",
)
