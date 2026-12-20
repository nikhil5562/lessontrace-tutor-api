from fastapi import APIRouter, HTTPException

from tutor.auth import CurrentLearner
from tutor.budget import reserve
from tutor.db import get_engine
from tutor.sandbox import RunResult, SandboxDep, SandboxUnavailable
from tutor.schemas import RunRequest

router = APIRouter(tags=["sandbox"])


@router.post("/run")
def run_code(body: RunRequest, learner: CurrentLearner, sandbox: SandboxDep) -> RunResult:
    reserve(get_engine(), learner.id, "run", 0)
    try:
        return sandbox.run(body.code)
    except SandboxUnavailable as error:
        raise HTTPException(503, str(error)) from error
