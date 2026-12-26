# Wire Protocol Specification (v1)

RubberOtter uses a hybrid communication protocol designed for low-latency, robust transmission over **Bluetooth Low Energy (HM-10 / BT05 GATT)** and **USB CDC Serial**.

---

## 1. Protocol Layers

1. **Framed ASCII Command Mode (`STX` .. `ETX`)**: High-level commands, variable-length text typing, macro management, delays, and chaining.
2. **Single-Byte Quick Action Mode (`0x11` .. `0x85`)**: Ultra-low-latency 1-byte payloads for real-time media controls, presentation remotes, mouse clicks, and gestures.

---

## 2. Framed ASCII Packet Structure

![RubberOtter Wire Protocol v1 Packet Structure](assets/protocol-packet.svg)

Every multi-byte command frame follows this strict framing format:

```text
+----------+---------+----------+--------------+----------+----------+----------+
| STX      | VERSION | SEQ      | LENGTH       | PAYLOAD  | CHECKSUM | ETX      |
| (1 Byte) | (1 Byte)| (1 Byte) | (2 Bytes)    | (N Bytes)| (1 Byte) | (1 Byte) |
| 0x02     | 0x01    | 0..255   | Big-Endian   | ASCII    | XOR(pay) | 0x03     |
+----------+---------+----------+--------------+----------+----------+----------+
```

### Field Definitions

| Field | Size | Value | Description |
| :--- | :--- | :--- | :--- |
| **STX** | 1 byte | `0x02` | Start of Transmission marker |
| **VERSION** | 1 byte | `0x01` | Protocol specification version |
| **SEQ** | 1 byte | `uint8_t` | Frame sequence number echoed back in ACK |
| **LENGTH** | 2 bytes | `uint16_t` | **Big-endian** (`LEN_HI`, `LEN_LO`) payload byte count (at most 384) |
| **PAYLOAD** | N bytes | ASCII String | Command string (e.g. `type "Hello"`) |
| **CHECKSUM**| 1 byte | `uint8_t` | Cumulative XOR over **PAYLOAD bytes only** |
| **ETX** | 1 byte | `0x03` | End of Transmission marker |

### ACK Response Frame (6 Bytes)

```text
STX (0x02) | VERSION (0x01) | SEQ | STATUS (1=OK, 0=ERR) | CODE | ETX (0x03)
```

| Error Code | Meaning |
| :--- | :--- |
| `0` | Success |
| `1` | Unknown/empty command, bad version, or invalid arguments |
| `2` | Payload exceeds `PAYLOAD_MAX` (384 bytes) |
| `3` | XOR checksum mismatch |
| `4` | `ERR_SAFETY_BLOCKED` — Device is in `PASSIVE` or `ESTOPPED` state |

### Checksum Calculation Algorithm

```python
def compute_checksum(payload: bytes) -> int:
    chk = 0
    for byte in payload:
        chk ^= byte
    return chk
```

---

## 3. Framed Command Reference

Commands can be chained using `&&` or `;`. Both separators behave the same:

- Steps run in order and the chain stops at the first step that fails. An empty step counts as a failure (`ACK code 1`).
- The device sends one ACK for the whole chain: success, or the code of the step that failed. Steps that already ran are not undone, so a key held with `hold` stays held.
- The safety state and the E-Stop pin are checked before every step. Frames received while a chain runs, including `estop`, wait until it ends.
- Separators inside `"..."` or `{ ... }` belong to the command. Inside quotes, write `\"` for a quote and `\\` for a backslash.
- Keep the total running time below the client's ACK timeout (3 s by default in the Python SDK). A client that times out resends the frame, which runs the chain again.

Firmware up to 1.8.0 does not split chains: it runs only the first command and can still report success.

| Command Syntax | Arguments / Options | Description |
| :--- | :--- | :--- |
| `type "<string>"` | Text string (supports `\n`, `\t`, `\"`, `\\`) | Types text via USB HID Keyboard |
| `press <keys> [ms]` | Key names joined with `+` or spaces, e.g. `f5`, `ctrl+c`, `GUI space` | Presses the keys together for `ms` milliseconds (default 50). See [Key Names](#key-names) |
| `hold <modifiers>` | `ctrl`, `shift`, `alt`, `gui` | Holds one or more modifiers until they are released |
| `release <modifiers>` / `release all` | Modifiers or `all` | Releases the given modifiers, or every key |
| `media <action>` | `play_pause`, `next`, `prev`, `volume_up`, `volume_down`, `mute` | Presses a media key. Only `*_hid*` firmware builds have media keys; other builds reject the command with `ACK code 1` |
| `delay <ms>` | Milliseconds (1 to 65535) | Pauses execution on MCU |
| `vibrate <ms>` | Milliseconds (10 to 1000) | Triggers haptic vibration pulse |
| `mouse click <btn>` | `left`, `right`, `middle` | Virtual mouse click |
| `mouse move <x> <y>` | Delta X, Delta Y | Moves cursor relative to current position |
| `mouse scroll <amount>` | Positive = up, negative = down | Scrolls the mouse wheel |
| `jiggler <cmd>` | `on`, `off`, `toggle` (aliases: `start` = `on`, `stop` = `off`) | Controls non-blocking background mouse jiggler. Any other argument is rejected with `ACK code 1` and leaves the state unchanged. Firmware up to 1.8.0 acknowledges `start`, `stop` and unknown arguments without acting on them, so clients should send `on` / `off` |
| `macro define <slot> {<cmd>}`| `m0` - `m5`, command string | Persists macro chain to EEPROM |
| `macro run <slot>` | `m0` - `m5` | Executes saved EEPROM macro and returns one ACK with the result of the stored command. An empty slot, or a `macro run` stored inside a macro, is rejected with `ACK code 1`. Stored macros cannot be read back: there is no list command, and `macro list` is rejected with `ACK code 1` |
| `safety status` | None | Reports current safety state and policy (`SAFETY:<PASSIVE\|ARMED\|ESTOPPED> POLICY:<SOFT_OR_PHYS\|PHYS_ONLY>`) |
| `safety arm` / `safety disarm` | None | Arms HID execution (rejected with `ACK code 4` when `REQUIRE_PHYSICAL_CONFIRM=1` or `ESTOPPED`) or returns device to passive safe state |
| `estop` / `safety reset` | None | Latches emergency stop (releases all HID keys) or clears software latch to `PASSIVE` (rejected with `ACK code 4` if latched by physical Pin 4 or when `REQUIRE_PHYSICAL_CONFIRM=1`) |

### Key Names

- **Modifiers:** `ctrl`, `shift`, `alt`, `gui` (aliases `win` and `cmd`).
- **Other keys:** `enter`, `tab`, `backspace`, `esc`, `space`, `delete`, `insert`, `up`, `down`, `left`, `right`, `home`, `end`, `pageup`, `pagedown`, `capslock`, `plus`, `semicolon`, `f1` to `f12`, or a single printable character. `escape` and `return` also work.
- A combination has any number of modifiers and at most one other key. Names ignore case, so `CTRL C` presses Ctrl+C without Shift.
- A number after a space is the hold time: `press gui 5` holds GUI for 5 ms. Use `+` for a digit key: `press gui+5`. Write `semicolon` for the `;` key, because `;` separates commands.
- Characters are sent as US-layout key positions. On another host layout, a different character may appear.
- Unknown names and combinations the device cannot press are rejected with `ACK code 1`.

Firmware up to 1.8.0 presses only the first name of a combination and acknowledges unknown keys without pressing anything. Update the firmware before relying on combinations.

---

## 4. Single-Byte Quick Action Codes

For instant latency without frame overhead (used by Web PWA trackpad, media, and presentation buttons). Media codes need a `*_hid*` firmware build.

Firmware up to 1.8.0 does not support `0x80`: it ignores that byte and runs `dX` and `dY` as commands of their own. A drag of 49 pixels (`0x31`) locks the screen. Do not send `0x80` to an armed board, or use the RubberDeck trackpad with it, until its firmware is updated.

| Category | Action | Hex Code | Host Execution |
| :--- | :--- | :--- | :--- |
| **Media** | Play / Pause | `0x11` | Media Play/Pause toggle |
| | Next Track | `0x12` | Next track media key |
| | Previous Track | `0x13` | Previous track media key |
| | Volume Up | `0x14` | Increment volume |
| | Volume Down | `0x15` | Decrement volume |
| | Mute Toggle | `0x16` | Mute toggle |
| **Presentation** | Next Slide | `0x21` | Right Arrow (`KEY_RIGHT_ARROW`) |
| | Previous Slide | `0x22` | Left Arrow (`KEY_LEFT_ARROW`) |
| | Fullscreen Slide | `0x23` | F5 (`KEY_F5`) |
| | Black / White Screen | `0x24` | Key `B` / `W` toggle |
| **Security** | Lock Screen | `0x31` | `Win + L` (Windows) / `Ctrl+Cmd+Q` (macOS) |
| | Mouse Jiggler Toggle | `0x32` | Toggles periodic subtle cursor movement |
| | Task Manager | `0x33` | `Ctrl + Shift + Esc` (Windows) |
| | Show Desktop | `0x34` | `Win + D` (Windows) |
| **Trackpad / Mouse** | Move Relative | `0x80` | Followed by 2 signed bytes: `[0x80, dX, dY]` |
| | Left Click | `0x81` | Mouse left click |
| | Right Click | `0x82` | Mouse right click |
| | Middle Click | `0x83` | Mouse middle click |
| | Scroll Up | `0x84` | Mouse wheel scroll up |
| | Scroll Down | `0x85` | Mouse wheel scroll down |
| **Gaming** | CS Buy Armor/Helmet | `0x41` | Quick buy sequence (`b` -> `4` -> `2`) |
