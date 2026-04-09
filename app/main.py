from pathlib import Path
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi import FastAPI
from pydantic import BaseModel

from app.clustering import predict_cluster
from app.db import init_db, save_clustered_request, get_recent_requests

app = FastAPI(
    title="SOC Log Clustering Service",
    description="Сервис для отнесения новых лог-событий к кластеру",
    version="1.0.0",
)
BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "templates"

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class LogEventRequest(BaseModel):
    raw_event: str


class LogEventResponse(BaseModel):
    cluster_id: int
    cluster_text: str
    norm_service: str
    norm_message: str
    examples: list[str]


class StoredRequestResponse(BaseModel):
    id: int
    raw_event: str
    cluster_id: int
    norm_service: str
    norm_message: str
    cluster_text: str
    created_at: str


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/cluster", response_model=LogEventResponse)
def cluster_event(request: LogEventRequest):
    result = predict_cluster(request.raw_event)

    save_clustered_request(
        raw_event=request.raw_event,
        cluster_id=result["cluster_id"],
        norm_service=result["norm_service"],
        norm_message=result["norm_message"],
        cluster_text=result["cluster_text"],
    )

    return result


@app.get("/requests", response_model=list[StoredRequestResponse])
def list_requests(limit: int = 20):
    return get_recent_requests(limit=limit)
@app.get("/")
def ui():
    return FileResponse(TEMPLATES_DIR / "index.html")