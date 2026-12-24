[← Back to Root Repository](../README.md)

# Rubber Otter Python SDK and CLI

Python client library, command-line interface, Model Context Protocol (MCP) server, and local REST API for the Rubber Otter USB HID ecosystem.

## Table of Contents

- [Overview](#overview)
- [Installation](#installation)
- [Quick Start](#quick-start)
- [Model Context Protocol (MCP) Server](#model-context-protocol-mcp-server)
- [AI Agent Tool Registry](#ai-agent-tool-registry)
- [Python SDK Reference](#python-sdk-reference)
- [CLI Command Reference](#cli-command-reference)
- [REST API](#rest-api)
- [Testing](#testing)
- [Türkçe Özet](#türkçe-özet)

## Overview

`rubberotter` communicates with Rubber Otter microcontrollers across two primary transport mechanisms:
1. **Bluetooth Low Energy (BLE)**: Connects to HM-10 or ESP32 peripherals using Bleak. Auto-discovers devices by advertising name and GATT service UUID `0xFFE0`.
2. **USB CDC Serial**: Connects directly to MCU serial endpoints using PySerial.

The library encapsulates packet framing, sequence counting, checksum generation, and ACK validation.

## Installation

Install the core SDK (USB Serial + BLE, no Flask required):

```bash
pip install rubberotter
```

Install optional extras as needed:

```bash
pip install "rubberotter[web]"   # Local Flask diagnostic Web API
pip install "rubberotter[dev]"   # Development, linting, and full test suite
```

Or install in editable development mode from source:

```bash
cd python
pip install -e ".[dev]"
```

### Runtime Requirements
- Python 3.10 or higher.
- Core: `bleak >= 0.20.0`, `pyserial >= 3.5`
- Optional `[web]`: `flask >= 3.0.0`

## Virtual Device Simulator (No Hardware Required)

Use `VirtualRubberOtter` (or `--simulate` in the CLI) to test SDK, CLI, and MCP workflows in complete isolation with zero OS HID injection:

```python
from rubberotter import VirtualRubberOtter

with VirtualRubberOtter(safe_mode_default=True) as sim:
    sim.safety_arm()
    sim.type("Hello from simulator")
    print(sim.event_log)
```

```bash
rubberotter doctor --simulate --ping
rubberotter mcp --simulate
```

## Quick Start

```bash
# Scan for nearby BLE devices and USB ports
rubberotter scan

# Type text via USB HID
rubberotter type "Hello from Rubber Otter\n"

# Trigger a 150ms vibration pulse
rubberotter vibrate 150

# Toggle background mouse jiggler
rubberotter jiggler toggle
```

## Model Context Protocol (MCP) Server

Rubber Otter implements a JSON-RPC 2.0 stdio Model Context Protocol (MCP) server for integration with AI assistants such as Claude Desktop, Cursor, and Antigravity.

### Security & Approval Policy

- **Default approval mode (`confirm`):** Read-only tools (`rubberotter_status`) run without confirmation; all HID-injecting tools require explicit approval (via `approval_callback` or `approved: true`) unless `RUBBEROTTER_MCP_APPROVAL_MODE=allow_all` is set.
- **Emergency stop:** Calling `rubberotter_estop` immediately blocks all subsequent HID tool calls (`ERR_ESTOP_ACTIVE`) and disarms connected hardware.
- **Privacy-safe audit logging:** Set `RUBBEROTTER_AUDIT_LOG=/path/to/audit.jsonl` to record structured JSON-lines events containing tool name, tier, decision, and argument lengths — raw keystrokes, text, and commands are never logged.

### Running the Server

```bash
# Start the stdio MCP server
rubberotter mcp

# Inspect registered MCP tools
rubberotter mcp --list-tools

# Output Claude Desktop configuration snippet
rubberotter mcp --config-claude

# Output Cursor configuration snippet
rubberotter mcp --config-cursor
```

### Claude Desktop Integration

Add the following block to your `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "rubberotter": {
      "command": "rubberotter",
      "args": ["mcp"]
    }
  }
}
```

## AI Agent Tool Registry

Export tool schemas directly to OpenAI function calling format or Anthropic tool definitions:

```python
from rubberotter.ai.tools import RubberOtterToolRegistry

registry = RubberOtterToolRegistry()

# Export schemas for OpenAI Function Calling
openai_tools = [tool.to_openai_tool() for tool in registry.list_tools()]

# Export schemas for Anthropic Claude Tools
claude_tools = [tool.to_anthropic_tool() for tool in registry.list_tools()]

# Execute tool programmatically
result = registry.execute("rubberotter_type", {"text": "make test\n", "auto_enter": True})
print(result)
```

## Python SDK Reference

### Synchronous Client (`RubberOtter`)

```python
from rubberotter import RubberOtter

# Auto-discovers BLE device or USB serial port
with RubberOtter() as otter:
    otter.vibrate(150)
    otter.type("git status\n")
    otter.delay(100)
    otter.mouse_click("left")
    otter.jiggler_toggle()
    otter.macro_save("m0", 'vibrate 100 && type "echo done\n"')
    otter.macro_run("m0")
```

### Asynchronous Client (`AsyncRubberOtter`)

```python
import asyncio
from rubberotter import AsyncRubberOtter

async def run():
    async with AsyncRubberOtter(use_ble=True) as otter:
        ack = await otter.type_async("Async execution\n")
        print("ACK Response:", ack)
        await otter.vibrate_async(200)

asyncio.run(run())
```

## CLI Command Reference

| Command | Arguments | Description |
| :--- | :--- | :--- |
| `rubberotter scan` | `[--json]` | Scans for USB serial ports and BLE peripherals. |
| `rubberotter type` | `"<text>"` | Sends keystroke injection payload. |
| `rubberotter send` | `"<command>"` | Sends a raw framed protocol command string. |
| `rubberotter vibrate` | `<ms>` | Triggers vibration motor for duration in milliseconds. |
| `rubberotter jiggler` | `start \| stop \| toggle` | Controls background mouse jiggler mode. |
| `rubberotter macro` | `run \| save` | Manages EEPROM non-volatile macro slots. |
| `rubberotter serve` | | Opens the [RubberDeck](https://atacanymc.github.io/RubberDeck/) web control app. |
| `rubberotter mcp` | `[--list-tools]` | Starts Model Context Protocol stdio server. |

## REST API

The `web` extra adds a token-protected Flask API for controlling the device from local scripts:

```bash
pip install "rubberotter[web]"
export RUBBEROTTER_API_TOKEN="choose-a-private-token"
python -c 'from rubberotter.web import run_server; run_server()'
```

The API listens on `http://127.0.0.1:8080/api/`. See the [REST API reference](docs/WEB_APP.md) for endpoints and headers. For a graphical interface, use [RubberDeck](https://atacanymc.github.io/RubberDeck/).

## Testing

Run the Python unit test suite:

```bash
python3 -m unittest discover -s tests -p "test_*.py"
```

## Türkçe Özet

Rubber Otter Python paketi, ATmega32U4 tabanlı Rubber Otter donanımını Bluetooth LE (HM-10 / ESP32) ve USB Seri Port üzerinden yönetmek için tasarlanmış istemci kütüphanesi, terminal aracı ve Model Context Protocol (MCP) sunucusudur.

Temel Yetenekler:
1. **Model Context Protocol (MCP)**: Claude Desktop, Cursor ve yapay zeka ajanlarının işletim sistemi üzerinde doğrudan fare/klavye komutları yürütmesini sağlar.
2. **Yapay Zeka Araç Kaydı**: OpenAI ve Anthropic formatında otomatik araç şemaları üretir.
3. **Senkron ve Asenkron API**: Python betikleri için `RubberOtter` ve `AsyncRubberOtter` istemcileri sunar.
4. **REST API**: Dahili Flask sunucusu, cihazı token korumalı HTTP istekleriyle yönetmenizi sağlar. Web arayüzü için RubberDeck kullanılır.
