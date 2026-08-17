import time
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.api import admin, auth, dashboard
from app.core.config import PHOTO_DIR, get_settings
from app.core.logging import get_logger, setup_logging
from app.db import get_store
from app.services.errors import ServiceError
from app.services.seed import seed

settings = get_settings()
setup_logging()
logger = get_logger("app")

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="BNI Referral Portal", version="0.2.0")

store = get_store()
seed(store)

app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(admin.router)

app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
PHOTO_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/media", StaticFiles(directory=PHOTO_DIR), name="media")

templates = Jinja2Templates(directory=BASE_DIR / "templates")

PAGES: dict[str, str] = {
    "/": "dashboard.html",
    "/login": "login.html",
    "/admin": "admin.html",
}


@app.middleware("http")
async def request_logging(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = (time.perf_counter() - start) * 1000
    if request.url.path.startswith("/api"):
        logger.info(
            "%s %s -> %s (%.1fms)",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
        )
        response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(ServiceError)
async def service_error_handler(request: Request, exc: ServiceError):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message, "code": exc.code})


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail, "code": "error"})


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    for err in exc.errors():
        if err.get("type") == "value_error":
            detail = str(err.get("msg", "")).removeprefix("Value error, ").strip()
            return JSONResponse(status_code=422, content={"detail": detail, "code": "invalid_input"})
    return JSONResponse(
        status_code=422,
        content={"detail": "Please check the details you entered and try again.", "code": "invalid_input"},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path, exc_info=exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "Something went wrong on our side. Please try again.", "code": "internal_error"},
    )


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/manifest.webmanifest")
def manifest():
    return JSONResponse(
        {
            "name": "BNI Referral Portal",
            "short_name": "Referrals",
            "description": "BNI-style referral portal for your chapter.",
            "start_url": "/",
            "scope": "/",
            "display": "standalone",
            "orientation": "portrait",
            "background_color": "#f2f5f8",
            "theme_color": "#0b5394",
            "icons": [
                {
                    "src": "/static/img/icon-192.png",
                    "sizes": "192x192",
                    "type": "image/png",
                    "purpose": "any",
                },
                {
                    "src": "/static/img/icon-512.png",
                    "sizes": "512x512",
                    "type": "image/png",
                    "purpose": "any maskable",
                },
            ],
        },
        media_type="application/manifest+json",
    )


@app.get("/{path:path}", include_in_schema=False)
def serve_page(path: str, request: Request):
    template = PAGES.get(f"/{path}")
    if template is None:
        raise HTTPException(status_code=404, detail="Not found")
    return templates.TemplateResponse(request, template)
