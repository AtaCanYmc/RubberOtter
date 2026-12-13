"""
Rubber Otter Python SDK Package
Comprehensive library for discovering, controlling, and managing Rubber Otter microcontrollers.
"""

from .accessibility import (
    BUILTIN_PROFILES,
    AccessibilityProfile,
    AssistiveWorkflowRunner,
    get_profile,
    list_profiles,
)
from .ai.tools import RubberOtterToolRegistry, ToolDefinition
from .client import AsyncRubberOtter, RubberOtter, RubberOtterConnectionError
from .diagnostics import DeviceHealthTracker, collect_health_report
from .mcp.server import RubberOtterMcpServer, run_stdio_server
from .protocol import PayloadTooLargeError, ProtocolError, build_frame, parse_ack
from .scanner import scan_all, scan_ble_devices, scan_serial_ports
from .simulator import VirtualRubberOtter

__version__ = "1.8.0"  # x-release-please-version
__author__ = "Rubber Otter Developer"

__all__ = [
    "BUILTIN_PROFILES",
    "AccessibilityProfile",
    "AssistiveWorkflowRunner",
    "AsyncRubberOtter",
    "DeviceHealthTracker",
    "PayloadTooLargeError",
    "ProtocolError",
    "RubberOtter",
    "RubberOtterConnectionError",
    "RubberOtterMcpServer",
    "RubberOtterToolRegistry",
    "ToolDefinition",
    "VirtualRubberOtter",
    "build_frame",
    "collect_health_report",
    "get_profile",
    "list_profiles",
    "parse_ack",
    "run_stdio_server",
    "scan_all",
    "scan_ble_devices",
    "scan_serial_ports",
]
