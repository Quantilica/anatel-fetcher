"""Coletor e conversor Lake Hive dos dados abertos da Anatel (acessos de
telecomunicações por município)."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("anatel-fetcher")
except PackageNotFoundError:
    __version__ = "0.0.0"

__all__ = ["__version__"]
