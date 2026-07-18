"""
core/logging_config.py

Configures application-wide structured logging.

Logs go to both the console (for local development) and a rotating file
(for supervisor review / production debugging), using a consistent format
that includes timestamp, log level, logger name, and message.
"""

import logging
import logging.handlers
import sys
from pathlib import Path

_LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

_configured = False


def configure_logging(log_level: str = "INFO", log_dir: str = "logs") -> None:
    """Configure the root logger with console and rotating file handlers.

    Idempotent: calling this more than once (e.g. from tests and from the
    app entrypoint) will not duplicate handlers.

    Args:
        log_level: Minimum severity to log, e.g. "DEBUG", "INFO", "WARNING".
        log_dir: Directory (created if missing) where the rotating log
            file "translator.log" will be written.

    Raises:
        ValueError: If log_level is not a recognized logging level name.
    """
    global _configured
    if _configured:
        return

    numeric_level = getattr(logging, log_level.upper(), None)
    if not isinstance(numeric_level, int):
        raise ValueError(f"Invalid log level: {log_level!r}")

    root_logger = logging.getLogger()
    root_logger.setLevel(numeric_level)

    formatter = logging.Formatter(fmt=_LOG_FORMAT, datefmt=_DATE_FORMAT)

    console_handler = logging.StreamHandler(stream=sys.stdout)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    log_path = Path(log_dir)
    log_path.mkdir(parents=True, exist_ok=True)
    file_handler = logging.handlers.RotatingFileHandler(
        filename=log_path / "translator.log",
        maxBytes=2_000_000,
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)

    _configured = True


def get_logger(name: str) -> logging.Logger:
    """Return a named logger, ensuring logging has been configured.

    Args:
        name: Typically __name__ of the calling module.

    Returns:
        A configured Logger instance.
    """
    if not _configured:
        configure_logging()
    return logging.getLogger(name)
