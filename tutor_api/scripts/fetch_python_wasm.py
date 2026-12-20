"""Download the pinned CPython WASI build into .wasi."""

import hashlib
import shutil
import tempfile
from pathlib import Path, PurePosixPath
from urllib.request import urlopen
from zipfile import ZipFile

URL = (
    "https://github.com/brettcannon/cpython-wasi-build/releases/download/v3.15.2/"
    "python-3.15.2-wasi_sdk-33.zip"
)
SHA256 = "b8a63559c56760bbdc310dedb74fd69d10bcbafae26b705bea0ad353ad256888"
TARGET = Path(__file__).resolve().parents[1] / ".wasi" / "python-3.15.2"


def main() -> None:
    wasm = TARGET / "python.wasm"
    if wasm.is_file():
        print(f"CPython WASI already present: {wasm}")
        return

    TARGET.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="lessontrace-cpython-wasi-") as temporary_dir:
        archive = Path(temporary_dir) / "python-wasi.zip"
        with urlopen(URL, timeout=120) as response, archive.open("wb") as destination:
            shutil.copyfileobj(response, destination)

        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        if digest != SHA256:
            archive.unlink(missing_ok=True)
            raise SystemExit(f"CPython WASI archive checksum mismatch: {digest}")

        with ZipFile(archive) as package:
            for member in package.namelist():
                path = PurePosixPath(member)
                if path.is_absolute() or ".." in path.parts:
                    raise SystemExit(f"Unsafe path in CPython WASI archive: {member}")
            package.extractall(TARGET)

    if not wasm.is_file() or not (TARGET / "lib").is_dir():
        raise SystemExit("CPython WASI archive did not contain python.wasm and lib/.")
    print(f"Installed CPython WASI to {TARGET}")


if __name__ == "__main__":
    main()
