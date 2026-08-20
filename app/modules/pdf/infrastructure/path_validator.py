import os
from pathlib import Path

from app.core.errors import InvalidPathError, WritePermissionError


def validate_source_file(path: Path) -> None:
    if not path.exists() or not path.is_file():
        raise InvalidPathError(path, "el archivo no existe")
    if path.suffix.lower() != ".pdf":
        raise InvalidPathError(path, "el archivo no tiene extensión .pdf")


def validate_dest_dir(path: Path) -> None:
    if not path.exists() or not path.is_dir():
        raise InvalidPathError(path, "la carpeta no existe")
    if not os.access(path, os.W_OK):
        raise WritePermissionError(path)