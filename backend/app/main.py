
from datetime import datetime
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .db import init_db
from .routers.pulse import router as pulse_router
from .schemas import HealthOut

app = FastAPI(title=settings.app_name, version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/api/health", response_model=HealthOut)
def health():
    return HealthOut(status="ok", service=settings.app_name, time=datetime.utcnow())


app.include_router(pulse_router)
