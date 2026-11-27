"""Local files: atomic case creation, a lock file per journal and durable appends."""

from contextlib import contextmanager
import os
from pathlib import Path
import tempfile

from ..port.storage import CaseStore, TraceStore

SKILL_ROOT = Path(__file__).resolve().parents[3]
TEMPLATE = SKILL_ROOT / "assets" / "case.template.json"


def bundled_template():
    return TEMPLATE.read_text(encoding="utf-8")


def same_file(first: Path, second: Path):
    return first.resolve() == second.resolve() or (second.exists() and os.path.samefile(first, second))


class FileCaseStore(CaseStore):
    def __init__(self, path):
        self.path = Path(path)

    def read_text(self):
        return self.path.read_text(encoding="utf-8")

    def create(self, text):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, temporary = tempfile.mkstemp(prefix=".advisor-", dir=self.path.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                stream.write(text)
                stream.flush()
                os.fsync(stream.fileno())
            os.link(temporary, self.path)  # Atomic create; fails if the destination exists.
        except FileExistsError as exc:
            raise FileExistsError(f"Case already exists; left unchanged: {self.path}") from exc
        finally:
            os.unlink(temporary)


class FileTraceStore(TraceStore):
    def __init__(self, path):
        self.path = Path(path)

    def read(self):
        if self.path.is_symlink():
            raise ValueError("Trace must be a regular local file, not a symbolic link.")
        if not self.path.exists():
            return None
        return self.path.read_bytes()

    @contextmanager
    def lock(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        lock = self.path.with_name(self.path.name + ".lock")
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError as exc:
            raise ValueError("Trace is locked. Retry later; investigate a stale lock manually.") from exc
        try:
            os.close(fd)
            yield
        finally:
            lock.unlink()

    def append(self, data):
        flags = os.O_APPEND | os.O_CREAT | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0)
        fd = os.open(self.path, flags, 0o600)
        with os.fdopen(fd, "ab") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
