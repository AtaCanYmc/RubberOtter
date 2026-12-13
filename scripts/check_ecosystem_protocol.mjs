import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { registerHooks } from "node:module";
import { resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const [orcaRoot, deckRoot] = process.argv.slice(2);
if (!orcaRoot || !deckRoot) {
  process.exitCode = 2;
  console.error("Usage: node scripts/check_ecosystem_protocol.mjs <RubberOrca root> <RubberDeck root>");
} else {
  await check(orcaRoot, deckRoot);
}

async function check(orcaRoot, deckRoot) {
  const protocolUrl = pathToFileURL(resolve(deckRoot, "src/protocol") + "/").href;
  // RubberDeck uses extensionless relative imports for its bundler.
  const hooks = registerHooks({
    resolve(specifier, context, next) {
      if (context.parentURL?.startsWith(protocolUrl) && /^\.\/\w+$/.test(specifier)) {
        return next(specifier + ".ts", context);
      }
      return next(specifier, context);
    },
  });
  const codec = await import(protocolUrl + "packetCodec.ts");
  const { DEVICE_PROFILES } = await import(protocolUrl + "profiles.ts");
  hooks.deregister();

  const frames = [
    ["", 0],
    ["status", 1],
    ["\u0000\u0002\u0003", 255],
    ["Türkçe 🦦", 256],
    ...[255, 256, 383, 384, 385, 1023, 1024, 1025].map((length) => ["a".repeat(length), 42]),
    ["é".repeat(192), 9],
    ["é".repeat(192) + "x", 9],
  ];
  const acks = [
    ["020100010003", 0, 1, 0],
    ["0201ff000103", 255, 0, 1],
    ["02012a000203", 42, 0, 2],
    ["020103000303", 3, 0, 3],
    ["020104000403", 4, 0, 4],
  ];
  const python = spawnSync(
    process.env.PYTHON ?? "python3",
    [fileURLToPath(new URL("./check_ecosystem_protocol.py", import.meta.url)), orcaRoot],
    { encoding: "utf8", input: JSON.stringify({ frames, acks }) },
  );
  if (python.error) throw python.error;
  assert.equal(python.status, 0, python.stderr);
  const encodedInPython = JSON.parse(python.stdout);

  for (const [name, cap] of [["rubberotter", 384], ["rubberorca", 1024]]) {
    const profile = DEVICE_PROFILES[name];
    assert.equal(profile.maxPayloadBytes, cap, name);
    for (const [index, [payload, seq]] of frames.entries()) {
      const data = Buffer.from(payload, "utf8");
      const label = `${name}: ${data.length} bytes, sequence ${seq}`;
      const pythonFrame = encodedInPython[name][index];
      if (data.length > cap) {
        assert.equal(pythonFrame, null, label);
        assert.throws(() => codec.encodeFramedPacket(payload, seq, profile), codec.PayloadLimitError, label);
        continue;
      }

      const packet = Buffer.from(codec.encodeFramedPacket(payload, seq, profile));
      const checksum = data.reduce((xor, byte) => xor ^ byte, 0);
      const expected = Buffer.concat([
        Buffer.from([2, 1, seq % 256, Math.floor(data.length / 256), data.length % 256]),
        data,
        Buffer.from([checksum, 3]),
      ]);
      assert.deepEqual(packet, expected, label);
      assert.equal(pythonFrame, expected.toString("hex"), label);
      const decoded = codec.decodeFramedPacket(packet);
      assert.equal(decoded?.payloadText, payload, label);
      assert.equal(decoded?.seq, seq % 256, label);

      packet[packet.length - 2] ^= 1;
      assert.equal(codec.decodeFramedPacket(packet), null, label);
      assert.equal(codec.decodeFramedPacket(expected.subarray(0, -1)), null, label);
    }
  }

  for (const [hex, seq, status, code] of acks) {
    const expected = Buffer.from(hex, "hex");
    assert.deepEqual(Buffer.from(codec.encodeAckPacket(seq, status === 1, code)), expected);
    assert.deepEqual(codec.parseAckPacket(expected), { seq, ok: status === 1, errorCode: code });
    assert.equal(codec.parseAckPacket(expected.subarray(0, -1)), null);
  }

  console.log(`Interop verified: ${frames.length} frames against each device profile and ${acks.length} ACKs.`);
}
