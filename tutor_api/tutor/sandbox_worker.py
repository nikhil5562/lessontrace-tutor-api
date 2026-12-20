"""Execute one Python program in a WASI instance; communicate only via JSON."""

import errno
import json
import resource
import signal
import sys
from pathlib import Path
from typing import Any

from wasmtime import (
    Config,
    Engine,
    ExitTrap,
    Func,
    Linker,
    Module,
    Store,
    Trap,
    TrapCode,
    WasiConfig,
    WasmtimeError,
)

from tutor.sandbox_output import START_MARKER, read_output

OUTPUT_FILE_LIMIT = 64 * 1024
FUEL_LIMIT = 30_000_000_000
MEMORY_LIMIT = 256 << 20


def _run(code: str, wasi_dir: Path) -> dict[str, Any]:
    config = Config()
    config.consume_fuel = True
    try:  # noqa: SIM105
        config.cache = True
    except WasmtimeError:
        # It compiles uncached when no cache directory is writable.
        pass
    engine = Engine(config)
    module = Module.from_file(engine, str(wasi_dir / "python.wasm"))
    linker = Linker(engine)
    linker.define_wasi()

    stdout_path = Path.cwd() / "stdout"
    stderr_path = Path.cwd() / "stderr"
    # The program runs from a guest file, so tracebacks show its own source
    # lines instead of one giant quoted string, and nothing leaks into its
    # globals. The fixed-size bootstrap writes a marker first: when the runtime
    # itself is broken (empty or corrupt /lib), CPython exits before any user
    # code and the marker never appears, which is an infrastructure failure,
    # not a program result.
    program_path = Path.cwd() / "program.py"
    program_path.write_text(code, encoding="utf-8")
    startup = (
        f'__import__("sys").stderr.write("{START_MARKER}\\n")\n'
        '__file__ = __import__("sys").argv[0] = "/work/program.py"\n'
        'exec(compile(open(__file__, encoding="utf-8").read(), __file__, "exec"))'
    )
    wasi = WasiConfig()
    wasi.argv = ["python", "-I", "-S", "-c", startup]
    wasi.preopen_dir(
        str(wasi_dir / "lib"),
        "/lib",
        fs_mutable=False,
    )
    wasi.preopen_dir(
        str(Path.cwd()),
        "/work",
        fs_mutable=False,
    )
    wasi.env = [("PYTHONHOME", "/"), ("PYTHONDONTWRITEBYTECODE", "1")]
    wasi.stdout_file = str(stdout_path)
    wasi.stderr_file = str(stderr_path)
    store = Store(engine)
    store.set_wasi(wasi)
    store.set_fuel(FUEL_LIMIT)
    store.set_limits(memory_size=MEMORY_LIMIT)

    exit_code: int | None = 0
    stopped: str | None = None
    output_limit_hit = False
    try:
        instance = linker.instantiate(store, module)
        signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
        resource.setrlimit(
            resource.RLIMIT_FSIZE,
            (OUTPUT_FILE_LIMIT, OUTPUT_FILE_LIMIT),
        )
        start = instance.exports(store)["_start"]
        if not isinstance(start, Func):
            raise RuntimeError("WASI module is missing its start function.")
        start(store)
    except ExitTrap as error:
        exit_code = error.code
    except Trap as error:
        if error.trap_code == TrapCode.OUT_OF_FUEL:
            exit_code = None
            stopped = "cpu_limit"
        else:
            exit_code = 1
    except WasmtimeError as error:
        if f"os error {errno.EFBIG}" not in str(error):
            raise
        exit_code = 1
        output_limit_hit = True

    output = read_output(Path.cwd())
    if output is None:
        raise RuntimeError("The WASI runtime exited before the program started.")
    stdout, stderr, truncated = output
    return {
        "exit_code": exit_code,
        "stdout": stdout,
        "stderr": stderr,
        "stopped": stopped,
        "truncated": output_limit_hit or truncated,
    }


def main() -> None:
    code = sys.stdin.read()
    try:
        result = _run(code, Path(sys.argv[1]))
    except Exception:
        # Anything escaping _run is infrastructure failure (corrupt runtime, unreadable
        # library), not a learner-program error: user code can only exit, trap or hit EFBIG.
        result = {
            "exit_code": 1,
            "stdout": "",
            "stderr": "The program could not be started in the WASI runtime.",
            "stopped": None,
            "truncated": False,
            "infrastructure_error": True,
        }
    print(json.dumps(result))


if __name__ == "__main__":
    main()
