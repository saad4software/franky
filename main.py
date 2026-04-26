from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlmodel import SQLModel

from src.core.logging import setup_logging
from src.core.config import config
from src.core.dependencies import engine
from src.core.exceptions import setup_exception_handlers
from src.core.middlewares import UnifiedResponseMiddleware
from src.appointments.router import router as appointments_router

# Import models so SQLModel picks them up for table creation
# import src.appointments.models  # noqa: F401

setup_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    yield


app = FastAPI(title=config.app_name, lifespan=lifespan)

setup_exception_handlers(app)
app.add_middleware(UnifiedResponseMiddleware)

app.include_router(appointments_router)


@app.get("/")
async def root():
    return {"message": "Hello World"}


@app.get("/error")
async def error():
    raise Exception("serious error occurred")

