import assert from "node:assert/strict";
import crypto from "node:crypto";
import test from "node:test";

import { initClickToLoadVideo } from "../js/accessibility.js";
import { collectBrowserCapabilities, detectOS, initSetupWizard } from "../js/diagnostics-ui.js";
import { initFlasher } from "../js/flasher-ui.js";
import { fetchLatestRelease, verifyReleaseFirmware } from "../js/release-service.js";
import { LEARNING_LABS, SIM_PRESETS } from "../js/simulator-ui.js";
import {
  ATMEGA32U4_MAX_FLASH,
  avr109Flash,
  checkBoardCompatibility,
  parseIntelHex,
  parseSha256Sums,
  selectReleaseHexAsset,
} from "../js/verification.js";

const VALID_HEX = ":0400000001020304F2\n:00000001FF\n";
const VALID_HEX_BYTES = new TextEncoder().encode(VALID_HEX);
const VALID_HEX_SHA256 = crypto.createHash("sha256").update(VALID_HEX_BYTES).digest("hex");

function makeMockDom() {
  const listeners = new Map();
  const elements = new Map();
  const makeEl = (id, dataset = {}) => ({
    id,
    dataset,
    textContent: "",
    innerHTML: "",
    value: "",
    disabled: false,
    hidden: false,
    style: {},
    attrs: {},
    children: [],
    setAttribute(k, v) { this.attrs[k] = String(v); },
    getAttribute(k) { return this.attrs[k]; },
    addEventListener(evt, fn) {
      if (!listeners.has(id)) listeners.set(id, {});
      listeners.get(id)[evt] = fn;
    },
    appendChild(child) { this.children.push(child); },
    scrollTop: 0,
    scrollHeight: 0,
  });
  const getElementById = (id) => {
    if (!elements.has(id)) elements.set(id, makeEl(id));
    return elements.get(id);
  };
  const createElement = (tag) => makeEl(tag);
  return { doc: { getElementById, createElement }, listeners, getEl: getElementById };
}

test("parseIntelHex validates checksums, EOF record, and ATmega32U4 28672-byte flash limit", () => {
  assert.equal(ATMEGA32U4_MAX_FLASH, 28672);
  const parsed = parseIntelHex(VALID_HEX);
  assert.equal(parsed.length, 128);
  assert.deepEqual(Array.from(parsed.slice(0, 4)), [1, 2, 3, 4]);
  assert.throws(() => parseIntelHex(":0400000001020304F3\n:00000001FF\n"), /checksum mismatch/i);
  assert.throws(() => parseIntelHex(":0400000001020304F2\n"), /missing EOF/i);
  assert.throws(() => parseIntelHex(":01700000AAE5\n:00000001FF\n"), /28672-byte flash limit/i);
});

test("selectReleaseHexAsset picks exact board asset and never falls back to another board", () => {
  const assets = [
    { name: "firmware-leonardo.hex" },
    { name: "firmware-leonardo_hid.hex" },
    { name: "firmware-pro_micro.hex" },
    { name: "firmware-pro_micro_hid.hex" },
    { name: "firmware-pro_micro_hid_esp32.hex" },
  ];
  assert.equal(selectReleaseHexAsset(assets, "pro_micro")?.name, "firmware-pro_micro_hid.hex");
  assert.equal(selectReleaseHexAsset(assets, "leonardo")?.name, "firmware-leonardo_hid.hex");
  assert.equal(selectReleaseHexAsset(assets, "esp32")?.name, "firmware-pro_micro_hid_esp32.hex");
  assert.equal(selectReleaseHexAsset([{ name: "firmware-pro_micro_hid.hex" }], "leonardo"), null);
});

test("parseSha256Sums and checkBoardCompatibility validate checksums and board mismatches", () => {
  const map = parseSha256Sums(`${VALID_HEX_SHA256}  firmware-pro_micro_hid.hex\n`);
  assert.equal(map.get("firmware-pro_micro_hid.hex"), VALID_HEX_SHA256);

  assert.equal(checkBoardCompatibility("firmware-pro_micro_hid.hex", "pro_micro").compatible, true);
  assert.equal(checkBoardCompatibility("firmware-leonardo_hid.hex", "pro_micro").compatible, false);
  assert.equal(checkBoardCompatibility("custom-build.hex", "pro_micro").status, "unverified");
});

test("release-service handles caching, GitHub API rate-limit (403), and offline fallback", async () => {
  const store = new Map();
  const storage = {
    getItem: (k) => (store.has(k) ? store.get(k) : null),
    setItem: (k, v) => store.set(k, v),
  };

  // Live fetch populates cache
  const live = await fetchLatestRelease({
    fetchImpl: async () => ({
      ok: true,
      json: async () => ({
        tag_name: "rubber-otter-v1.6.0",
        published_at: "2026-12-13T17:08:49Z",
        assets: [
          { name: "firmware-pro_micro_hid.hex" },
          { name: "SHA256SUMS-firmware.txt" },
          { name: "SHA256SUMS-firmware.txt.sigstore.json" },
          { name: "rubberotter-sbom.spdx.json" },
        ],
      }),
    }),
    storage,
    now: 1000,
  });
  assert.equal(live.tagName, "rubber-otter-v1.6.0");
  assert.equal(live.hasSigstore, true);
  assert.equal(live.hasSbom, true);

  // Rate-limited (403) falls back to cached release cleanly
  const rateLimited = await fetchLatestRelease({
    fetchImpl: async () => ({ ok: false, status: 403, headers: new Map([["x-ratelimit-remaining", "0"]]) }),
    storage,
    now: 99999999,
  });
  assert.equal(rateLimited.rateLimited, true);
  assert.equal(rateLimited.fromCache, true);
  assert.equal(rateLimited.tagName, "rubber-otter-v1.6.0");

  // Offline without cache returns clean degraded object
  const offline = await fetchLatestRelease({
    fetchImpl: async () => { throw new Error("network down"); },
    storage: null,
  });
  assert.equal(offline.offline, true);
});

test("verifyReleaseFirmware passes on matching SHA-256 and blocks tampered or unverified images", async () => {
  const release = {
    tagName: "rubber-otter-v1.6.0",
    hasSigstore: true,
    hasSbom: true,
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
    ],
  };

  const ok = await verifyReleaseFirmware({
    boardKey: "pro_micro",
    release,
    fetchImpl: async (url) =>
      url.endsWith(".hex")
        ? { ok: true, arrayBuffer: async () => VALID_HEX_BYTES.buffer.slice(0) }
        : { ok: true, text: async () => `${VALID_HEX_SHA256}  firmware-pro_micro_hid.hex\n` },
  });
  assert.equal(ok.meta.checksumVerified, true);
  assert.equal(ok.meta.sigstorePresent, true);

  // Tampered digest must reject
  const tamperedRelease = {
    ...release,
    assets: [{ ...release.assets[0], digest: "sha256:" + "0".repeat(64) }],
  };
  await assert.rejects(
    () =>
      verifyReleaseFirmware({
        boardKey: "pro_micro",
        release: tamperedRelease,
        fetchImpl: async () => ({ ok: true, arrayBuffer: async () => VALID_HEX_BYTES.buffer.slice(0) }),
      }),
    /SHA-256 mismatch/i
  );

  // Missing checksum metadata must fail closed
  const noHashRelease = {
    ...release,
    assets: [{ name: "firmware-pro_micro_hid.hex", browser_download_url: "https://example.test/a.hex" }],
  };
  await assert.rejects(
    () =>
      verifyReleaseFirmware({
        boardKey: "pro_micro",
        release: noHashRelease,
        fetchImpl: async () => ({ ok: true, arrayBuffer: async () => VALID_HEX_BYTES.buffer.slice(0) }),
      }),
    /No SHA-256 checksum metadata/i
  );
});

test("flasher-ui blocks board mismatch on local upload and re-enables on matching board switch", async () => {
  const { doc, listeners, getEl } = makeMockDom();
  let selectedBoard = "pro_micro";
  const mockPort = { open: async () => {}, close: async () => {}, writable: {} };
  const nav = { serial: { requestPort: async () => mockPort, getPorts: async () => [] } };

  const flasher = initFlasher({
    doc,
    nav,
    getSelectedBoard: () => selectedBoard,
    getSelectedBaud: () => 57600,
  });

  await listeners.get("connectBtn").click();
  await listeners.get("firmwareFile").change({
    target: {
      files: [{ name: "firmware-leonardo_hid.hex", arrayBuffer: async () => VALID_HEX_BYTES.buffer.slice(0) }],
    },
  });
  assert.equal(getEl("verifyPanel").getAttribute("data-state"), "error");
  assert.equal(getEl("flashBtn").disabled, true);

  selectedBoard = "leonardo";
  flasher.onBoardChanged("leonardo");
  assert.equal(getEl("verifyPanel").getAttribute("data-state"), "warn");
  assert.equal(getEl("flashBtn").disabled, false);
});

test("avr109Flash validates 0x0d ACKs and rejects 0x3f NACK responses", async () => {
  const makeMockPort = (responses) => {
    let idx = 0;
    return {
      writable: { getWriter: () => ({ write: async () => {}, releaseLock: () => {} }) },
      readable: {
        getReader: () => ({
          read: async () => ({ value: new Uint8Array(responses[idx++] || [0x0d]), done: false }),
          releaseLock: () => {},
        }),
      },
    };
  };
  const bin = new Uint8Array(128).fill(0xff);
  const res = await avr109Flash(makeMockPort([[0x43, 0x41, 0x54], [0x0d], [0x0d], [0x0d]]), bin, () => {});
  assert.equal(res.bytesWritten, 128);

  await assert.rejects(
    () => avr109Flash(makeMockPort([[0x43, 0x41, 0x54], [0x0d], [0x3f]]), bin, () => {}),
    /AVR109 bootloader rejected/i
  );
});

test("diagnostics-ui detects OS, browser capabilities, and updates Guided Setup Wizard", () => {
  assert.equal(detectOS("Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0)").name, "macOS");
  assert.equal(detectOS("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0)").supported, false);

  const caps = collectBrowserCapabilities({
    navigatorObj: { userAgent: "Mozilla/5.0 (X11; Linux x86_64)", serial: {}, clipboard: { writeText: async () => {} } },
    windowObj: { isSecureContext: true },
    cryptoObj: globalThis.crypto,
  });
  assert.equal(caps.ready, true);

  const { doc, getEl } = makeMockDom();
  const wiz = initSetupWizard({
    doc,
    capabilities: caps,
    getSelectedBoard: () => "pro_micro",
    onSelectBoard: () => {},
  });
  assert.equal(getEl("wizReadiness").getAttribute("data-ready"), "true");
  wiz.syncBoard("leonardo");
  assert.ok(getEl("wizBoardStatus").textContent.includes("firmware-leonardo_hid.hex"));
});

test("simulator-ui uses canonical macro define syntax and click-to-load YouTube facade loads on click", () => {
  assert.ok(SIM_PRESETS.haptic.script.includes("macro define m0"));
  assert.ok(LEARNING_LABS.length >= 4);

  const { doc, listeners, getEl } = makeMockDom();
  getEl("ytFacadeBtn").dataset.videoId = "ODv8zLot6Ss";
  initClickToLoadVideo({ doc });
  assert.equal(getEl("ytFacade").children.length, 0);
  listeners.get("ytFacadeBtn").click();
  assert.equal(getEl("ytFacade").children.length, 1);
  assert.ok(getEl("ytFacade").children[0].getAttribute("src").includes("youtube-nocookie.com/embed/ODv8zLot6Ss"));
});
