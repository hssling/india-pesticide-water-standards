"""Hashes of source files."""
import hashlib
from pathlib import Path


def sha256_file(path):
    """SHA-256 of the file as it is, except that CSV files (committed to git) read CRLF as LF."""
    data = Path(path).read_bytes()
    if Path(path).suffix.lower() == ".csv":
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()
