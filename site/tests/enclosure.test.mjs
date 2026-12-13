import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

import { assembleEnclosure, parseEnclosureStl } from "../js/enclosure-model.js";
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
    ["rev1.2-top.stl", ["58.0", "28.0", "8.3"]],
    ["rev1.2-top-print.stl", ["58.0", "28.0", "8.3"]],
    ["rev1.2-bottom.stl", ["58.0", "28.0", "9.7"]],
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

test("assembled view stacks the two centered shells at the unchanged split plane", () => {
  function load(file) {
    const bytes = readFileSync(new URL(`../enclosure/${file}`, import.meta.url));
    return parseEnclosureStl(new Uint8Array(bytes).buffer);
  }
  const base = load("rev1.2-bottom.stl");
  const lid = load("rev1.2-top.stl");
  const model = assembleEnclosure(base, lid);
  assert.deepEqual(model.dimensions.map((value) => value.toFixed(2)), ["58.00", "28.00", "18.00"]);
  assert.equal(model.lidVertexStart, base.vertices.length);
  assert.equal(model.vertices.length, base.vertices.length + lid.vertices.length);
  const z = model.vertices.filter((_, i) => i % 3 === 2);
  const seam = (base.dimensions[2] - lid.dimensions[2]) / 2 / Math.hypot(...model.dimensions);
  const baseFaces = z.slice(0, model.lidVertexStart / 3);
  const lidFaces = z.slice(model.lidVertexStart / 3);
  assert.ok(Math.abs(Math.max(...baseFaces) - seam) < 1e-7);
  assert.ok(Math.abs(Math.min(...lidFaces) - seam) < 1e-7);
});

test("the lid print download puts the exterior roof on the bed", () => {
  function bedArea(file) {
    const bytes = readFileSync(new URL(`../enclosure/${file}`, import.meta.url));
    const faces = bytes.readUInt32LE(80);
    let area = 0;
    for (let face = 0; face < faces; face += 1) {
      const offset = 96 + face * 50;
      const [ax, ay, az, bx, by, bz, cx, cy, cz] =
        Array.from({ length: 9 }, (_, i) => bytes.readFloatLE(offset + i * 4));
      if (Math.max(Math.abs(az), Math.abs(bz), Math.abs(cz)) < 1e-5) {
        area += Math.abs((bx - ax) * (cy - ay) - (by - ay) * (cx - ax)) / 2;
      }
    }
    return area;
  }
  assert.ok(Math.abs(bedArea("rev1.2-top.stl") - 323.49) < 0.5);
  assert.ok(bedArea("rev1.2-top-print.stl") > 1400);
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

function renderContext(width, height) {
  return {
    canvas: { width, height },
    clearRect() { this.pixels = null; },
    createImageData(w, h) { return { width: w, height: h, data: new Uint8ClampedArray(w * h * 4) }; },
    putImageData(image) { this.pixels = image.data.slice(); },
  };
}

test("projection draws at extreme view settings and clears stale frames", () => {
  const model = parseEnclosureStl(makeStl(TRIANGLE));
  const context = renderContext(320, 200);
  const options = { yaw: 180, pitch: 90, zoom: 220, palette: Array(16).fill([60, 160, 100]) };
  drawEnclosure(context, model, options);
  assert.ok(context.pixels.some((value, i) => i % 4 === 3 && value === 255));
  drawEnclosure(context, undefined, options);
  assert.equal(context.pixels, null);
});

test("near faces occlude distant faces regardless of triangle order", () => {
  const far = [-0.4, 0, -0.4, 0.4, 0, -0.4, 0, 0, 0.4];
  const near = far.map((coordinate, index) => index % 3 === 1 ? -0.4 : coordinate);
  const normalFar = [0, -1, 0];
  const normalNear = [0, -0.2, -0.98];
  const options = { yaw: 0, pitch: 0, zoom: 100, palette: Array.from({ length: 16 }, (_, i) => [i, 0, 0]) };
  const context = renderContext(40, 40);
  const draw = (vertices, normals) => {
    drawEnclosure(context, { vertices: Float32Array.from(vertices), normals: Float32Array.from(normals) }, options);
    return context.pixels;
  };
  const expected = draw(near, normalNear);
  assert.notDeepEqual(draw(far, normalFar), expected);
  assert.deepEqual(draw([...far, ...near], [...normalFar, ...normalNear]), expected);
  assert.deepEqual(draw([...near, ...far], [...normalNear, ...normalFar]), expected);
});
