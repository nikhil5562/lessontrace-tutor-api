import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from threading import Thread

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from tutor.answers import AnswerUnavailable
from tutor.budget import BudgetExceeded, RateLimited
from tutor.config import get_settings
from tutor.routers import answers, conversations, health, lessons, run, search, tutor
from tutor.sandbox import WasiSandbox, sandbox_ready
from tutor.tracing import shutdown_tracing

logger = logging.getLogger(__name__)


def _warm_sandbox(wasi_python_dir: Path) -> None:
    try:
        result = WasiSandbox(wasi_python_dir, timeout_s=60).run("print(1)")
        if result.exit_code != 0 or result.stdout.strip() != "1":
            logger.warning("Sandbox warm-up failed; continuing startup.")
    except Exception:
        logger.warning("Sandbox warm-up failed; continuing startup.")
    finally:
        sandbox_ready.set()


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    sandbox_ready.clear()
    if settings.sandbox_warmup:
        Thread(
            target=_warm_sandbox,
            args=(settings.wasi_python_dir,),
            daemon=True,
            name="sandbox-warmup",
        ).start()
    else:
        sandbox_ready.set()
    try:
        yield
    finally:
        shutdown_tracing()


app = FastAPI(
    title="LessonTrace Tutor API",
    version="0.1.0",
    description="Lessons, lesson search and learner conversations for Python Fundamentals.",
    lifespan=lifespan,
)
app.include_router(health.router)
app.include_router(lessons.router)
app.include_router(search.router)
app.include_router(conversations.router)
app.include_router(tutor.router)
app.include_router(answers.router)
app.include_router(run.router)


@app.exception_handler(AnswerUnavailable)
def missing_chat_key(request: Request, error: AnswerUnavailable) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": str(error)})


@app.exception_handler(RateLimited)
def rate_limited(request: Request, error: RateLimited) -> JSONResponse:
    return JSONResponse(
        status_code=429,
        content={"detail": "The request rate limit was exceeded."},
        headers={"Retry-After": str(error.retry_after_s)},
    )


@app.exception_handler(BudgetExceeded)
def budget_exceeded(request: Request, error: BudgetExceeded) -> JSONResponse:
    return JSONResponse(
        status_code=429,
        content={"detail": "The daily token budget was exceeded."},
        headers={"Retry-After": str(error.retry_after_s)},
    )
