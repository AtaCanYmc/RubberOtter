import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

import { parseEnclosureStl } from "../js/enclosure-model.js";
import { drawEnclosure } from "../js/enclosure-ui.js";

const TRIANGLE = [0, 0, 0, 2, 0, 0, 0, 3, 0];

function makeStl(...triangles) {
  const buffer = new ArrayBuffer(84 + triangles.length * 50);
  const view = new DataView(buffer);
  view.setUint32(80, triangles.length, true);
  for (const [face, vertices] of triangles.entries()) {
    for (const [index, value] of vertices.entries()) {
      view.setFloat32(84 + face * 50 + 12 + index * 4, value, true);
    }
  }
  return buffer;
}

test("published downloads match the canonical assets and report documented bounds", () => {
  for (const [file, expected] of [
    ["otter-top.stl", ["51.1", "26.8", "9.2"]],
    ["ro-bottom.stl", ["45.8", "26.7", "7.8"]],
    ["rubberotter-enclosure.scad", null],
    ["rev1.2-top.step", null],
    ["rev1.2-bottom.step", null],
  ]) {
    const asset = readFileSync(new URL(`../enclosure/${file}`, import.meta.url));
    assert.deepEqual(asset, readFileSync(new URL(`../../hardware/enclosure/${file}`, import.meta.url)));
    if (!expected) continue;

    const { vertices, normals, dimensions } = parseEnclosureStl(new Uint8Array(asset).buffer);
    assert.deepEqual(dimensions.map((size) => size.toFixed(1)), expected);
    assert.equal(vertices.length, normals.length * 3);
    assert.ok(vertices.length > 0);
    assert.ok(vertices.every((coordinate) => Math.abs(coordinate) <= 0.5));
  }
});

test("binary STL rejects invalid sizes and face counts, even with a plausible header", () => {
  const stl = makeStl(TRIANGLE);
  for (const invalid of [
    stl.slice(0, 83),
    stl.slice(0, -1),
    new ArrayBuffer(stl.byteLength + 1),
    makeStl(),
  ]) {
    assert.throws(() => parseEnclosureStl(invalid), /header|face count or length/);
  }

  new DataView(stl).setUint32(80, 0xffffffff, true);
  assert.throws(() => parseEnclosureStl(stl), /face count or length/);
});

test("binary STL rejects nonfinite vertices and ignores degenerate faces", () => {
  const degenerate = Array(9).fill(1000);
  for (const nonfinite of [NaN, Infinity, -Infinity]) {
    assert.throws(() => parseEnclosureStl(makeStl([...TRIANGLE.slice(0, -1), nonfinite])), /vertex/);
  }
  assert.throws(() => parseEnclosureStl(makeStl(degenerate)), /usable faces/);

  const model = parseEnclosureStl(makeStl(degenerate, TRIANGLE));
  assert.deepEqual(model.dimensions, [2, 3, 0]);
  assert.deepEqual(Array.from(model.normals), [0, 0, 1]);
  assert.equal(model.vertices.length, 9);
});

test("projection clears stale frames and uses finite coordinates at extreme view settings", () => {
  const model = parseEnclosureStl(makeStl(TRIANGLE));
  const calls = [];
  const context = {
    canvas: { width: 320, height: 200 },
    clearRect: (...coordinates) => calls.push(["clear", ...coordinates]),
    beginPath: () => calls.push(["begin"]),
    moveTo: (...coordinates) => calls.push(["move", ...coordinates]),
    lineTo: (...coordinates) => calls.push(["line", ...coordinates]),
    closePath: () => calls.push(["close"]),
    stroke: () => calls.push(["stroke"]),
    fill: () => calls.push(["fill"]),
  };
  const options = { yaw: 180, pitch: 90, zoom: 220, palette: Array(16).fill("green") };
  drawEnclosure(context, undefined, options);
  assert.deepEqual(calls.splice(0), [["clear", 0, 0, 320, 200]]);
  drawEnclosure(context, model, options);
  assert.ok(calls.some(([action]) => action === "fill"));
  assert.ok(calls.every(([, ...coordinates]) => coordinates.every(Number.isFinite)));
});
