import sys
from pathlib import Path


def resource_path(relative: str | Path) -> Path:
    bundle_dir = getattr(sys, "_MEIPASS", None)
    if bundle_dir:
        return Path(bundle_dir) / relative
    return Path(__file__).resolve().parent.parent.parent / relative