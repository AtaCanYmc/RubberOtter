"""Check the two Python codecs against the shared offline wire fixtures."""

from __future__ import annotations

import json
import runpy
import sys
from pathlib import Path


def main() -> None:
    orca_root = Path(sys.argv[1]).resolve()
    otter = runpy.run_path(
        str(Path(__file__).resolve().parents[1] / "python/rubberotter/protocol.py")
    )
    orca = runpy.run_path(str(orca_root / "python/rubberorca/protocol.py"))
    fixtures = json.load(sys.stdin)
    frames: dict[str, list[str | None]] = {}

    for name, codec, cap in (("rubberotter", otter, 384), ("rubberorca", orca, 1024)):
        assert codec["PAYLOAD_MAX"] == cap, f"{name} payload limit changed"
        assert (codec["STX"], codec["VERSION"], codec["ETX"]) == (2, 1, 3), name
        frames[name] = []
        for payload, seq in fixtures["frames"]:
            data = payload.encode("utf-8")
            try:
                encoded = (
                    codec["build_frame"](seq, data)
                    if name == "rubberotter"
                    else codec["build_frame"](payload, seq)
                )
            except codec["ProtocolError"]:
                assert len(data) > cap, (
                    f"{name} rejected a payload within its byte limit"
                )
                frames[name].append(None)
            else:
                assert len(data) <= cap, (
                    f"{name} accepted a payload beyond its byte limit"
                )
                frames[name].append(encoded.hex())

        for encoded, seq, status, code in fixtures["acks"]:
            ack = codec["parse_ack"](bytes.fromhex(encoded))
            if name == "rubberotter":
                actual = ack["seq"], ack["status"], ack["code"], ack["success"]
            else:
                actual = ack.seq, int(ack.ok), ack.code, ack.ok and ack.code == 0
            assert actual == (seq, status, code, status == 1 and code == 0), (
                f"{name}: {encoded}"
            )

    print(json.dumps(frames))


if __name__ == "__main__":
    main()
