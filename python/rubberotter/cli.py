"""
Rubber Otter Package CLI Module
Provides subcommands for device scanning, payload transmission, macro management, interactive shell, MCP Server, and Web App server launch.
"""

import argparse
import asyncio
import contextlib
import json
import os
import sys
import time
from typing import Any

readline: Any = None
try:
    import readline as _readline
    readline = _readline
except ImportError:
    pass

from .client import MACRO_LIST_UNSUPPORTED, RubberOtter, RubberOtterConnectionError
from .protocol import quote_text
from .scanner import scan_ble_devices, scan_serial_ports
from .simulator import VirtualRubberOtter


class Colors:
    HEADER = "\033[95m"
    OKBLUE = "\033[94m"
    OKCYAN = "\033[96m"
    CYAN = "\033[96m"
    OKGREEN = "\033[92m"
    WARNING = "\033[93m"
    FAIL = "\033[91m"
    ENDC = "\033[0m"
    BOLD = "\033[1m"


def colorize(text: str, color: str, disable_color: bool = False) -> str:
    if disable_color or not sys.stdout.isatty():
        return text
    return f"{color}{text}{Colors.ENDC}"


def _create_client(args: argparse.Namespace) -> RubberOtter | VirtualRubberOtter:
    """Returns the simulator for --simulate, otherwise a client for the requested transport."""
    if args.simulate:
        # Start armed: a one-shot command cannot arm a fresh simulator first.
        return VirtualRubberOtter(safe_mode_default=False)
    return RubberOtter(
        port=args.port,
        ble_address=args.ble_address,
        ble_target=args.target,
        baud=args.baud,
        timeout=args.timeout,
        retries=args.retries,
        raw=args.raw,
        no_ack=args.no_ack,
    )


def handle_scan(args):
    """Handles device discovery scanning."""
    result: dict[str, Any] = {"serial_ports": [], "ble_devices": []}

    if args.simulate:
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print(colorize("[*] Simulation mode: hardware scan skipped.", Colors.OKCYAN))
        return

    with contextlib.ExitStack() as stack:
        if args.json:
            devnull = stack.enter_context(open(os.devnull, "w"))
            stack.enter_context(contextlib.redirect_stdout(devnull))

        if args.mode in ["ble", "all"]:
            scan_time = getattr(args, "scan_timeout", 5.0)
            if not args.json:
                print(colorize(f"\n📡 SCANNING BLUETOOTH LE (BLE) DEVICES (Timeout: {scan_time}s)...", Colors.HEADER))
            ble_res = scan_ble_devices(target_name=args.target, timeout=scan_time)
            result["ble_devices"] = ble_res.get("devices", [])
            if ble_res.get("error"):
                result["ble_error"] = ble_res["error"]

            if not args.json:
                for d in result["ble_devices"]:
                    tag = " ★ [MATCH - Rubber Otter BLE]" if d.get("is_target") else ""
                    print(f" Device: {d['name']}")
                    print(f"   - Address: {d['address']}")
                    print(f"   - RSSI:    {d['rssi']} dBm{tag}")
                    print("-" * 50)

        if args.mode in ["serial", "all"]:
            if not args.json:
                print(colorize("\n🔌 SCANNING USB / SERIAL PORTS...", Colors.HEADER))
            ports = scan_serial_ports()
            result["serial_ports"] = ports
            if not args.json:
                for p in ports:
                    match_str = f" ★ [MATCH: {p['board']}]" if p.get("candidate") else ""
                    print(f" Port: {p['device']} {match_str}")
                    print(f"   - Desc: {p['description']}")
                    print(f"   - HWID: {p['hwid']}")
                    print("-" * 50)

    if args.json:
        print(json.dumps(result, indent=2))
    elif not result.get("serial_ports") and not result.get("ble_devices"):
        print(colorize("\n[!] No Rubber Otter devices detected.", Colors.WARNING))


def handle_send(args):
    """Handles sending framed payloads."""
    try:
        otter = _create_client(args)
        if not args.json:
            mode_str = " (RAW)" if args.raw else ""
            print(colorize(f"Sending payload to {otter.connection_target}{mode_str}: ", Colors.OKBLUE) + f"'{args.cmd}' (seq={args.seq})")

        res = otter.send(args.cmd, seq=args.seq, raw=args.raw, no_ack=args.no_ack)
        otter.disconnect()

        if args.json:
            print(json.dumps(res, indent=2))
        else:
            if res.get("success"):
                note = f" ({res.get('note')})" if res.get("note") else ""
                print(colorize(f"✔ ACK Received!{note} (Seq: {res.get('seq')}, Status: {res.get('status')}, Code: {res.get('code')})", Colors.OKGREEN))
            else:
                print(colorize(f"✖ Error: {res.get('error') or 'Command execution failed'}", Colors.FAIL))
                sys.exit(1)
    except RubberOtterConnectionError as e:
        err = {"error": str(e), "success": False}
        if args.json:
            print(json.dumps(err))
        else:
            print(colorize(f"[!] {e}", Colors.FAIL))
        sys.exit(1)


def handle_type(args):
    args.cmd = f"type {quote_text(args.text)}"
    handle_send(args)


def handle_macro(args):
    if args.action == "list":
        if args.json:
            print(json.dumps({"success": False, "error": MACRO_LIST_UNSUPPORTED}))
        else:
            print(colorize(f"[!] {MACRO_LIST_UNSUPPORTED}", Colors.FAIL))
        sys.exit(1)
    elif args.action == "save":
        if not args.slot or not args.body:
            print(colorize("[!] Usage: rubberotter macro save mX \"<body_command>\"", Colors.FAIL))
            sys.exit(1)
        cmd = f"macro define {args.slot} {{ {args.body} }}"
    elif args.action == "run":
        if not args.slot:
            print(colorize("[!] Usage: rubberotter macro run mX", Colors.FAIL))
            sys.exit(1)
        cmd = f"macro run {args.slot}"

    args.cmd = cmd
    handle_send(args)


def handle_jiggler(args):
    action = args.action.lower()
    # Send on/off: firmware up to 1.8.0 acknowledges start/stop without acting on them.
    wire_action = {"start": "on", "stop": "off"}.get(action, action)
    args.cmd = f"jiggler {wire_action}"
    handle_send(args)


def handle_vibrate(args):
    if args.duration <= 0:
        print(colorize("[!] Duration must be positive in milliseconds.", Colors.FAIL))
        sys.exit(1)
    args.cmd = f"vibrate {args.duration}"
    handle_send(args)


def handle_blename(args):
    if not args.name:
        print(colorize("[!] Please specify a new BLE name.", Colors.FAIL))
        sys.exit(1)
    args.cmd = f'ble name "{args.name}"'
    handle_send(args)


def handle_shell(args):
    """Launches interactive REPL command prompt."""
    try:
        otter = _create_client(args)
        otter.connect()
    except RubberOtterConnectionError as e:
        print(colorize(f"[!] {e}", Colors.FAIL))
        sys.exit(1)

    print(colorize("=" * 60, Colors.OKCYAN))
    print(colorize(" 🦦 Rubber Otter Interactive Console", Colors.BOLD + Colors.HEADER))
    print(colorize(f" Connected Target: {otter.connection_target}", Colors.OKBLUE))
    print(colorize(" Type commands directly or 'help' for options. Type 'exit' to quit.", Colors.OKCYAN))
    print(colorize("=" * 60, Colors.OKCYAN))

    commands = ["type ", "delay ", "enter", "tab", "backspace", "vibrate ", "jiggler toggle", "macro run ", "help", "exit"]

    def completer(text, state):
        options = [c for c in commands if c.startswith(text)]
        if state < len(options):
            return options[state]
        return None

    if readline is not None:
        readline.set_completer(completer)
        readline.parse_and_bind("tab: complete")

    seq = 1
    try:
        while True:
            try:
                line = input(colorize("otter> ", Colors.BOLD + Colors.OKGREEN)).strip()
                if not line:
                    continue
                if line.lower() in ["exit", "quit"]:
                    print(colorize("Goodbye!", Colors.OKCYAN))
                    break
                if line.lower() == "clear":
                    os.system("clear")
                    continue

                res = otter.send(line, seq=seq, raw=args.raw, no_ack=args.no_ack)
                seq = (seq % 254) + 1

                if res.get("success"):
                    print(colorize(f" ✔ ACK (seq={res.get('seq')})", Colors.OKGREEN))
                else:
                    print(colorize(f" ✖ Error: {res.get('error') or 'Execution failed'}", Colors.FAIL))

            except (KeyboardInterrupt, EOFError):
                print(colorize("\nGoodbye!", Colors.OKCYAN))
                break
    finally:
        otter.disconnect()


def handle_serve(args):
    """Redirects to the standalone RubberDeck Control PWA."""
    import webbrowser
    url = "https://atacanymc.github.io/RubberDeck/"
    print(colorize(f"[*] The local web dashboard has moved to RubberDeck: {url}", Colors.CYAN))
    webbrowser.open(url)


def handle_mcp(args):
    """Launches the Model Context Protocol (MCP) server or outputs config snippets."""
    if args.config_claude:
        py_path = sys.executable
        config: dict[str, Any] = {
            "mcpServers": {
                "rubberotter": {
                    "command": py_path,
                    "args": ["-m", "rubberotter.mcp.server"]
                }
            }
        }
        print(colorize("\n📋 Claude Desktop MCP Configuration:", Colors.HEADER))
        print(colorize("Add the following snippet to ~/Library/Application Support/Claude/claude_desktop_config.json:\n", Colors.OKBLUE))
        print(json.dumps(config, indent=2))
        return

    if args.config_cursor:
        py_path = sys.executable
        config = {
            "name": "rubberotter",
            "command": py_path,
            "args": ["-m", "rubberotter.mcp.server"],
            "type": "stdio"
        }
        print(colorize("\n📋 Cursor / Antigravity / Windsurf MCP Configuration:", Colors.HEADER))
        print(colorize("Add this to your MCP Settings / mcp.json:\n", Colors.OKBLUE))
        print(json.dumps(config, indent=2))
        return

    if args.list_tools:
        from .ai.tools import RubberOtterToolRegistry
        registry = RubberOtterToolRegistry()
        tools = registry.list_tools()
        if args.json:
            print(json.dumps([t.to_mcp_tool() for t in tools], indent=2))
        else:
            print(colorize(f"\n🛠️ Available Rubber Otter AI / MCP Tools ({len(tools)}):", Colors.HEADER))
            for t in tools:
                print(f" • {colorize(t.name, Colors.BOLD + Colors.OKGREEN)}: {t.description}")
        return

    # Run MCP stdio server
    from .mcp.server import run_stdio_server
    try:
        otter: Any = None
        if getattr(args, "simulate", False):
            otter = VirtualRubberOtter(safe_mode_default=False)
            otter.connect()
        elif args.port or args.ble_address:
            otter = RubberOtter(
                port=args.port,
                ble_address=args.ble_address,
                ble_target=args.target,
                baud=args.baud,
                timeout=args.timeout,
            )
        asyncio.run(run_stdio_server(client=otter))
    except KeyboardInterrupt:
        pass


def handle_doctor(args):
    import importlib.util
    import platform
    print(f"Python: {platform.python_version()}")
    for pkg in ("serial", "bleak"):
        print(f"Package {pkg}: {'ok' if importlib.util.find_spec(pkg) else 'missing'}")
    try:
        import serial.tools.list_ports
        ports = [p.device for p in serial.tools.list_ports.comports()]
        print(f"Serial ports ({len(ports)}): {', '.join(ports) if ports else 'none'}")
    except Exception as ex:
        print(f"Serial ports: error ({ex})")
    if getattr(args, "ping", False):
        t0 = time.perf_counter()
        client: Any
        if getattr(args, "simulate", False):
            client = VirtualRubberOtter()
        else:
            client = RubberOtter(
                port=args.port,
                ble_address=args.ble_address,
                use_ble=not bool(args.port),
                ble_target=args.target,
                baud=args.baud,
                timeout=args.timeout,
                retries=args.retries,
                raw=args.raw,
                no_ack=args.no_ack,
            )
        client.connect()
        dt_ms = (time.perf_counter() - t0) * 1000.0
        print(f"Connect/ACK latency: {dt_ms:.1f} ms")
        client.disconnect()


def _shared_options(*, suppress_defaults: bool = False) -> argparse.ArgumentParser:
    """Builds the parent parser holding the options accepted before or after the subcommand.

    Subcommands need suppressed defaults: argparse copies every subparser value onto the
    main namespace, so a real default would overwrite an option given before the subcommand.
    """
    parser = argparse.ArgumentParser(add_help=False)
    actions = [
        parser.add_argument("--ble-address", "-b", help="Target Bluetooth LE (BLE) device MAC or UUID address"),
        parser.add_argument("--target", default="Otter", help="Target BLE advertised name filter (default: Otter)"),
        parser.add_argument("--port", help="Target USB Serial port (if explicitly connecting over USB)"),
        parser.add_argument("--baud", type=int, default=9600, help="Serial baud rate (default: 9600)"),
        parser.add_argument("--seq", type=int, default=1, help="Sequence number (0-255)"),
        parser.add_argument("--timeout", type=float, default=3.0, help="ACK timeout in seconds (default: 3.0)"),
        parser.add_argument("--retries", type=int, default=2, help="Number of retry attempts (default: 2)"),
        parser.add_argument("--raw", action="store_true", help="Send un-framed raw string payload (for custom/simple MCU sketches)"),
        parser.add_argument("--no-ack", action="store_true", help="Transmit payload without waiting for ACK response"),
        parser.add_argument("--simulate", action="store_true", help="Use isolated VirtualRubberOtter simulator (no physical hardware or HID)"),
        parser.add_argument("--json", action="store_true", help="Output machine-readable JSON format"),
    ]
    if suppress_defaults:
        for action in actions:
            action.default = argparse.SUPPRESS
    return parser


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(
        prog="rubberotter",
        description="Rubber Otter Device Discovery, Management, MCP Server & Web Dashboard CLI",
        parents=[_shared_options()],
        formatter_class=argparse.RawTextHelpFormatter,
    )

    parent_parser = _shared_options(suppress_defaults=True)
    subparsers = parser.add_subparsers(dest="subcommand", help="Subcommands")

    # scan
    p_scan = subparsers.add_parser("scan", parents=[parent_parser], help="Scan for connected USB Serial ports & BLE devices")
    p_scan.add_argument("--mode", choices=["serial", "ble", "all"], default="all", help="Scan mode (default: all)")
    p_scan.add_argument("--scan-timeout", type=float, default=5.0, help="BLE scan timeout in seconds")

    # send
    p_send = subparsers.add_parser("send", parents=[parent_parser], help="Send framed payload command string")
    p_send.add_argument("cmd", help="Command string (e.g. 'type \"Hello\\n\"' or 'vibrate 200')")

    # type
    p_type = subparsers.add_parser("type", parents=[parent_parser], help="Send typing command payload")
    p_type.add_argument("text", help="Text payload string to type")

    # macro
    p_macro = subparsers.add_parser("macro", parents=[parent_parser], help="Manage EEPROM macros")
    p_macro.add_argument("action", choices=["list", "save", "run"], help="Macro action (list is deprecated: not supported by firmware)")
    p_macro.add_argument("slot", nargs="?", help="Macro slot name (e.g. m0, m1)")
    p_macro.add_argument("body", nargs="?", help="Command string to store in macro slot (for save)")

    # jiggler
    p_jiggler = subparsers.add_parser("jiggler", parents=[parent_parser], help="Control mouse jiggler mode")
    p_jiggler.add_argument("action", choices=["start", "stop", "toggle"], default="toggle", nargs="?")

    # vibrate
    p_vibrate = subparsers.add_parser("vibrate", parents=[parent_parser], help="Trigger vibration motor haptics")
    p_vibrate.add_argument("duration", type=int, help="Duration in milliseconds")

    # ble-name
    p_blename = subparsers.add_parser("ble-name", parents=[parent_parser], help="Change HM-10 advertised BLE name")
    p_blename.add_argument("name", help="New advertised BLE name string")

    # shell
    subparsers.add_parser("shell", parents=[parent_parser], help="Launch interactive REPL command prompt")

    # serve
    p_serve = subparsers.add_parser("serve", parents=[parent_parser], help="Launch Rubber Otter Web Dashboard Server")
    p_serve.add_argument("--host", default="127.0.0.1", help="Server host address (default: 127.0.0.1)")
    p_serve.add_argument("--web-port", type=int, default=8080, help="Web Server HTTP port (default: 8080)")
    p_serve.add_argument("--debug", action="store_true", help="Enable Flask debug mode")

    # mcp
    p_mcp = subparsers.add_parser("mcp", parents=[parent_parser], help="Start Model Context Protocol (MCP) server for Claude, Cursor, Antigravity")
    p_mcp.add_argument("--config-claude", action="store_true", help="Print Claude Desktop MCP configuration JSON snippet")
    p_mcp.add_argument("--config-cursor", action="store_true", help="Print Cursor / Windsurf MCP configuration JSON snippet")
    p_mcp.add_argument("--list-tools", action="store_true", help="List all available AI & MCP tools")

    # doctor
    p_doctor = subparsers.add_parser("doctor", parents=[parent_parser], help="Check local environment, serial ports, and ACK latency")
    p_doctor.add_argument("--ping", action="store_true", help="Measure live ACK round-trip latency on connected device")

    args = parser.parse_args()

    if not args.subcommand:
        parser.print_help()
        sys.exit(0)

    handlers = {
        "scan": handle_scan,
        "send": handle_send,
        "type": handle_type,
        "macro": handle_macro,
        "jiggler": handle_jiggler,
        "vibrate": handle_vibrate,
        "ble-name": handle_blename,
        "shell": handle_shell,
        "serve": handle_serve,
        "mcp": handle_mcp,
        "doctor": handle_doctor,
    }

    handler = handlers.get(args.subcommand)
    if handler:
        handler(args)


if __name__ == "__main__":
    main()
