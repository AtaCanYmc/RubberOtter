#!/usr/bin/env python3
"""Hardware-in-the-Loop (HIL) smoke test harness for RubberOtter.

Supports both physical ATmega32U4 hardware (--port / --ble-address) and
isolated VirtualRubberOtter dry-run mode (--simulate) for CI validation.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

# Allow running directly from repo root without pre-installing
REPO_PYTHON = Path(__file__).resolve().parent.parent / "python"
if str(REPO_PYTHON) not in sys.path:
    sys.path.insert(0, str(REPO_PYTHON))

from rubberotter import RubberOtter, VirtualRubberOtter


def _run_check(name: str, fn) -> dict[str, Any]:
    t0 = time.perf_counter()
    try:
        detail = fn()
        return {
            "name": name,
            "passed": True,
            "duration_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "detail": detail,
        }
    except Exception as exc:
        return {
            "name": name,
            "passed": False,
            "duration_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "error": str(exc),
        }


def run_hil_suite(
    client: Any, *, require_physical_confirm: bool = False, status_only: bool = False
) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []

    def check_connect():
        client.connect()
        return {"target": getattr(client, "connection_target", "unknown")}

    def check_safety_status():
        res = client.send("safety status")
        if not res.get("success"):
            raise AssertionError(f"safety status failed: {res}")
        return res

    def check_passive_blocks_hid():
        disarm = client.send("safety disarm")
        if not disarm.get("success"):
            raise AssertionError(
                f"safety disarm failed before the passive check: {disarm}"
            )
        res = client.send("vibrate 20")
        if res.get("success") or res.get("code") != 4:
            raise AssertionError(
                f"Expected HID blocked (code 4) in PASSIVE state, got: {res}"
            )
        return res

    def check_arm_and_vibrate():
        try:
            arm = client.send("safety arm")
            if not arm.get("success"):
                raise AssertionError(f"safety arm failed: {arm}")
            vib = client.send("vibrate 30")
            if not vib.get("success"):
                raise AssertionError(f"vibrate 30 failed while ARMED: {vib}")
        finally:
            disarm = client.send("safety disarm")
            if not disarm.get("success"):
                raise AssertionError(f"safety disarm failed: {disarm}")
        return {"arm": arm, "vibrate": vib, "disarm": disarm}

    def check_estop_and_reset():
        estop = client.send("estop")
        if not estop.get("success"):
            raise AssertionError(f"estop failed: {estop}")
        blocked = client.send("safety arm")
        if blocked.get("success") or blocked.get("code") != 4:
            client.send("safety disarm")
            raise AssertionError(f"Expected ACK code 4 while ESTOPPED, got: {blocked}")
        reset = client.send("safety reset")
        if not reset.get("success"):
            raise AssertionError(f"safety reset failed: {reset}")
        return {"estop": estop, "arm_blocked": blocked, "reset": reset}

    def check_software_arm_blocked():
        arm = client.send("safety arm")
        if arm.get("success") or arm.get("code") != 4:
            raise AssertionError(
                f"Expected wire safety arm to be blocked (code 4) under PHYS_ONLY policy, got: {arm}"
            )
        return arm

    def check_estop_blocks_software_reset():
        estop = client.send("estop")
        if not estop.get("success"):
            raise AssertionError(f"estop failed: {estop}")
        reset = client.send("safety reset")
        if reset.get("success") or reset.get("code") != 4:
            raise AssertionError(
                f"Expected wire safety reset to be blocked (code 4) under PHYS_ONLY policy, got: {reset}"
            )
        return {"estop": estop, "reset_blocked": reset}

    plan = [("connect", check_connect), ("safety_status", check_safety_status)]
    if not status_only:
        plan.append(("passive_blocks_hid", check_passive_blocks_hid))
        if require_physical_confirm:
            plan.extend(
                [
                    ("software_arm_blocked", check_software_arm_blocked),
                    ("estop_blocks_software_reset", check_estop_blocks_software_reset),
                ]
            )
        else:
            plan.extend(
                [
                    ("arm_vibrate_disarm", check_arm_and_vibrate),
                    ("estop_and_reset", check_estop_and_reset),
                ]
            )

    try:
        for name, check in plan:
            result = _run_check(name, check)
            checks.append(result)
            if not result["passed"]:
                break
    finally:
        skipped = [name for name, _ in plan[len(checks) :]]
        disconnected = _run_check("disconnect", client.disconnect)
        if not disconnected["passed"]:
            checks.append(disconnected)

    all_passed = all(c["passed"] for c in checks)
    return {
        "passed": all_passed,
        "status_only": status_only,
        "mode": getattr(client, "connection_type", "unknown"),
        "target": getattr(client, "connection_target", "unknown"),
        "checks": checks,
        "skipped": skipped,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="RubberOtter HIL smoke test harness")
    parser.add_argument(
        "--simulate",
        action="store_true",
        help="Run against isolated VirtualRubberOtter simulator",
    )
    parser.add_argument(
        "--port", help="USB CDC Serial port of attached ATmega32U4 device"
    )
    parser.add_argument(
        "--ble-address", help="BLE MAC/UUID address of attached RubberOtter device"
    )
    parser.add_argument(
        "--baud", type=int, default=9600, help="Serial baud rate (default: 9600)"
    )
    parser.add_argument(
        "--timeout", type=float, default=3.0, help="ACK timeout in seconds"
    )
    parser.add_argument("--json-report", help="Optional path to write JSON report")
    parser.add_argument(
        "--status-only",
        action="store_true",
        help="Connect and query safety status only",
    )
    parser.add_argument(
        "--require-physical-confirm",
        action="store_true",
        help="Validate hardened REQUIRE_PHYSICAL_CONFIRM=1 policy (wire safety arm/reset must return code 4)",
    )
    args = parser.parse_args()

    if args.simulate:
        client = VirtualRubberOtter(
            safe_mode_default=True,
            require_physical_confirm=args.require_physical_confirm,
        )
    elif args.port:
        client = RubberOtter(
            port=args.port,
            use_ble=False,
            baud=args.baud,
            timeout=args.timeout,
            retries=0,
        )
    elif args.ble_address:
        client = RubberOtter(
            ble_address=args.ble_address, use_ble=True, timeout=args.timeout, retries=0
        )
    else:
        parser.error("Specify --simulate, --port <PORT>, or --ble-address <ADDR>")

    report = run_hil_suite(
        client,
        require_physical_confirm=args.require_physical_confirm,
        status_only=args.status_only,
    )
    for chk in report["checks"]:
        status = "PASS" if chk["passed"] else "FAIL"
        print(f"[{status}] {chk['name']} ({chk['duration_ms']} ms)")
        if not chk["passed"]:
            print(f"       error: {chk.get('error')}")

    if args.json_report:
        Path(args.json_report).write_text(
            json.dumps(report, indent=2) + "\n", encoding="utf-8"
        )

    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
