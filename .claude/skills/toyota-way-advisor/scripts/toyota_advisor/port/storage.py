"""What the use cases need from storage; adapters implement these interfaces."""

from abc import ABC, abstractmethod
from contextlib import AbstractContextManager


class CaseStore(ABC):
    """One case record."""

    @abstractmethod
    def read_text(self) -> str:
        """Return the record's JSON text."""

    @abstractmethod
    def create(self, text: str) -> None:
        """Create the record atomically; raise instead of overwriting an existing one."""


class TraceStore(ABC):
    """One append-only journal of gate results."""

    @abstractmethod
    def read(self) -> bytes | None:
        """Return the journal's bytes, or None when it does not exist yet."""

    @abstractmethod
    def lock(self) -> AbstractContextManager:
        """Hold the single-writer lock; raise ValueError when another writer holds it."""

    @abstractmethod
    def append(self, data: bytes) -> None:
        """Append data durably; raise instead of reporting a partial write as success."""
