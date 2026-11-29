"""Skip the CLI test suite when the optional ``cli`` extra is not installed."""

import importlib.util

if (
    importlib.util.find_spec("click") is None
    or importlib.util.find_spec("rich") is None
):
    collect_ignore_glob = ["test_*.py"]
