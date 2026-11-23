"""Structured application logging configuration."""

import logging
import sys


def configure_logging(debug: bool = False) -> None:
    """Configure root application logging once with a clean structured format."""
    level = logging.DEBUG if debug else logging.INFO
    root_logger = logging.getLogger()

    if not root_logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter(
            fmt="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
            datefmt="%Y-%m-%dT%H:%M:%S",
        )
        handler.setFormatter(formatter)
        root_logger.addHandler(handler)

    root_logger.setLevel(level)
