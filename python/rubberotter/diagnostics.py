"""Device Health Dashboard and telemetry diagnostics for RubberOtter."""

from __future__ import annotations

import threading
import time
from collections import deque
from typing import Any


class DeviceHealthTracker:
    """Thread-safe telemetry tracker for command counters and ACK latencies."""

    def __init__(self, max_samples: int = 100) -> None:
        self._lock = threading.Lock()
        self._started_at = time.monotonic()
        self._commands_sent = 0
        self._commands_succeeded = 0
        self._commands_failed = 0
        self._safety_blocks = 0
        self._last_error_code: int | None = None
        self._latencies_ms: deque[float] = deque(maxlen=max_samples)

    def record(self, result: dict[str, Any] | None, latency_ms: float) -> None:
        with self._lock:
            self._commands_sent += 1
            self._latencies_ms.append(max(0.0, float(latency_ms)))
            if isinstance(result, dict) and result.get("success"):
                self._commands_succeeded += 1
            else:
                self._commands_failed += 1
                code = result.get("code") if isinstance(result, dict) else None
                if isinstance(code, int):
                    self._last_error_code = code
                    if code == 4:
                        self._safety_blocks += 1

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            samples = sorted(self._latencies_ms)
            count = len(samples)
            if count:
                avg_ms = round(sum(samples) / count, 2)
                p95_idx = min(count - 1, int(0.95 * count))
                p95_ms = round(samples[p95_idx], 2)
                max_ms = round(samples[-1], 2)
            else:
                avg_ms = p95_ms = max_ms = 0.0

            return {
                "uptime_s": round(time.monotonic() - self._started_at, 2),
                "commands_sent": self._commands_sent,
                "commands_succeeded": self._commands_succeeded,
                "commands_failed": self._commands_failed,
                "safety_blocks": self._safety_blocks,
                "last_error_code": self._last_error_code,
                "ack_latency_ms": {
                    "count": count,
                    "avg": avg_ms,
                    "p95": p95_ms,
                    "max": max_ms,
                },
            }


def collect_health_report(
    client: Any | None,
    *,
    tracker: DeviceHealthTracker | None = None,
    firmware_version: str | None = None,
) -> dict[str, Any]:
    """Collect a structured device health snapshot from a connected client."""
    from . import __version__

    probe_ok = False
    probe_latency_ms = 0.0
    safety_state = getattr(client, "safety_state", None) if client is not None else None

    if client is not None:
        t0 = time.perf_counter()
        try:
            res = client.send("safety status")
            probe_latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            probe_ok = bool(isinstance(res, dict) and res.get("success"))
            if hasattr(client, "safety_state"):
                safety_state = client.safety_state
        except Exception:
            probe_latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            probe_ok = False

    return {
        "sdk_version": __version__,
        "firmware_version": firmware_version or "unknown",
        "connected": client is not None,
        "connection_type": getattr(client, "connection_type", None) if client is not None else None,
        "connection_target": getattr(client, "connection_target", None) if client is not None else None,
        "safety_state": safety_state,
        "probe_ok": probe_ok,
        "probe_latency_ms": probe_latency_ms,
        "telemetry": tracker.snapshot() if tracker is not None else None,
    }
