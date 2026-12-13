import assert from "node:assert/strict";
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import vm from "node:vm";

const SITE_DIR = path.resolve(import.meta.dirname, "..");
const INDEX_HTML = fs.readFileSync(path.join(SITE_DIR, "index.html"), "utf8");
const APP_JS = fs.readFileSync(path.join(SITE_DIR, "app.js"), "utf8");

const VALID_HEX = ":0400000001020304F2\n:00000001FF\n";
const VALID_HEX_BYTES = new TextEncoder().encode(VALID_HEX);
const VALID_HEX_SHA256 = crypto.createHash("sha256").update(VALID_HEX_BYTES).digest("hex");

function createBrowserSandbox({ fetchImpl, serialPort } = {}) {
  const listeners = new Map();
  const makeEl = (id, dataset = {}) => ({
    id,
    dataset,
    textContent: "",
    innerHTML: "",
    value: "",
    disabled: false,
    hidden: false,
    style: {},
    classList: {
      _set: new Set(),
      toggle(cls, force) {
        if (force) this._set.add(cls);
        else this._set.delete(cls);
      },
      add(cls) { this._set.add(cls); },
      remove(cls) { this._set.delete(cls); },
      contains(cls) { return this._set.has(cls); },
    },
    attrs: {},
    setAttribute(k, v) { this.attrs[k] = String(v); },
    getAttribute(k) { return this.attrs[k]; },
    addEventListener(evt, fn) {
      if (!listeners.has(id)) listeners.set(id, {});
      listeners.get(id)[evt] = fn;
    },
    appendChild() {},
    closest() { return null; },
    querySelector() { return null; },
    querySelectorAll() { return []; },
    getBoundingClientRect() { return { left: 0, top: 0, width: 100, height: 100 }; },
    scrollTop: 0,
    scrollHeight: 0,
  });

  const elements = new Map();
  const getEl = (id) => {
    if (!elements.has(id)) elements.set(id, makeEl(id));
    return elements.get(id);
  };

  const proMicroBtn = makeEl("btnProMicro", {
    board: "pro_micro",
    baud: "57600",
    spec: "ATmega32U4 5V/16MHz Pro Micro",
  });
  const leonardoBtn = makeEl("btnLeonardo", {
    board: "leonardo",
    baud: "57600",
    spec: "ATmega32U4 5V/16MHz Leonardo",
  });
  const esp32Btn = makeEl("btnEsp32", {
    board: "esp32",
    baud: "57600",
    spec: "ATmega32U4 Pro Micro + ESP32 Bridge (57600 Caterina · 115200 UART)",
  });

  const defaultFetch = async () => ({
    ok: true,
    json: async () => ({ tag_name: "rubber-otter-v1.6.0", published_at: "2026-12-13T00:00:00Z", assets: [] }),
  });

  const sandbox = {
    console,
    setTimeout,
    clearTimeout,
    URL,
    Blob,
    TextEncoder,
    TextDecoder,
    Uint8Array,
    Date,
    Math,
    Map,
    Set,
    crypto: globalThis.crypto,
    performance: globalThis.performance,
    navigator: {
      serial: {
        requestPort: async () => serialPort || { open: async () => {}, close: async () => {}, writable: {} },
        getPorts: async () => [],
      },
      clipboard: { writeText: async () => {} },
    },
    fetch: fetchImpl || defaultFetch,
    window: {
      matchMedia: () => ({ matches: false }),
      addEventListener() {},
    },
    document: {
      getElementById: getEl,
      querySelector: () => makeEl("q"),
      querySelectorAll: (sel) => (sel === ".board-btn" ? [proMicroBtn, leonardoBtn, esp32Btn] : []),
      createElement: () => makeEl("created"),
      addEventListener() {},
    },
  };
  sandbox.globalThis = sandbox;
  vm.runInNewContext(APP_JS, sandbox, { filename: "site/app.js" });

  return {
    sandbox,
    listeners,
    getEl,
    buttons: { proMicroBtn, leonardoBtn, esp32Btn },
    api: sandbox.__rubberOtterFlasher,
  };
}

test("site/index.html contains required flasher controls, verification panel, and release marker", () => {
  for (const id of [
    'id="releaseTag"',
    'id="boardSelector"',
    'id="boardSpec"',
    'id="baudReadout"',
    'id="pcbCard"',
    'id="verifyPanel"',
    'id="verifyStatus"',
    'id="verifySha256"',
    'id="verifyBoard"',
    'id="verifySignature"',
    "x-release-please-version",
  ]) {
    assert.ok(INDEX_HTML.includes(id), `Missing required marker ${id} in site/index.html`);
  }
  assert.ok(INDEX_HTML.includes('aria-label="Primary"'), "Missing primary nav aria-label");
  assert.ok(INDEX_HTML.includes("aria-pressed="), "Missing aria-pressed on board selector buttons");
  assert.ok(INDEX_HTML.includes('data-board="esp32" data-baud="57600"'), "ESP32 bridge target must use 57600 Caterina baud");
  assert.ok(!INDEX_HTML.includes("RubberOtter-pro_micro.hex"), "Stale release filename should be replaced");
});

test("site/app.js parses cleanly with zero syntax errors and uses canonical macro define syntax", () => {
  assert.doesNotThrow(() => new vm.Script(APP_JS, { filename: "site/app.js" }));
  assert.ok(APP_JS.includes("macro define m0"), "Simulator preset should use canonical macro define syntax");
});

test("site/app.js initializes cleanly in a mocked browser DOM and handles board selection", () => {
  const { listeners, getEl, buttons } = createBrowserSandbox();
  const clickHandler = listeners.get("boardSelector")?.click;
  assert.equal(typeof clickHandler, "function", "boardSelector click handler should be registered");
  clickHandler({ target: { closest: () => buttons.leonardoBtn } });

  assert.equal(getEl("boardSpec").textContent, "ATmega32U4 5V/16MHz Leonardo");
  assert.equal(getEl("baudReadout").textContent, "57600 BAUD");
  assert.equal(buttons.leonardoBtn.getAttribute("aria-pressed"), "true");
  assert.equal(buttons.proMicroBtn.getAttribute("aria-pressed"), "false");
});

test("parseIntelHex validates checksums, EOF record, and ATmega32U4 28672-byte flash limit", () => {
  const { api } = createBrowserSandbox();
  const parsed = api.parseIntelHex(VALID_HEX);
  assert.equal(parsed.length, 128);
  assert.deepEqual(Array.from(parsed.slice(0, 4)), [1, 2, 3, 4]);

  // Bad checksum (last byte changed from F2 -> F3)
  assert.throws(() => api.parseIntelHex(":0400000001020304F3\n:00000001FF\n"), /checksum mismatch/i);

  // Missing EOF record
  assert.throws(() => api.parseIntelHex(":0400000001020304F2\n"), /missing EOF/i);

  // Exceeds ATmega32U4 28672-byte flash limit (address 0x7000 = 28672 + 1 byte)
  // Record: len=01, addr=7000, type=00, data=AA -> sum = 01+70+00+00+AA = 0x11B -> checksum = 0xE5
  assert.throws(() => api.parseIntelHex(":01700000AAE5\n:00000001FF\n"), /28672-byte flash limit/i);
});

test("selectReleaseHexAsset picks exact board asset and never falls back to another board", () => {
  const { api } = createBrowserSandbox();
  const assets = [
    { name: "firmware-leonardo.hex" },
    { name: "firmware-leonardo_hid.hex" },
    { name: "firmware-pro_micro.hex" },
    { name: "firmware-pro_micro_hid.hex" },
    { name: "firmware-pro_micro_hid_esp32.hex" },
  ];
  assert.equal(api.selectReleaseHexAsset(assets, "pro_micro")?.name, "firmware-pro_micro_hid.hex");
  assert.equal(api.selectReleaseHexAsset(assets, "leonardo")?.name, "firmware-leonardo_hid.hex");
  assert.equal(api.selectReleaseHexAsset(assets, "esp32")?.name, "firmware-pro_micro_hid_esp32.hex");

  // Missing Leonardo asset must return null, NOT fall back to Pro Micro
  const onlyProMicro = [{ name: "firmware-pro_micro_hid.hex" }];
  assert.equal(api.selectReleaseHexAsset(onlyProMicro, "leonardo"), null);
});

test("release fetch verifies SHA-256 + Cosign bundle and blocks tampered or unverified images", async () => {
  // 1. Happy path: valid SHA-256 + Cosign bundle present
  const okFetch = async (url) => {
    if (url.includes("/releases/latest")) {
      return {
        ok: true,
        json: async () => ({
          tag_name: "rubber-otter-v1.6.0",
          published_at: "2026-12-13T00:00:00Z",
          assets: [
            {
              name: "firmware-pro_micro_hid.hex",
              browser_download_url: "https://example.test/firmware-pro_micro_hid.hex",
              digest: `sha256:${VALID_HEX_SHA256}`,
            },
            {
              name: "SHA256SUMS-firmware.txt",
              browser_download_url: "https://example.test/SHA256SUMS-firmware.txt",
            },
            { name: "SHA256SUMS-firmware.txt.sigstore.json" },
          ],
        }),
      };
    }
    if (url.endsWith("firmware-pro_micro_hid.hex")) {
      return { ok: true, arrayBuffer: async () => VALID_HEX_BYTES.buffer.slice(0) };
    }
    if (url.endsWith("SHA256SUMS-firmware.txt")) {
      return { ok: true, text: async () => `${VALID_HEX_SHA256}  firmware-pro_micro_hid.hex\n` };
    }
    return { ok: false, status: 404 };
  };

  const okCtx = createBrowserSandbox({ fetchImpl: okFetch });
  await okCtx.listeners.get("connectBtn").click();
  await okCtx.listeners.get("fetchReleaseBtn").click();
  assert.equal(okCtx.getEl("verifyPanel").getAttribute("data-state"), "verified");
  assert.equal(okCtx.getEl("flashBtn").disabled, false);
  assert.ok(okCtx.getEl("verifySignature").textContent.includes("Sigstore bundle present"));

  // 2. Tampered .hex (SHA-256 mismatch) -> blocked
  const tamperedFetch = async (url) => {
    if (url.includes("/releases/latest")) {
      return {
        ok: true,
        json: async () => ({
          tag_name: "rubber-otter-v1.6.0",
          published_at: "2026-12-13T00:00:00Z",
          assets: [
            {
              name: "firmware-pro_micro_hid.hex",
              browser_download_url: "https://example.test/firmware-pro_micro_hid.hex",
              digest: "sha256:" + "0".repeat(64),
            },
          ],
        }),
      };
    }
    return { ok: true, arrayBuffer: async () => VALID_HEX_BYTES.buffer.slice(0) };
  };

  const badCtx = createBrowserSandbox({ fetchImpl: tamperedFetch });
  await badCtx.listeners.get("connectBtn").click();
  await badCtx.listeners.get("fetchReleaseBtn").click();
  assert.equal(badCtx.getEl("verifyPanel").getAttribute("data-state"), "error");
  assert.equal(badCtx.getEl("flashBtn").disabled, true);

  // 3. Missing checksum metadata -> fail-closed blocked
  const noHashFetch = async (url) => {
    if (url.includes("/releases/latest")) {
      return {
        ok: true,
        json: async () => ({
          tag_name: "rubber-otter-v1.6.0",
          published_at: "2026-12-13T00:00:00Z",
          assets: [
            {
              name: "firmware-pro_micro_hid.hex",
              browser_download_url: "https://example.test/firmware-pro_micro_hid.hex",
            },
          ],
        }),
      };
    }
    return { ok: true, arrayBuffer: async () => VALID_HEX_BYTES.buffer.slice(0) };
  };

  const noHashCtx = createBrowserSandbox({ fetchImpl: noHashFetch });
  await noHashCtx.listeners.get("connectBtn").click();
  await noHashCtx.listeners.get("fetchReleaseBtn").click();
  assert.equal(noHashCtx.getEl("verifyPanel").getAttribute("data-state"), "error");
  assert.equal(noHashCtx.getEl("flashBtn").disabled, true);
});

test("board mismatch blocks flashing on local upload and re-evaluates on board switch", async () => {
  const ctx = createBrowserSandbox();
  await ctx.listeners.get("connectBtn").click();

  // Load a Leonardo image while PRO_MICRO is selected -> blocked
  await ctx.listeners.get("firmwareFile").change({
    target: {
      files: [
        {
          name: "firmware-leonardo_hid.hex",
          arrayBuffer: async () => VALID_HEX_BYTES.buffer.slice(0),
        },
      ],
    },
  });
  assert.equal(ctx.getEl("verifyPanel").getAttribute("data-state"), "error");
  assert.equal(ctx.getEl("flashBtn").disabled, true);

  // Switch selected board to LEONARDO -> compatible again (local warn state, flash enabled)
  ctx.listeners.get("boardSelector").click({ target: { closest: () => ctx.buttons.leonardoBtn } });
  assert.equal(ctx.getEl("verifyPanel").getAttribute("data-state"), "warn");
  assert.equal(ctx.getEl("flashBtn").disabled, false);
});

test("avr109Flash validates 0x0d ACKs and rejects 0x3f NACK responses", async () => {
  const { api } = createBrowserSandbox();
  const makeMockPort = (responses) => {
    let idx = 0;
    return {
      writable: {
        getWriter: () => ({
          write: async () => {},
          releaseLock: () => {},
        }),
      },
      readable: {
        getReader: () => ({
          read: async () => ({ value: new Uint8Array(responses[idx++] || [0x0d]), done: false }),
          releaseLock: () => {},
        }),
      },
    };
  };

  const bin = new Uint8Array(128).fill(0xff);
  const okPort = makeMockPort([[0x43, 0x41, 0x54], [0x0d], [0x0d], [0x0d]]);
  let lastPct = 0;
  await api.avr109Flash(okPort, bin, (pct) => { lastPct = pct; });
  assert.equal(lastPct, 100);

  const badPort = makeMockPort([[0x43, 0x41, 0x54], [0x0d], [0x3f]]);
  await assert.rejects(() => api.avr109Flash(badPort, bin, () => {}), /AVR109 bootloader rejected/i);
});
