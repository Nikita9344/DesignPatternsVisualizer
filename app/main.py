"""HTTP layer: serves the single page and the pattern JSON it renders."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.requests import Request

from app import __version__, registry
from app.schemas import ROLE_INFO, Pattern, PatternSummary

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "templates"

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


def create_app() -> FastAPI:
    """Build the application. A factory keeps tests free to make isolated apps."""
    application = FastAPI(
        title="Design Patterns Visualizer",
        version=__version__,
        description="Step-by-step visual walkthroughs of design patterns in Java.",
    )
    application.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    @application.get("/", response_class=HTMLResponse, include_in_schema=False)
    def index(request: Request) -> HTMLResponse:
        return templates.TemplateResponse(request, "index.html")

    @application.get("/health", tags=["meta"])
    def health() -> dict[str, str]:
        return {"status": "ok", "version": __version__}

    @application.get("/api/roles", tags=["patterns"])
    def roles() -> dict[str, dict[str, str]]:
        """Role -> label and meaning, so the UI legend stays in sync with Python."""
        return {
            role.value: {"label": info.label, "meaning": info.meaning}
            for role, info in ROLE_INFO.items()
        }

    @application.get("/api/patterns", response_model=list[PatternSummary], tags=["patterns"])
    def list_patterns() -> list[PatternSummary]:
        return registry.list_summaries()

    @application.get("/api/patterns/{pattern_id}", response_model=Pattern, tags=["patterns"])
    def get_pattern(pattern_id: str) -> Pattern:
        pattern = registry.get(pattern_id)
        if pattern is None:
            known = ", ".join(summary.id for summary in registry.list_summaries())
            raise HTTPException(
                status_code=404,
                detail=f"No pattern with id {pattern_id!r}. Available: {known}.",
            )
        return pattern

    return application


app = create_app()
