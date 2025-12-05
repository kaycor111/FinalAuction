# app/main.py
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.models import Base
from app.services.auth_service import engine
from app.routes.auth import router as auth_router
from app.routes.items import router as items_router
from app.routes.auctions import router as auctions_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables on startup
    Base.metadata.create_all(bind=engine)
    yield
    # Shutdown hook if needed


app = FastAPI(
    title="Auction Backend (UC1–3)",
    lifespan=lifespan,
)

app.include_router(auth_router)
app.include_router(items_router)
app.include_router(auctions_router)
