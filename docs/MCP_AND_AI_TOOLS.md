# MCP & AI Agent Tools

RubberOtter includes native support for the **Model Context Protocol (MCP)** and modern **AI Agent Frameworks** (LangChain, CrewAI, OpenAI Function Calling, Anthropic Claude Tools).

This allows any AI assistant, LLM desktop app, or autonomous agent to wirelessly control host PCs, type commands, manipulate cursor vectors, navigate presentations, lock workstations, and trigger hardware haptics via the RubberOtter ATmega32U4 controller.

---

## Model Context Protocol (MCP) Setup

![RubberOtter MCP Architecture](assets/mcp-architecture.svg)

*[Interactive HTML](assets/mcp-architecture.html)*

### 1. Claude Desktop Integration

1. Generate your local executable configuration:
   ```bash
   rubberotter mcp --config-claude
   ```
2. Open `~/Library/Application Support/Claude/claude_desktop_config.json` (macOS) or `%APPDATA%\Claude\claude_desktop_config.json` (Windows) and add:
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
3. Restart Claude Desktop. The 13 RubberOtter tools appear in the tools menu.

### 2. Cursor / Windsurf / Antigravity Integration

Add the following to your `mcp.json` / MCP Server settings:
```json
{
  "name": "rubberotter",
  "command": "rubberotter",
  "args": ["mcp"],
  "type": "stdio"
}
```

---

## Approvals and Emergency Stop

An assistant with these tools can type on a real computer, so the server asks before it acts.

- **`confirm` (default):** `rubberotter_status` runs freely. Every other tool is refused unless the call includes `approved: true`, or an approval callback accepts it.
- **`deny` and `allow_all`:** set with `RUBBEROTTER_MCP_APPROVAL_MODE`. Use `allow_all` only on a machine you can afford to lose.
- **Emergency stop:** `rubberotter_estop` blocks later tool calls and sends `estop` to a connected board.
- **Audit log:** set `RUBBEROTTER_AUDIT_LOG=/path/to/audit.jsonl` to record tool names and decisions. Typed text is never written to the log.

> [!IMPORTANT]
> The assistant writes the tool call, so it can set `approved: true` itself. Keep the tool confirmation prompt in your MCP client switched on.

Approval in the MCP server is separate from the safety lock on the board. A locked board rejects input even after you approve a tool call.

---

## Available MCP & AI Tools (13)

All JSON-RPC 2.0 error responses include `error.data.error_code` and `error.data.retryable` so autonomous agents can classify transient transport failures vs invalid parameters. Use `otter-cli doctor --ping` to verify local serial/BLE health and ACK latency.

| Tool Name | Parameters | Description |
| :--- | :--- | :--- |
| `rubberotter_type` | `text` (str), `auto_enter` (bool) | Injects arbitrary keystrokes, shell commands, or source code. |
| `rubberotter_key_combo` | `key` (str) | Presses key shortcuts (`enter`, `tab`, `gui_l`, `f5`, `escape`). |
| `rubberotter_mouse_move` | `dx` (int), `dy` (int) | Performs relative mouse pointer displacement (-127 to 127 px). |
| `rubberotter_mouse_click` | `button` ('left'/'right'/'middle') | Executes virtual USB mouse click. |
| `rubberotter_mouse_scroll` | `direction` ('up'/'down'), `steps` (int) | Scrolls mouse wheel. |
| `rubberotter_media` | `action` ('play_pause', 'next', 'prev', 'vol_up', 'vol_down', 'mute') | Host audio and track controls. |
| `rubberotter_presenter` | `action` ('next_slide', 'prev_slide', 'fullscreen', 'black_screen') | Presentation slide navigation. |
| `rubberotter_lock` | None | Instantly locks workstation screen (`Win+L` / `Ctrl+Cmd+Q`). |
| `rubberotter_jiggler` | None | Toggles periodic mouse micro-movements against OS idle sleep. |
| `rubberotter_vibrate` | `duration_ms` (int) | Triggers physical Pin 2 haptic vibration pulse on MCU hardware. |
| `rubberotter_macro` | `macro_name` (str) | Executes predefined gaming or security macro sequence. |
| `rubberotter_scan` | `timeout` (float) | Discovers nearby RubberOtter BLE devices. |
| `rubberotter_status` | None | Returns live connection telemetry and packet counters. |

---

## Python AI Agent Integration (LangChain / OpenAI / Claude)

### Direct Tool Registry Usage
```python
from rubberotter.ai.tools import RubberOtterToolRegistry

# Initialize registry
registry = RubberOtterToolRegistry()

# 1. Export schemas for OpenAI Function Calling
openai_tools = [t.to_openai_tool() for t in registry.list_tools()]

# 2. Export schemas for Anthropic Claude Tools
claude_tools = [t.to_anthropic_tool() for t in registry.list_tools()]

# 3. Direct execution
result = registry.execute("rubberotter_type", {"text": "echo 'Hello from AI Agent!'", "auto_enter": True})
print(result)
```

### LangChain Custom Tool Example
```python
from langchain.tools import StructuredTool
from rubberotter.ai.tools import RubberOtterToolRegistry

registry = RubberOtterToolRegistry()
langchain_tools = []

for tool_def in registry.list_tools():
    langchain_tools.append(
        StructuredTool.from_function(
            func=tool_def.handler,
            name=tool_def.name,
            description=tool_def.description
        )
    )
```
