"""
Rubber Otter Web Application Subpackage (optional extra: rubberotter[web]).
"""

from __future__ import annotations

try:
    from .server import create_app, run_server
except ImportError as exc:
    if exc.name == "flask":
        def create_app(*args, **kwargs):  # type: ignore[misc]
            raise ImportError('Flask is required for the Web API. Install with: pip install "rubberotter[web]"')

        def run_server(*args, **kwargs):  # type: ignore[misc]
            raise ImportError('Flask is required for the Web API. Install with: pip install "rubberotter[web]"')
    else:
        raise

__all__ = ["create_app", "run_server"]
