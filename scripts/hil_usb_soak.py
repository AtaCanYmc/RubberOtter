"""Run a read-only USB CDC safety-status soak on one explicitly selected board."""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from statistics import median

import serial

REPO_PYTHON = Path(__file__).resolve().parent.parent / "python"
if str(REPO_PYTHON) not in sys.path:
    sys.path.insert(0, str(REPO_PYTHON))

from rubberotter.protocol import ETX, STX, VERSION, build_frame

SAFETY_STATUS = re.compile(
    rb"SAFETY:(PASSIVE|ARMED|ESTOPPED) POLICY:(SOFT_OR_PHYS|PHYS_ONLY)"
)


def matching_status(data: bytes, seq: int):
    header = bytes((STX, VERSION))
    text_start = 0
    for offset in range(len(data) - 5):
        frame = data[offset : offset + 6]
        if not frame.startswith(header) or frame[3] not in (0, 1) or frame[5] != ETX:
            continue
        if frame[2] != seq:
            text_start = offset + 6
            continue
        status = SAFETY_STATUS.search(data[text_start:offset])
        state, policy = (
            (value.decode("ascii") for value in status.groups())
            if status
            else (None, None)
        )
        return frame[3], frame[4], state, policy
    return None


def query_status(port, seq: int, timeout: float):
    started = time.monotonic()
    port.write(build_frame(seq, b"safety status"))
    data = bytearray()
    while time.monotonic() - started < timeout:
        data.extend(port.read(min(port.in_waiting or 1, 128)))
        result = matching_status(data, seq)
        if result is not None:
            success, code, state, policy = result
            return {
                "ack_code": code,
                "state": state,
                "policy": policy,
                "ack_ms": round(1000 * (time.monotonic() - started), 2),
                "passed": (success, code, state) == (1, 0, "PASSIVE"),
            }
        if len(data) > 512:
            return {"passed": False, "reason": "oversized response"}
    return {"passed": False, "reason": "timeout"}


def summarize(responses):
    times = sorted(response["ack_ms"] for response in responses if "ack_ms" in response)
    return {
        "checks": len(responses),
        "passed": sum(response["passed"] for response in responses),
        "ack_codes": dict(
            Counter(
                str(response["ack_code"])
                for response in responses
                if "ack_code" in response
            )
        ),
        "states": dict(
            Counter(
                response["state"] or "unknown"
                for response in responses
                if "state" in response
            )
        ),
        "policies": dict(
            Counter(
                response["policy"] or "unknown"
                for response in responses
                if "policy" in response
            )
        ),
        "transport_failures": dict(
            Counter(
                response["reason"] for response in responses if "reason" in response
            )
        ),
        "ack_ms": {
            "min": times[0] if times else None,
            "median": round(median(times), 2) if times else None,
            "p95": times[math.ceil(len(times) * 0.95) - 1] if times else None,
            "max": times[-1] if times else None,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", required=True)
    parser.add_argument("--baud", type=int, default=9600)
    parser.add_argument(
        "--sessions",
        type=int,
        default=3,
        help="Number of consecutive open/close cycles",
    )
    parser.add_argument("--samples", type=int, default=100, help="Queries per session")
    parser.add_argument(
        "--interval", type=float, default=1, help="Seconds between queries"
    )
    parser.add_argument(
        "--timeout", type=float, default=1, help="Seconds to wait for an ACK"
    )
    parser.add_argument("--json-report", type=Path)
    options = parser.parse_args()
    if options.sessions < 1 or options.samples < 1 or options.baud < 1:
        parser.error("baud, sessions, and samples must be positive")
    if not math.isfinite(options.interval) or options.interval <= 0:
        parser.error("interval must be positive and finite")
    if not math.isfinite(options.timeout) or options.timeout <= 0:
        parser.error("timeout must be positive and finite")

    results = []
    seq = 245
    opened = 0
    started = time.monotonic()
    observed_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for session in range(options.sessions):
        try:
            with serial.Serial(
                options.port,
                options.baud,
                timeout=min(0.025, options.timeout),
                write_timeout=options.timeout,
                exclusive=True,
            ) as port:
                opened += 1
                time.sleep(0.35)
                port.reset_input_buffer()
                for _ in range(options.samples):
                    response = query_status(port, seq, options.timeout)
                    results.append(response)
                    seq = (seq + 1) % 256
                    if response.get("state") == "ARMED":
                        break
                    time.sleep(options.interval)
        except serial.SerialException:
            results.append({"passed": False, "reason": "serial connection error"})
            break
        print(
            f"USB session {session + 1}/{options.sessions} complete",
            file=sys.stderr,
            flush=True,
        )
        if results and results[-1].get("state") == "ARMED":
            break

    summary = summarize(results)
    report = {
        "schema_version": 1,
        "observed_at_utc": observed_at,
        "mode": "physical-usb-cdc-read-only",
        "confirmed_passive": summary["passed"] == options.sessions * options.samples,
        "duration_seconds": round(time.monotonic() - started, 2),
        "baud": options.baud,
        "sessions_opened": opened,
        "planned_samples_per_session": options.samples,
        "interval_seconds": options.interval,
        **summary,
    }
    output = json.dumps(report, indent=2) + "\n"
    if options.json_report:
        options.json_report.write_text(output, encoding="utf-8")
    print(output, end="")
    return 0 if report["confirmed_passive"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
