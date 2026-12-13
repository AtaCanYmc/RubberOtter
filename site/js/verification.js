/**
 * Firmware image verification, target-board compatibility, Intel HEX parsing,
 * and AVR109 Caterina flashing primitives.
 */

export const ATMEGA32U4_MAX_FLASH = 28672; // 32 KB flash minus 4 KB Caterina bootloader

export const BOARD_TARGETS = {
  pro_micro: {
    label: "PRO MICRO (ATmega32U4)",
    spec: "ATmega32U4 Pro Micro (5V / 16MHz · 57600)",
    primaryAsset: "firmware-pro_micro_hid.hex",
    caterinaBaud: 57600,
    uartBaud: 9600,
    ramBytes: 1877,
    ramPct: 73.3,
    flashBytes: 19228,
    flashPct: 67.1,
    filenameMatches: (name) => /pro_micro/i.test(name) && !/esp32/i.test(name),
  },
  leonardo: {
    label: "LEONARDO (ATmega32U4)",
    spec: "Arduino Leonardo (ATmega32U4 · 57600)",
    primaryAsset: "firmware-leonardo_hid.hex",
    caterinaBaud: 57600,
    uartBaud: 9600,
    ramBytes: 1877,
    ramPct: 73.3,
    flashBytes: 19230,
    flashPct: 67.1,
    filenameMatches: (name) => /leonardo/i.test(name),
  },
  esp32: {
    label: "PRO MICRO + ESP32 BRIDGE (ATmega32U4)",
    spec: "ATmega32U4 Pro Micro + ESP32 Bridge (57600 Caterina · 115200 UART)",
    primaryAsset: "firmware-pro_micro_hid_esp32.hex",
    caterinaBaud: 57600,
    uartBaud: 115200,
    ramBytes: 1935,
    ramPct: 75.6,
    flashBytes: 18794,
    flashPct: 65.5,
    filenameMatches: (name) => /esp32/i.test(name),
  },
};

export function detectBoardFromFilename(name) {
  if (!name || typeof name !== "string") return null;
  if (/esp32/i.test(name)) return "esp32";
  if (/leonardo/i.test(name)) return "leonardo";
  if (/pro_micro/i.test(name)) return "pro_micro";
  return null;
}

export function checkBoardCompatibility(filename, boardKey) {
  const detectedBoard = detectBoardFromFilename(filename);
  const target = BOARD_TARGETS[boardKey];
  if (!target) {
    return {
      compatible: false,
      status: "mismatch",
      detectedBoard,
      message: `UNKNOWN TARGET (${boardKey})`,
    };
  }
  if (detectedBoard === null) {
    return {
      compatible: true,
      status: "unverified",
      detectedBoard: null,
      message: `UNVERIFIED FILENAME (target: ${target.label})`,
    };
  }
  if (detectedBoard !== boardKey) {
    return {
      compatible: false,
      status: "mismatch",
      detectedBoard,
      message: `MISMATCH (${detectedBoard.toUpperCase()} image vs ${boardKey.toUpperCase()} target)`,
    };
  }
  return {
    compatible: true,
    status: "match",
    detectedBoard,
    message: `MATCH (${boardKey.toUpperCase()} -> ${filename})`,
  };
}

export function selectReleaseHexAsset(assets, boardKey) {
  const list = Array.isArray(assets) ? assets : [];
  const target = BOARD_TARGETS[boardKey];
  if (!target) return null;
  return (
    list.find((a) => a && a.name === target.primaryAsset) ||
    list.find(
      (a) => a && typeof a.name === "string" && a.name.endsWith(".hex") && target.filenameMatches(a.name)
    ) ||
    null
  );
}

export function parseSha256Sums(text) {
  const map = new Map();
  if (!text || typeof text !== "string") return map;
  for (const raw of text.split(/\r?\n/)) {
    const line = raw.trim();
    if (!line || line.startsWith("#")) continue;
    const m = line.match(/^([0-9a-fA-F]{64})\s+\*?(.+)$/);
    if (m) {
      map.set(m[2].trim(), m[1].toLowerCase());
    }
  }
  return map;
}

export async function computeSha256Hex(uint8Array, cryptoObj = globalThis.crypto) {
  if (!cryptoObj || !cryptoObj.subtle) {
    throw new Error("Web Crypto SubtleCrypto API unavailable for SHA-256 verification.");
  }
  const digest = await cryptoObj.subtle.digest("SHA-256", uint8Array);
  return Array.from(new Uint8Array(digest))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}

export function parseIntelHex(hexText) {
  if (!hexText || typeof hexText !== "string") {
    throw new Error("Empty Intel HEX input.");
  }
  const chunks = [];
  let maxAddr = 0;
  let extAddr = 0;
  let sawEof = false;
  const lines = hexText.split(/\r?\n/);
  for (let idx = 0; idx < lines.length; idx++) {
    const line = lines[idx].trim();
    if (!line) continue;
    if (!line.startsWith(":")) {
      throw new Error(`Invalid Intel HEX record on line ${idx + 1}.`);
    }
    const hexBody = line.slice(1);
    if (hexBody.length < 10 || hexBody.length % 2 !== 0 || !/^[0-9a-fA-F]+$/.test(hexBody)) {
      throw new Error(`Malformed Intel HEX line ${idx + 1}.`);
    }
    const len = parseInt(hexBody.slice(0, 2), 16);
    const expectedHexLen = (len + 5) * 2;
    if (hexBody.length !== expectedHexLen) {
      throw new Error(`Intel HEX length mismatch on line ${idx + 1}.`);
    }
    let sum = 0;
    for (let i = 0; i < hexBody.length; i += 2) {
      sum = (sum + parseInt(hexBody.slice(i, i + 2), 16)) & 0xff;
    }
    if (sum !== 0) {
      throw new Error(`Intel HEX checksum mismatch on line ${idx + 1}.`);
    }
    const addr = parseInt(hexBody.slice(2, 6), 16);
    const type = parseInt(hexBody.slice(6, 8), 16);
    if (type === 0x00) {
      const fullAddr = extAddr + addr;
      const data = new Uint8Array(len);
      for (let i = 0; i < len; i++) data[i] = parseInt(hexBody.slice(8 + i * 2, 10 + i * 2), 16);
      chunks.push({ addr: fullAddr, data });
      if (fullAddr + len > maxAddr) maxAddr = fullAddr + len;
    } else if (type === 0x01) {
      sawEof = true;
      break;
    } else if (type === 0x02) {
      extAddr = parseInt(hexBody.slice(8, 12), 16) << 4;
    } else if (type === 0x04) {
      extAddr = parseInt(hexBody.slice(8, 12), 16) << 16;
    }
  }
  if (!sawEof) {
    throw new Error("Intel HEX missing EOF (:00000001FF) record.");
  }
  if (maxAddr === 0) {
    throw new Error("Intel HEX contains no flash data records.");
  }
  if (maxAddr > ATMEGA32U4_MAX_FLASH) {
    throw new Error(`Firmware image (${maxAddr} B) exceeds ATmega32U4 ${ATMEGA32U4_MAX_FLASH}-byte flash limit.`);
  }
  const pageSize = 128;
  const total = Math.ceil(maxAddr / pageSize) * pageSize;
  const bin = new Uint8Array(total).fill(0xff);
  for (const c of chunks) bin.set(c.data, c.addr);
  return bin;
}

export async function avr109Flash(serialPort, bin, onProgress, onLog = () => {}) {
  const writer = serialPort.writable.getWriter();
  const reader = serialPort.readable ? serialPort.readable.getReader() : null;
  let firstPageAckMs = null;

  const readAck = async (stepName) => {
    if (!reader) return;
    const { value } = await reader.read();
    const ack = value && value.length ? value[0] : null;
    if (ack !== 0x0d) {
      const hex = ack === null ? "EOF" : `0x${ack.toString(16).padStart(2, "0")}`;
      throw new Error(`AVR109 bootloader rejected ${stepName} (expected 0x0d, got ${hex}).`);
    }
  };

  try {
    await writer.write(new Uint8Array([0x53])); // 'S' software ID
    if (reader) {
      const { value } = await reader.read();
      if (value && value.length) {
        const id = new TextDecoder().decode(value).replace(/[^\x20-\x7e]/g, "").trim();
        if (id) onLog("INFO", `AVR109 bootloader ID: ${id}`);
      }
    }
    await writer.write(new Uint8Array([0x41, 0x00, 0x00])); // 'A' address 0x0000
    await readAck("set-address");
    const pageSize = 128;
    for (let offset = 0; offset < bin.length; offset += pageSize) {
      const page = bin.slice(offset, offset + pageSize);
      const cmd = new Uint8Array(4 + page.length);
      cmd[0] = 0x42; // 'B' write block
      cmd[1] = 0x00;
      cmd[2] = page.length;
      cmd[3] = 0x46; // 'F' flash
      cmd.set(page, 4);
      const t0 = typeof performance !== "undefined" ? performance.now() : Date.now();
      await writer.write(cmd);
      await readAck(`page-write@${offset}`);
      const ackMs = Number(((typeof performance !== "undefined" ? performance.now() : Date.now()) - t0).toFixed(1));
      if (offset === 0) {
        firstPageAckMs = ackMs;
        onLog("INFO", `First page ACK latency: ${ackMs} ms`);
      }
      onProgress(Math.min(100, Math.round(((offset + page.length) / bin.length) * 100)));
    }
    await writer.write(new Uint8Array([0x45])); // 'E' exit bootloader
    await readAck("exit-bootloader");
    return { firstPageAckMs, bytesWritten: bin.length };
  } finally {
    writer.releaseLock();
    if (reader) reader.releaseLock();
  }
}
