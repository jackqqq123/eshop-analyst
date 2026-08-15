"""统一日志（Windows 控制台 UTF-8 安全）"""

import logging
import sys

_configured = False


def _utf8_stream():
    """Windows 控制台默认 GBK，重配 stdout 为 UTF-8，避免中文日志报 UnicodeEncodeError"""
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    if hasattr(sys.stderr, "reconfigure"):
        try:
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    return sys.stdout


def get_logger(name: str = "eshop") -> logging.Logger:
    global _configured
    logger = logging.getLogger(name)
    if not _configured:
        handler = logging.StreamHandler(_utf8_stream())
        handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
        )
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        _configured = True
    return logger
