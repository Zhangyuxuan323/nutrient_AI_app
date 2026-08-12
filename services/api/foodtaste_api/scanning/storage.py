from pathlib import Path
from typing import Protocol


class ObjectStorage(Protocol):
    def put(self, key: str, content: bytes) -> None: ...

    def delete(self, key: str) -> None: ...


class LocalObjectStorage:
    def __init__(self, root: Path = Path(".foodtaste-storage")) -> None:
        self.root = root

    def put(self, key: str, content: bytes) -> None:
        destination = self.root / key
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(content)

    def delete(self, key: str) -> None:
        destination = self.root / key
        if destination.exists():
            destination.unlink()
