// Binary STL has an 80-byte header, a face count, then 50 bytes per face.
const HEADER_SIZE = 84;
const FACE_SIZE = 50;
const MAX_FACES = 20_000;

export function parseEnclosureStl(buffer) {
  const view = new DataView(buffer);
  if (view.byteLength < HEADER_SIZE) throw new Error("Invalid STL header");

  const count = view.getUint32(80, true);
  if (count === 0 || count > MAX_FACES || view.byteLength !== HEADER_SIZE + count * FACE_SIZE) {
    throw new Error("Invalid STL face count or length");
  }

  const low = [Infinity, Infinity, Infinity];
  const high = [-Infinity, -Infinity, -Infinity];
  const vertices = new Float32Array(count * 9);
  const normals = new Float32Array(count * 3);
  let faces = 0;

  for (let face = 0; face < count; face += 1) {
    const offset = HEADER_SIZE + face * FACE_SIZE + 12; // Ignore stored normals.
    const start = faces * 9;
    for (let i = 0; i < 9; i += 1) {
      const value = view.getFloat32(offset + i * 4, true);
      if (!Number.isFinite(value)) throw new Error("Invalid STL vertex");
      vertices[start + i] = value;
    }

    const [ax, ay, az, bx, by, bz, cx, cy, cz] = vertices.subarray(start, start + 9);
    const ux = bx - ax;
    const uy = by - ay;
    const uz = bz - az;
    const vx = cx - ax;
    const vy = cy - ay;
    const vz = cz - az;
    const nx = uy * vz - uz * vy;
    const ny = uz * vx - ux * vz;
    const nz = ux * vy - uy * vx;
    const length = Math.hypot(nx, ny, nz);
    if (length === 0) continue;

    normals.set([nx / length, ny / length, nz / length], faces * 3);
    for (let i = 0; i < 9; i += 1) {
      const axis = i % 3;
      low[axis] = Math.min(low[axis], vertices[start + i]);
      high[axis] = Math.max(high[axis], vertices[start + i]);
    }
    faces += 1;
  }

  if (faces === 0) throw new Error("STL contains no usable faces");

  const dimensions = high.map((limit, axis) => limit - low[axis]);
  const center = low.map((limit, axis) => limit + dimensions[axis] / 2);
  const diameter = Math.hypot(...dimensions);
  const mesh = vertices.subarray(0, faces * 9);
  for (let i = 0; i < mesh.length; i += 1) {
    mesh[i] = (mesh[i] - center[i % 3]) / diameter;
  }

  return { vertices: mesh, normals: normals.subarray(0, faces * 3), dimensions };
}

export function assembleEnclosure(base, lid) {
  const height = base.dimensions[2] + lid.dimensions[2];
  const dimensions = [
    Math.max(base.dimensions[0], lid.dimensions[0]),
    Math.max(base.dimensions[1], lid.dimensions[1]),
    height,
  ];
  const diameter = Math.hypot(...dimensions);
  const vertices = new Float32Array(base.vertices.length + lid.vertices.length);
  const normals = new Float32Array(base.normals.length + lid.normals.length);
  const lidVertexStart = base.vertices.length;
  for (const [model, start, normalStart, z] of [
    [base, 0, 0, -lid.dimensions[2] / 2],
    [lid, lidVertexStart, base.normals.length, base.dimensions[2] / 2],
  ]) {
    const scale = Math.hypot(...model.dimensions) / diameter;
    for (let i = 0; i < model.vertices.length; i += 3) {
      vertices[start + i] = model.vertices[i] * scale;
      vertices[start + i + 1] = model.vertices[i + 1] * scale;
      vertices[start + i + 2] = model.vertices[i + 2] * scale + z / diameter;
    }
    normals.set(model.normals, normalStart);
  }
  return { vertices, normals, dimensions, lidVertexStart };
}
