from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import Base, engine, SessionLocal, get_db_backend_label
from app.models import (  # noqa: F401
    user_models,
    project_models,
    land_models,
    document_models,
    gis_route_models,
    assessment_models,
    review_report_models,
)
from app.api import (
    auth_router,
    projects_router,
    dashboard_router,
    documents_router,
    parcels_router,
    gis_router,
    routes_router,
    simulation_router,
    risk_impact_router,
    departments_router,
    recommendations_router,
    reports_router,
)
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
from database.seeds.seed_demo_data import seed_all


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_all(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.CORS_ORIGINS.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "database_backend": get_db_backend_label(),
        "disclaimer": "Pre-acquisition decision-support platform only. Does not grant legal ownership or statutory clearance.",
    }


app.include_router(auth_router.router, prefix="/api")
app.include_router(projects_router.router, prefix="/api")
app.include_router(dashboard_router.router, prefix="/api")
app.include_router(documents_router.router, prefix="/api")
app.include_router(parcels_router.router, prefix="/api")
app.include_router(gis_router.router, prefix="/api")
app.include_router(routes_router.router, prefix="/api")
app.include_router(simulation_router.router, prefix="/api")
app.include_router(risk_impact_router.router, prefix="/api")
app.include_router(departments_router.router, prefix="/api")
app.include_router(recommendations_router.router, prefix="/api")
app.include_router(reports_router.router, prefix="/api")