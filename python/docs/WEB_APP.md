# RubberOtter REST API Reference

A local Flask server for controlling a RubberOtter device over HTTP, through **Bluetooth LE (BLE)** or USB serial. It has no web page of its own. For a graphical interface, use [RubberDeck](https://atacanymc.github.io/RubberDeck/).

See also: [Capabilities and command reference](CAPABILITIES_AND_COMMANDS.md)

---

## Start the server

```bash
pip install "rubberotter[web]"
export RUBBEROTTER_API_TOKEN="choose-a-private-token"
python -c 'from rubberotter.web import run_server; run_server()'
```

The API listens on `http://127.0.0.1:8080/api/`. Set the token yourself: without `RUBBEROTTER_API_TOKEN`, the server picks a random one and does not print it.

## Authentication and confirmation

- Every request needs `Authorization: Bearer <token>` or `X-API-Key: <token>`. Otherwise the API returns `401`.
- Requests that act on the device, such as `/api/type` and `/api/macro/run`, also need `X-Confirm-Action: true` or `"confirm": true` in the JSON body. Otherwise the API returns `403`.

```bash
curl -X POST http://127.0.0.1:8080/api/vibrate \
  -H "Authorization: Bearer $RUBBEROTTER_API_TOKEN" \
  -H "X-Confirm-Action: true" \
  -H "Content-Type: application/json" \
  -d '{"duration": 150}'
```

---

## Endpoints

| Endpoint | Method | Description | Example Request Body |
| :--- | :--- | :--- | :--- |
| `/api/scan` | `GET` | Scans BLE devices & USB ports | `?timeout=2.5` |
| `/api/status` | `GET` | Returns active connection status | — |
| `/api/connect` | `POST` | Connects to specified BLE or USB target | `{"ble_address": "60F9F128..."}` or `{"port": "/dev/cu.usbmodem1"}` |
| `/api/disconnect` | `POST` | Disconnects active hardware connection | — |
| `/api/send` | `POST` | Transmits framed command payload | `{"cmd": "vibrate 200", "raw": false, "no_ack": false}` |
| `/api/type` | `POST` | Types text payload via USB HID | `{"text": "Hello World\n"}` |
| `/api/press` | `POST` | Presses a single key | `{"key": "MEDIA_PLAY_PAUSE"}` or `{"key": "f5"}` |
| `/api/combo` | `POST` | Triggers key combination sequence | `{"keys": ["GUI", "space"]}` |
| `/api/mouse` | `POST` | Triggers virtual mouse action | `{"action": "click", "button": "left"}` or `{"action": "wheel", "wheel": 1}` |
| `/api/jiggler` | `POST` | Controls background Mouse Jiggler | `{"action": "toggle"}` |
| `/api/vibrate` | `POST` | Triggers vibration motor | `{"duration": 150}` |
| `/api/ble-name` | `POST` | Updates advertised BLE name | `{"name": "Otter_Pro"}` |
| `/api/macro/list`| `GET/POST`| Deprecated: always returns `501` (`ERR_NOT_SUPPORTED`) | — |
| `/api/macro/run` | `POST` | Runs EEPROM macro slot | `{"slot": "m0"}` |
| `/api/macro/save`| `POST` | Saves command sequence to EEPROM slot | `{"slot": "m0", "body": "vibrate 150 && type \"Hello\\n\""}` |
