"""Shared utilities — configuration loading and logging setup."""

from __future__ import annotations

import logging
import os
import sys

from dotenv import load_dotenv


def load_config(dotenv_path: str | None = None) -> None:
    """Load environment variables from a .env file.

    Args:
        dotenv_path: Explicit path to a .env file.  When *None*, python-dotenv
                     searches up from the current working directory.
    """
    load_dotenv(dotenv_path=dotenv_path)


def get_logger(name: str, level: int = logging.INFO) -> logging.Logger:
    """Return a pre-configured logger.

    Args:
        name: Logger name (typically ``__name__``).
        level: Logging level (default INFO).

    Returns:
        A ``logging.Logger`` with a stream handler and standard format.
    """
    logger = logging.getLogger(name)

    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter(
            fmt="%(asctime)s | %(name)-25s | %(levelname)-8s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

    logger.setLevel(level)
    return logger


def get_env(key: str, default: str | None = None) -> str:
    """Retrieve an environment variable or raise if missing and no default.

    Args:
        key: Environment variable name.
        default: Fallback value.  If *None* and the variable is unset,
                 a ``RuntimeError`` is raised.

    Returns:
        The environment variable value.
    """
    value = os.getenv(key, default)
    if value is None:
        raise RuntimeError(
            f"Required environment variable '{key}' is not set. "
            "Check your .env file."
        )
    return value
