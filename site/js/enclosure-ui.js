import { assembleEnclosure, parseEnclosureStl } from "./enclosure-model.js";
import { setText } from "./i18n.js";

const MODELS = {
  top: new URL("../enclosure/rev1.2-top.stl", import.meta.url),
  bottom: new URL("../enclosure/rev1.2-bottom.stl", import.meta.url),
  legacyTop: new URL("../enclosure/otter-top.stl", import.meta.url),
  legacyBottom: new URL("../enclosure/ro-bottom.stl", import.meta.url),
};

const PALETTES = {
  light: Array.from({ length: 16 }, (_, i) => `hsl(151 25% ${24 + i * 3}%)`),
  dark: Array.from({ length: 16 }, (_, i) => `hsl(151 30% ${32 + i * 3}%)`),
};

async function fetchModel(url) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 10_000);
  try {
    const response = await fetch(url, { signal: controller.signal });
    if (!response.ok) throw new Error("Model unavailable");
    return parseEnclosureStl(await response.arrayBuffer());
  } finally {
    clearTimeout(timeout);
  }
}

export function drawEnclosure(context, model, { yaw, pitch, zoom, palette }) {
  const { width, height } = context.canvas;
  context.clearRect(0, 0, width, height);
  if (!model) return;

  const azimuth = yaw * Math.PI / 180;
  const elevation = pitch * Math.PI / 180;
  const cy = Math.cos(azimuth);
  const sy = Math.sin(azimuth);
  const cp = Math.cos(elevation);
  const sp = Math.sin(elevation);
  const scale = Math.min(width, height) * zoom / 100;
  const { vertices, normals, lidVertexStart } = model;
  const projected = new Float32Array(vertices.length);
  const faces = [];

  for (let i = 0; i < vertices.length; i += 3) {
    const x = vertices[i];
    const y = vertices[i + 1];
    const z = vertices[i + 2];
    const away = sy * x + cy * y;
    projected[i] = width / 2 + scale * (cy * x - sy * y);
    projected[i + 1] = height / 2 - scale * (sp * away + cp * z);
    projected[i + 2] = cp * away - sp * z;
  }

  for (let i = 0; i < normals.length; i += 3) {
    const nAway = sy * normals[i] + cy * normals[i + 1];
    const depthNormal = cp * nAway - sp * normals[i + 2];
    if (depthNormal >= 0) continue;

    const j = i * 3;
    const depth = projected[j + 2] + projected[j + 5] + projected[j + 8];
    const light = (sp * nAway + cp * normals[i + 2]) * 0.65 - depthNormal * 0.75;
    const shade = Math.round(15 * Math.max(0, Math.min(1, light)));
    faces.push({ j, depth, shade: j < lidVertexStart ? Math.max(0, shade - 2) : shade });
  }

  faces.sort((left, right) => right.depth - left.depth);
  for (const { j, shade } of faces) {
    context.fillStyle = palette[shade];
    context.strokeStyle = palette[shade];
    context.beginPath();
    context.moveTo(projected[j], projected[j + 1]);
    context.lineTo(projected[j + 3], projected[j + 4]);
    context.lineTo(projected[j + 6], projected[j + 7]);
    context.closePath();
    context.stroke();
    context.fill();
  }
}

export function initEnclosureViewer(root) {
  if (!root) return;
  const canvas = root.querySelector("canvas");
  const context = canvas.getContext("2d");
  const loadButton = root.querySelector("[data-load-model]");
  const select = root.querySelector("[data-enclosure-part]");
  const controls = root.querySelector("fieldset");
  const status = root.querySelector("[role=status]");
  const dimensions = root.querySelector("dd");
  const yaw = root.querySelector("[data-yaw]");
  const pitch = root.querySelector("[data-pitch]");
  const zoom = root.querySelector("[data-zoom]");

  if (!context) {
    setText(status, "3D preview is unavailable. Use the model downloads below.");
    return;
  }
  loadButton.hidden = false;

  const cache = new Map();
  let mesh;
  let request = 0;
  let frame = 0;
  let drag;

  function redraw() {
    if (frame) return;
    frame = requestAnimationFrame(() => {
      frame = 0;
      const bounds = canvas.getBoundingClientRect();
      const pixels = Math.min(window.devicePixelRatio || 1, 2);
      const width = Math.round(bounds.width * pixels);
      const height = Math.round(bounds.height * pixels);
      if (!width || !height) return;
      if (canvas.width !== width || canvas.height !== height) {
        canvas.width = width;
        canvas.height = height;
      }

      const theme = document.documentElement.dataset.theme;
      drawEnclosure(context, mesh, {
        yaw: yaw.valueAsNumber,
        pitch: pitch.valueAsNumber,
        zoom: zoom.valueAsNumber,
        palette: PALETTES[theme] ?? PALETTES.dark,
      });
    });
  }

  function cachedModel(key) {
    if (!cache.has(key)) {
      const pending = fetchModel(MODELS[key]).catch((error) => {
        cache.delete(key);
        throw error;
      });
      cache.set(key, pending);
    }
    return cache.get(key);
  }

  async function load() {
    const key = select.value;
    if (key !== "assembled" && !Object.hasOwn(MODELS, key)) return;
    const operation = ++request;
    select.disabled = false;
    if (document.activeElement === loadButton) select.focus();
    loadButton.hidden = true;
    controls.disabled = true;
    mesh = undefined;
    dimensions.textContent = "—";
    setText(status, "Loading enclosure model…");
    redraw();

    try {
      const loaded = key === "assembled"
        ? assembleEnclosure(...await Promise.all([cachedModel("bottom"), cachedModel("top")]))
        : await cachedModel(key);
      if (operation !== request) return;
      mesh = loaded;
      controls.disabled = false;
      setText(dimensions, "{length} × {width} × {height} mm", {
        length: loaded.dimensions[0].toFixed(1),
        width: loaded.dimensions[1].toFixed(1),
        height: loaded.dimensions[2].toFixed(1),
      });
      setText(status, "Model ready.");
      redraw();
    } catch {
      if (operation !== request) return;
      setText(status, "Could not load the enclosure. Retry or use the model downloads below.");
      setText(loadButton, "Retry 3D preview");
      loadButton.hidden = false;
    }
  }

  loadButton.addEventListener("click", load);
  select.addEventListener("change", load);
  controls.addEventListener("input", redraw);
  controls.querySelector("button").addEventListener("click", () => {
    for (const control of [yaw, pitch, zoom]) control.value = control.defaultValue;
    redraw();
  });

  canvas.addEventListener("pointerdown", (event) => {
    if (!mesh || drag || event.button !== 0) return;
    canvas.setPointerCapture(event.pointerId);
    drag = { id: event.pointerId, x: event.clientX, y: event.clientY };
  });
  canvas.addEventListener("pointermove", (event) => {
    if (!mesh || drag?.id !== event.pointerId) return;
    const angle = yaw.valueAsNumber + Math.round((event.clientX - drag.x) * 0.7);
    yaw.value = ((angle + 180) % 360 + 360) % 360 - 180;
    pitch.value = Math.max(-90, Math.min(90, pitch.valueAsNumber + Math.round((event.clientY - drag.y) * 0.7)));
    drag.x = event.clientX;
    drag.y = event.clientY;
    redraw();
  });
  canvas.addEventListener("lostpointercapture", (event) => {
    if (drag?.id === event.pointerId) drag = undefined;
  });

  new ResizeObserver(redraw).observe(canvas);
  new MutationObserver(redraw).observe(document.documentElement, {
    attributes: true,
    attributeFilter: ["data-theme"],
  });
}
