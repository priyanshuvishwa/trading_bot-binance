"""
logging_config.py

Central logging configuration for the trading bot.

Design goals:
- Log every outgoing API request, every incoming response, and every error.
- Keep console output clean/human-readable, while the log file captures
  full structured detail (useful for debugging / audit trail).
- Avoid noisy duplicate handlers if setup_logging() is called more than once.
"""

import logging
import os
from logging.handlers import RotatingFileHandler

LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs")
LOG_FILE = os.path.join(LOG_DIR, "trading_bot.log")

_LOGGER_NAME = "trading_bot"
_configured = False


def setup_logging(level: int = logging.INFO) -> logging.Logger:
    """
    Configure and return the shared application logger.

    Safe to call multiple times - only attaches handlers once.
    """
    global _configured

    os.makedirs(LOG_DIR, exist_ok=True)

    logger = logging.getLogger(_LOGGER_NAME)
    logger.setLevel(level)

    if _configured:
        return logger

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Rotating file handler: keeps logs bounded in size, retains history.
    file_handler = RotatingFileHandler(
        LOG_FILE, maxBytes=2 * 1024 * 1024, backupCount=5, encoding="utf-8"
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(logging.DEBUG)

    # Console handler: concise, human friendly.
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.setLevel(logging.INFO)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    logger.propagate = False

    _configured = True
    return logger


def get_logger() -> logging.Logger:
    """Return the shared logger, configuring it if necessary."""
    return setup_logging()
