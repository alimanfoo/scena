"""Display paths in Scena diagnostics."""

import os
from pathlib import Path


def format_display_path(*, path: str | Path) -> str:
    """Show a normalised path relative to the working directory when possible."""
    try:
        return os.path.relpath(path)
    except ValueError:
        # On Windows a path on another drive cannot be made relative.
        return os.path.normpath(path)
