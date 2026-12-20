import json
import tempfile
import time
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from tests.conftest import FakeSandbox
from tutor.config import get_settings
from tutor.sandbox import SandboxUnavailable, WasiSandbox
from tutor.sandbox_output import read_output


def test_run_endpoint_returns_sandbox_result(client: TestClient, sandbox: FakeSandbox) -> None:
    response = client.post("/run", json={"code": "print(sum(range(10)))"})

    assert response.status_code == 200
    assert response.json() == {
        "exit_code": 0,
        "stdout": "45\n",
        "stderr": "",
        "stopped": None,
        "truncated": False,
    }
    assert sandbox.calls == ["print(sum(range(10)))"]


def test_run_endpoint_maps_unavailable_sandbox_to_503(
    client: TestClient, sandbox: FakeSandbox
) -> None:
    sandbox.error = SandboxUnavailable("Run scripts/fetch_python_wasm.py first.")

    response = client.post("/run", json={"code": "print(1)"})

    assert response.status_code == 503


@pytest.mark.parametrize("code", ["", "x" * 4001])
def test_run_endpoint_rejects_invalid_code(client: TestClient, code: str) -> None:
    assert client.post("/run", json={"code": code}).status_code == 422


@pytest.fixture
def real_sandbox() -> Iterator[WasiSandbox]:
    settings = get_settings()
    if not (settings.wasi_python_dir / "python.wasm").is_file():
        pytest.skip("Run scripts/fetch_python_wasm.py to install the WASI runtime.")
    yield WasiSandbox(settings.wasi_python_dir, settings.sandbox_timeout_s)


pytestmark = pytest.mark.sandbox


def test_wasi_corrupt_runtime_is_unavailable_not_a_program_error(tmp_path: Path) -> None:
    (tmp_path / "python.wasm").write_bytes(b"not a wasm module")
    (tmp_path / "lib").mkdir()
    sandbox = WasiSandbox(tmp_path, 5.0)

    with pytest.raises(SandboxUnavailable):
        sandbox.run("print(1)")


def test_wasi_traceback_shows_program_source_and_line(real_sandbox: WasiSandbox) -> None:
    result = real_sandbox.run("x = 1\ny = x / 0\n")
    assert result.exit_code == 1
    assert 'File "/work/program.py", line 2' in result.stderr
    assert "y = x / 0" in result.stderr


def test_wasi_exposes_the_guest_script_path(real_sandbox: WasiSandbox) -> None:
    result = real_sandbox.run("print('sys' in globals())\nimport sys\nprint(__file__, sys.argv)")
    assert result.exit_code == 0
    assert result.stdout == "False\n/work/program.py ['/work/program.py']\n"


def test_wasi_pickle_of_program_defined_class(real_sandbox: WasiSandbox) -> None:
    code = (
        "import pickle\n"
        "class Point:\n"
        "    def __init__(self, x):\n"
        "        self.x = x\n"
        "print(len(pickle.dumps(Point(3))))\n"
    )
    result = real_sandbox.run(code)
    assert result.exit_code == 0, result.stderr
    assert int(result.stdout.strip()) > 0


def test_wasi_empty_lib_is_unavailable_not_a_program_error(tmp_path: Path) -> None:
    real = get_settings().wasi_python_dir
    if not (real / "python.wasm").is_file():
        pytest.skip("Run scripts/fetch_python_wasm.py to install the WASI runtime.")
    (tmp_path / "python.wasm").write_bytes((real / "python.wasm").read_bytes())
    (tmp_path / "lib").mkdir()
    sandbox = WasiSandbox(tmp_path, 30.0)

    with pytest.raises(SandboxUnavailable):
        sandbox.run("print(1)")


def test_wasi_python_hello(real_sandbox: WasiSandbox) -> None:
    result = real_sandbox.run("print(sum(range(10)))")

    assert result.exit_code == 0
    assert result.stdout == "45\n"
    assert result.stopped is None


def test_wasi_resolves_relative_runtime_path(monkeypatch: pytest.MonkeyPatch) -> None:
    tutor_api_dir = Path(__file__).resolve().parents[1]
    if not (tutor_api_dir / ".wasi" / "python-3.15.2" / "python.wasm").is_file():
        pytest.skip("Run scripts/fetch_python_wasm.py to install the WASI runtime.")
    monkeypatch.chdir(tutor_api_dir)
    sandbox = WasiSandbox(Path(".wasi/python-3.15.2"), get_settings().sandbox_timeout_s)

    result = sandbox.run("print(1)")

    assert result.exit_code == 0
    assert result.stdout == "1\n"


def test_wasi_cannot_read_host_files(real_sandbox: WasiSandbox) -> None:
    result = real_sandbox.run("open('/etc/passwd').read()")

    assert result.exit_code != 0
    assert "FileNotFoundError" in result.stderr


def test_wasi_cannot_write_to_read_only_lib(real_sandbox: WasiSandbox) -> None:
    result = real_sandbox.run("open('/lib/blocked', 'w').write('no')")

    assert result.exit_code != 0
    assert "PermissionError" in result.stderr


def test_wasi_does_not_support_sockets(real_sandbox: WasiSandbox) -> None:
    result = real_sandbox.run("import socket; socket.socket()")

    assert result.exit_code != 0
    assert "OSError" in result.stderr


def test_wasi_receives_no_host_environment(real_sandbox: WasiSandbox) -> None:
    result = real_sandbox.run("import json, os; print(json.dumps(sorted(os.environ)))")
    environment = json.loads(result.stdout)

    assert result.exit_code == 0
    assert environment == ["PYTHONDONTWRITEBYTECODE", "PYTHONHOME"]
    assert "META_API_KEY" not in environment


def test_wasi_memory_limit_raises_memory_error(real_sandbox: WasiSandbox) -> None:
    result = real_sandbox.run("bytearray(600 * 1024 * 1024)")

    assert result.exit_code != 0
    assert "MemoryError" in result.stderr


def test_wasi_fuel_limit_stops_cpu_loop(real_sandbox: WasiSandbox) -> None:
    # On a busy runner the separate 5 s wall timer can fire before the fuel trap.
    fuel_test_sandbox = WasiSandbox(real_sandbox.wasi_dir, timeout_s=30.0)
    result = fuel_test_sandbox.run("while True: pass")

    assert result.exit_code is None
    assert result.stopped == "cpu_limit"


def test_wasi_wall_clock_timeout_stops_sleep(real_sandbox: WasiSandbox) -> None:
    started = time.monotonic()
    result = real_sandbox.run(
        "import sys, time\n"
        "print('working', flush=True)\n"
        "print('x' * 4001, file=sys.stderr, flush=True)\n"
        "time.sleep(30)"
    )

    assert time.monotonic() - started < 6
    assert result.exit_code is None
    assert result.stopped == "time_limit"
    assert result.stdout == "working\n"
    assert result.stderr == "x" * 4000
    assert result.truncated


def test_no_worker_diagnostics_returned_before_program_start(tmp_path: Path) -> None:
    assert read_output(tmp_path) is None
    (tmp_path / "stderr").write_text("runtime startup error", encoding="utf-8")
    assert read_output(tmp_path) is None


def test_wasi_timeout_cleans_parent_temporary_directory(
    real_sandbox: WasiSandbox, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    temp_root = tmp_path / "wasi-temp"
    temp_root.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(temp_root))
    sandbox = WasiSandbox(real_sandbox.wasi_dir, timeout_s=1.0)

    result = sandbox.run("import time; time.sleep(30)")

    assert result.stopped == "time_limit"
    assert list(temp_root.iterdir()) == []


def test_wasi_truncates_output(real_sandbox: WasiSandbox) -> None:
    result = real_sandbox.run("print('x' * 100_000)")

    assert result.stopped == "cpu_limit" or result.exit_code is not None
    assert len(result.stdout) == 4000
    assert result.truncated is True


def test_wasi_bounds_a_large_single_output_write(real_sandbox: WasiSandbox) -> None:
    result = real_sandbox.run("print('x' * 10_000_000)")

    assert len(result.stdout) <= 4000
    assert result.truncated is True
    assert result.stopped == "cpu_limit" or result.exit_code is not None


def test_wasi_bounds_repeated_output_writes(real_sandbox: WasiSandbox) -> None:
    result = real_sandbox.run("while True: print('x' * 1000)")

    assert len(result.stdout) <= 4000
    assert result.truncated is True
    assert result.stopped == "cpu_limit" or result.exit_code is not None


def test_wasi_rejects_code_over_character_limit(real_sandbox: WasiSandbox) -> None:
    with pytest.raises(ValueError, match="4000"):
        real_sandbox.run("x" * 4001)
