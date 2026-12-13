import assert from "node:assert/strict";
import test from "node:test";

import { buildDiagnosticBundle } from "../js/diagnostics-ui.js";

test("diagnostic JSON uses an allowlist and keeps a zero ACK latency", () => {
  const bundle = buildDiagnosticBundle(
    { os: { name: "macOS", guidance: "/dev/private" }, webSerial: true, subtleCrypto: true, secureContext: true },
    {
      selectedBoard: "esp32",
      selectedBaud: 1,
      lastAckMs: 0,
      releaseSummary: { fromCache: true, rateLimited: true, tagName: "custom host value", reason: "private URL" },
      port: "/dev/private",
      token: "private token",
      payload: "private input",
    },
  );
  assert.deepEqual(bundle, {
    schemaVersion: 1,
    os: "macOS",
    browser: { webSerial: true, sha256: true, secureContext: true },
    board: "esp32",
    caterinaBaud: 57600,
    releaseSource: "cache",
    firstPageAckMs: 0,
  });
});

test("unknown values and nonfinite measurements stay out of diagnostic JSON", () => {
  for (const latency of [NaN, Infinity, -1, "12", undefined]) {
    const bundle = buildDiagnosticBundle(
      { os: { name: "private user agent" }, webSerial: "yes" },
      { selectedBoard: "__proto__", lastAckMs: latency },
    );
    assert.equal(bundle.os, "unknown");
    assert.equal(bundle.board, null);
    assert.equal(bundle.caterinaBaud, null);
    assert.equal(bundle.firstPageAckMs, null);
    assert.equal(bundle.browser.webSerial, false);
    assert.equal(bundle.releaseSource, "unknown");
  }
  assert.equal(buildDiagnosticBundle({}, { releaseSummary: { offline: true } }).releaseSource, "offline");
  assert.equal(buildDiagnosticBundle({}, { releaseSummary: { rateLimited: true } }).releaseSource, "rate-limited");
  assert.equal(buildDiagnosticBundle({}, { releaseSummary: {} }).releaseSource, "live");
});
