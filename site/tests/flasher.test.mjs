import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import vm from "node:vm";

const SITE_DIR = path.resolve(import.meta.dirname, "..");
const INDEX_HTML = fs.readFileSync(path.join(SITE_DIR, "index.html"), "utf8");
const APP_JS = fs.readFileSync(path.join(SITE_DIR, "app.js"), "utf8");

test("site/index.html contains required flasher controls, accessibility attrs, and release marker", () => {
  for (const id of [
    'id="releaseTag"',
    'id="boardSelector"',
    'id="boardSpec"',
    'id="baudReadout"',
    'id="pcbCard"',
    "x-release-please-version",
  ]) {
    assert.ok(INDEX_HTML.includes(id), `Missing required marker ${id} in site/index.html`);
  }
  assert.ok(INDEX_HTML.includes('aria-label="Primary"'), "Missing primary nav aria-label");
  assert.ok(INDEX_HTML.includes("aria-pressed="), "Missing aria-pressed on board selector buttons");
});

test("site/app.js parses cleanly with zero syntax errors", () => {
  assert.doesNotThrow(() => new vm.Script(APP_JS, { filename: "site/app.js" }));
});

test("site/app.js initializes cleanly in a mocked browser DOM and handles board selection", () => {
  const listeners = new Map();
  const makeEl = (id, dataset = {}) => {
    const el = {
      id,
      dataset,
      textContent: "",
      innerHTML: "",
      value: "",
      disabled: false,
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
    };
    return el;
  };

  const elements = new Map();
  const getEl = (id) => {
    if (!elements.has(id)) elements.set(id, makeEl(id));
    return elements.get(id);
  };

  const leonardoBtn = makeEl("btnLeonardo", {
    board: "leonardo",
    baud: "57600",
    spec: "ATmega32U4 5V/16MHz Leonardo",
  });
  const proMicroBtn = makeEl("btnProMicro", {
    board: "pro_micro",
    baud: "57600",
    spec: "ATmega32U4 5V/16MHz Pro Micro",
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
    navigator: { serial: { requestPort: async () => ({}) }, clipboard: { writeText: async () => {} } },
    fetch: async () => ({
      ok: true,
      json: async () => ({ tag_name: "v1.5.0", published_at: "2026-12-13T00:00:00Z", assets: [] }),
    }),
    window: {
      matchMedia: () => ({ matches: false }),
      addEventListener() {},
    },
    document: {
      getElementById: getEl,
      querySelector: () => makeEl("q"),
      querySelectorAll: (sel) => (sel === ".board-btn" ? [proMicroBtn, leonardoBtn] : []),
      createElement: () => makeEl("created"),
      addEventListener() {},
    },
  };
  sandbox.globalThis = sandbox;

  vm.runInNewContext(APP_JS, sandbox, { filename: "site/app.js" });

  // Simulate clicking Leonardo board button
  const clickHandler = listeners.get("boardSelector")?.click;
  assert.equal(typeof clickHandler, "function", "boardSelector click handler should be registered");
  clickHandler({ target: { closest: () => leonardoBtn } });

  assert.equal(getEl("boardSpec").textContent, "ATmega32U4 5V/16MHz Leonardo");
  assert.equal(getEl("baudReadout").textContent, "57600 BAUD");
  assert.equal(leonardoBtn.getAttribute("aria-pressed"), "true");
  assert.equal(proMicroBtn.getAttribute("aria-pressed"), "false");
});
