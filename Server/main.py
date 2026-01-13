from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
import uvicorn

import sentry_sdk

from config import settings

from Routes import music

sentry_sdk.init(
    dsn=settings.SENTRY_DSN or None,
    traces_sample_rate=settings.SENTRY_TRACES_SAMPLE_RATE,
    profiles_sample_rate=settings.SENTRY_PROFILES_SAMPLE_RATE,
    send_default_pii=True,
    environment=settings.Environment,
)

async def lifespan(app: FastAPI):
    # Startup actions can be added here
    yield
    # Shutdown actions can be added here

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_version,
    description="Production-grade music streaming backend",
    docs_url="/docs" if settings.debug else None,
    openapi_url="/openapi.json" if settings.debug else None,
    debug=settings.debug,
    lifespan=lifespan
)

# Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["*"] if settings.debug else ["sagifyapi.sagit.com.ge"]
)

# Routs
@app.get("/health", response_class=JSONResponse)
async def health_check():
    return {"status": "ok"}

#app.include_router(auth.router)
app.include_router(music.router)


if __name__ == "__main__":
    uvicorn.run("main:app", host=settings.SERVER_HOST, port=settings.SERVER_PORT, reload=settings.debug, log_level="info")
