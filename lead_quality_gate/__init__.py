"""Deterministic lead-quality checks for CSV outreach lists."""

__version__ = "0.1.0"

from .core import check_rows, parse_date

__all__ = ["check_rows", "parse_date"]
