"""
logging_config.py

Centralized logging configuration for the trading bot.

- Logs are written both to the console (INFO level and above) and to a
  rotating log file (DEBUG level and above), so all API requests,
  responses, and errors are captured for audit/debugging purposes.
"""

import logging
import os
from logging.handlers import RotatingFileHandler

_BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_DIR = os.path.join(_BASE_DIR, "logs")
LOG_FILE = os.path.join(LOG_DIR, "trading_bot.log")


def setup_logging(log_level: int = logging.DEBUG) -> logging.Logger:
    """
    Configure and return the root application logger.

    Parameters
    ----------
    log_level : int
        Minimum log level to capture in the log file (default: DEBUG).

    Returns
    -------
    logging.Logger
        Configured logger instance named "trading_bot".
    """
    os.makedirs(LOG_DIR, exist_ok=True)

    logger = logging.getLogger("trading_bot")
    logger.setLevel(log_level)

    # Avoid adding duplicate handlers if setup_logging() is called
    # more than once
    if logger.handlers:
        return logger

    LOG_FMT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
    formatter = logging.Formatter(fmt=LOG_FMT, datefmt="%Y-%m-%d %H:%M:%S")

    # Rotating file handler: keeps logs from growing unbounded
    file_handler = RotatingFileHandler(
        LOG_FILE,
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setLevel(log_level)
    file_handler.setFormatter(formatter)

    # Console handler: only show INFO and above to keep CLI output clean
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger
