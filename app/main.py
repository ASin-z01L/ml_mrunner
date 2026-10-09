from fastapi import FastAPI
import uvicorn
from contextlib import asynccontextmanager
from app.core.logger import init_logger
from app.config import settings


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_logger(settings.log_level)

    yield


app = FastAPI(lifespan=lifespan)

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
