import hashlib
import json
from datetime import datetime


def hash_content(content) -> str:
    """
    SHA-256 hash any content (string, dict, or bytes).
    Used for evidence integrity on every collected item.
    """
    if isinstance(content, dict):
        content = json.dumps(content, sort_keys=True)
    if isinstance(content, str):
        content = content.encode("utf-8")
    return hashlib.sha256(content).hexdigest()


def hash_file(file_path: str) -> str:
    """SHA-256 hash of a file on disk."""
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


def utc_now() -> datetime:
    return datetime.utcnow()


def safe_get(d: dict, *keys, default=None):
    """Safely get nested dict value."""
    for key in keys:
        if not isinstance(d, dict):
            return default
        d = d.get(key, default)
    return d
