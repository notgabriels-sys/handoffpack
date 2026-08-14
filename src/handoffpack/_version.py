"""Installed Handoffpack version identity."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("handoffpack")
except PackageNotFoundError:  # pragma: no cover - installed console use is the supported path
    __version__ = "0+unknown"
