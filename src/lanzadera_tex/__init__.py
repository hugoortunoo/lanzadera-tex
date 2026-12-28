"""lanzadera-tex: Deterministic LaTeX/PDF publishing engine for STEM & engineering."""

from pathlib import Path

__version__ = "1.1.0"


def get_style_path() -> Path:
    """Return the filesystem path to the bundled ``lanzadera_style.sty`` file."""
    return Path(__file__).resolve().parent / "styles" / "lanzadera_style.sty"


__all__ = ["__version__", "get_style_path"]
