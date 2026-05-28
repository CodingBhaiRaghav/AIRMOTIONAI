"""
AirMotion AI — Logger.

Provides ``setup_logger`` (called once at startup) and ``get_logger``
(convenience wrapper so callers don't need to remember the root name).
"""

import logging
import os
import sys
from logging.handlers import RotatingFileHandler

from airmotion.constants import APP_DATA_DIR, LOG_FILE


def setup_logger(name="airmotion", level="INFO"):
    """Create / configure the application root logger.

    Writes to **stdout** *and* a rotating file under ``%APPDATA%\\AirMotion``.
    """
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, level.upper()))

    if not logger.handlers:
        # Console handler
        console = logging.StreamHandler(sys.stdout)
        console.setFormatter(logging.Formatter(
            '[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s'
        ))
        logger.addHandler(console)

        # File handler (rotating, 2 MB × 3 backups)
        try:
            os.makedirs(APP_DATA_DIR, exist_ok=True)
            file_handler = RotatingFileHandler(
                LOG_FILE, maxBytes=2 * 1024 * 1024, backupCount=3, encoding="utf-8",
            )
            file_handler.setFormatter(logging.Formatter(
                '[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s'
            ))
            logger.addHandler(file_handler)
        except OSError:
            pass  # Non-fatal — console logging still works

    return logger


def get_logger(name: str) -> logging.Logger:
    """Return a child logger under the ``airmotion`` namespace.

    Callers can simply do::

        from airmotion.utils.logger import get_logger
        logger = get_logger(__name__)
    """
    return logging.getLogger(name)
