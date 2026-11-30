"""SHA-256 fingerprint of the frozen dataset files (stdlib only; runtime-safe).

CRLF is normalized to LF before hashing, so the fingerprint is the same on
Windows and Unix even if a checkout converts line endings.
"""
import hashlib
from pathlib import Path

HASHED_FILES = ("prices.csv", "metadata.csv")


def file_sha256(path):
    data = Path(path).read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def dataset_fingerprint(paths):
    """paths: {published name: file path} for every name in HASHED_FILES.

    Returns {"sha256": {name: hex}, "dataset_id": "sha256:<first 12 hex>"}.
    The dataset_id combines both files and is short enough to display.
    """
    per_file = {name: file_sha256(paths[name]) for name in HASHED_FILES}
    combined = hashlib.sha256("\n".join(
        f"{name} {per_file[name]}" for name in HASHED_FILES).encode()).hexdigest()
    return {"sha256": per_file, "dataset_id": f"sha256:{combined[:12]}"}
