from __future__ import annotations

import hashlib
from pathlib import Path


def sha256_bytes(data: bytes) -> str:
    """Return a lowercase SHA-256 hex digest for exact input bytes."""
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    """Hash a file without changing or normalizing its contents."""
    return sha256_bytes(path.read_bytes())
