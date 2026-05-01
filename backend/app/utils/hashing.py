"""
Evidence Integrity Hashing Utility
Generates both SHA-256 and MD5 hashes for forensic chain of custody.

Why both?
- SHA-256: Current industry standard, cryptographically strong, primary forensic hash
- MD5: Legacy standard, still used in tools like Autopsy and FTK for quick verification
"""

import hashlib
import json


def hash_content_sha256(content) -> str:
    """SHA-256 hash of any string, dict, or bytes."""
    if isinstance(content, dict):
        content = json.dumps(content, sort_keys=True)
    if isinstance(content, str):
        content = content.encode("utf-8")
    return hashlib.sha256(content).hexdigest()


def hash_content_md5(content) -> str:
    """MD5 hash of any string, dict, or bytes."""
    if isinstance(content, dict):
        content = json.dumps(content, sort_keys=True)
    if isinstance(content, str):
        content = content.encode("utf-8")
    return hashlib.md5(content).hexdigest()


def hash_file_sha256(file_path: str) -> str:
    """SHA-256 hash of a file — streams in chunks for large files."""
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


def hash_file_md5(file_path: str) -> str:
    """MD5 hash of a file — streams in chunks for large files."""
    md5 = hashlib.md5()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            md5.update(chunk)
    return md5.hexdigest()


def hash_both(content) -> dict:
    """
    Returns both SHA-256 and MD5 hashes in one call.
    Use this for every piece of collected evidence.

    Returns:
        {
            "sha256": "abc123...",
            "md5": "def456..."
        }
    """
    if isinstance(content, dict):
        content = json.dumps(content, sort_keys=True)
    if isinstance(content, str):
        content = content.encode("utf-8")

    return {
        "sha256": hashlib.sha256(content).hexdigest(),
        "md5":    hashlib.md5(content).hexdigest(),
    }


def hash_file_both(file_path: str) -> dict:
    """
    Returns both SHA-256 and MD5 hashes of a file.
    Streams in 64KB chunks — safe for large media files.
    """
    sha256 = hashlib.sha256()
    md5    = hashlib.md5()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            sha256.update(chunk)
            md5.update(chunk)
    return {
        "sha256": sha256.hexdigest(),
        "md5":    md5.hexdigest(),
    }
