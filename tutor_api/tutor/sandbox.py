"""Run untrusted Python in a resource-limited WebAssembly WASI process."""

import json
import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from threading import Event
from typing import Annotated, Literal, Protocol

from fastapi import Depends

from tutor.config import get_settings
from tutor.sandbox_output import read_output

MAX_CODE_CHARS = 4000

sandbox_ready = Event()


@dataclass(frozen=True)
class RunResult:
    exit_code: int | None
    stdout: str
    stderr: str
    stopped: Literal["cpu_limit", "time_limit"] | None
    truncated: bool


class Sandbox(Protocol):
    def run(self, code: str) -> RunResult: ...


class SandboxUnavailable(Exception):
    pass


class WasiSandbox:
    def __init__(self, wasi_dir: Path, timeout_s: float) -> None:
        self.wasi_dir = wasi_dir.resolve()
        self.timeout_s = timeout_s

    def run(self, code: str) -> RunResult:
        if len(code) > MAX_CODE_CHARS:
            raise ValueError("Code must be at most 4000 characters.")
        if not (self.wasi_dir / "python.wasm").is_file():
            raise SandboxUnavailable("Run scripts/fetch_python_wasm.py first.")

        with tempfile.TemporaryDirectory(prefix="lessontrace-wasi-") as working_dir:
            try:
                result = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "tutor.sandbox_worker",
                        str(self.wasi_dir),
                    ],
                    input=code,
                    capture_output=True,
                    text=True,
                    timeout=self.timeout_s,
                    env={
                        "PATH": os.environ.get("PATH", ""),
                        "PYTHONPATH": str(Path(__file__).resolve().parents[1]),
                    },
                    cwd=working_dir,
                    check=False,
                )
            except subprocess.TimeoutExpired:
                stdout, stderr, truncated = read_output(Path(working_dir)) or ("", "", False)
                return RunResult(None, stdout, stderr, "time_limit", truncated)

        if result.returncode != 0:
            raise SandboxUnavailable("The WASI worker failed.")
        try:
            payload = json.loads(result.stdout)
        except json.JSONDecodeError as error:
            raise SandboxUnavailable("The WASI worker returned an invalid result.") from error
        if not isinstance(payload, dict):
            raise SandboxUnavailable("The WASI worker returned an invalid result.")
        if payload.pop("infrastructure_error", False):
            raise SandboxUnavailable("The WASI runtime could not start the program.")
        try:
            return RunResult(**payload)
        except (TypeError, ValueError) as error:
            raise SandboxUnavailable("The WASI worker returned an invalid result.") from error


@lru_cache
def get_sandbox() -> Sandbox:
    settings = get_settings()
    return WasiSandbox(settings.wasi_python_dir, settings.sandbox_timeout_s)


SandboxDep = Annotated[Sandbox, Depends(get_sandbox)]
