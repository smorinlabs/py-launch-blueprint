"""Skip the structlog pipeline tests when the optional ``logging`` extra is absent."""

import importlib.util

if importlib.util.find_spec("structlog") is None:
    collect_ignore_glob = ["test_*.py"]
