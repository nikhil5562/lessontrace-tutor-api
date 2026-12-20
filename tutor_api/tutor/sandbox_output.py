"""Read bounded program output after the WASI worker exits or is stopped."""

from pathlib import Path

START_MARKER = "wasi-python-started"
MAX_OUTPUT_CHARS = 4000


def _read_text(path: Path, limit: int) -> str:
    try:
        with path.open("rb") as stream:
            data = stream.read(4 * (limit + 1))
    except FileNotFoundError:
        return ""
    return data.decode("utf-8", errors="replace")


def read_output(directory: Path) -> tuple[str, str, bool] | None:
    marker = START_MARKER + "\n"
    stderr = _read_text(directory / "stderr", MAX_OUTPUT_CHARS + len(marker))
    if not stderr.startswith(marker):
        return None
    stderr = stderr[len(marker) :]
    stdout = _read_text(directory / "stdout", MAX_OUTPUT_CHARS)
    truncated = max(len(stdout), len(stderr)) > MAX_OUTPUT_CHARS
    return stdout[:MAX_OUTPUT_CHARS], stderr[:MAX_OUTPUT_CHARS], truncated
