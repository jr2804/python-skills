"""Version information for Python Skills."""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version

__title__ = "python_skills"
__description__ = "A curated collection of agent skills for modern Python development with uv."
__author__ = "Jan Reimes"
__email__ = "github@jan-reimes.de"
__license__ = "MIT"
__copyright__ = "Copyright 2026, Jan Reimes"

try:
    __version__ = version("python-skills")
except PackageNotFoundError:  # pragma: no cover - installed packages always have metadata
    __version__ = "0.0.0"  # Fallback for development mode
