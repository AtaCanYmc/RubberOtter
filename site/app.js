(() => {
  const REPO = "AtaCanYmc/RubberOtter";
  const ATMEGA32U4_MAX_FLASH = 28672; // 32 KB flash minus 4 KB Caterina bootloader
  const BOARD_TARGETS = {
    pro_micro: {
      label: "PRO MICRO (ATmega32U4)",
      primaryAsset: "firmware-pro_micro_hid.hex",
      caterinaBaud: 57600,
      filenameMatches: (name) => /pro_micro/i.test(name) && !/esp32/i.test(name),
    },
    leonardo: {
      label: "LEONARDO (ATmega32U4)",
      primaryAsset: "firmware-leonardo_hid.hex",
      caterinaBaud: 57600,
      filenameMatches: (name) => /leonardo/i.test(name),
    },
    esp32: {
      label: "PRO MICRO + ESP32 BRIDGE (ATmega32U4)",
      primaryAsset: "firmware-pro_micro_hid_esp32.hex",
      caterinaBaud: 57600,
      filenameMatches: (name) => /esp32/i.test(name),
    },
  };
  const motionQuery = window.matchMedia("(prefers-reduced-motion: no-preference)");
  const isSerialSupported = typeof navigator !== "undefined" && "serial" in navigator;

  function detectBoardFromFilename(name) {
    if (!name || typeof name !== "string") return null;
    if (/esp32/i.test(name)) return "esp32";
    if (/leonardo/i.test(name)) return "leonardo";
    if (/pro_micro/i.test(name)) return "pro_micro";
    return null;
  }

  function checkBoardCompatibility(filename, boardKey) {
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

  function selectReleaseHexAsset(assets, boardKey) {
    const list = Array.isArray(assets) ? assets : [];
    const target = BOARD_TARGETS[boardKey];
    if (!target) return null;
    return (
      list.find((a) => a && a.name === target.primaryAsset) ||
      list.find((a) => a && typeof a.name === "string" && a.name.endsWith(".hex") && target.filenameMatches(a.name)) ||
      null
    );
  }

  function parseSha256Sums(text) {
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

  async function computeSha256Hex(uint8Array) {
    const cryptoApi = globalThis.crypto;
    if (!cryptoApi || !cryptoApi.subtle) {
      throw new Error("Web Crypto SubtleCrypto API unavailable for SHA-256 verification.");
    }
    const digest = await cryptoApi.subtle.digest("SHA-256", uint8Array);
    return Array.from(new Uint8Array(digest))
      .map((b) => b.toString(16).padStart(2, "0"))
      .join("");
  }

  // 1. Target board selector (Pro Micro / Leonardo / ESP32 Bridge)
  let selectedBoard = "pro_micro";
  let selectedBaud = 57600;

  const boardSpec = document.getElementById("boardSpec");
  const baudReadout = document.getElementById("baudReadout");

  document.getElementById("boardSelector").addEventListener("click", (e) => {
    const btn = e.target.closest(".board-btn");
    if (!btn) return;
    document.querySelectorAll(".board-btn").forEach((b) => {
      const active = b === btn;
      b.classList.toggle("active", active);
      b.setAttribute("aria-pressed", String(active));
    });
    selectedBoard = btn.dataset.board;
    selectedBaud = (BOARD_TARGETS[selectedBoard] && BOARD_TARGETS[selectedBoard].caterinaBaud) || 57600;
    boardSpec.textContent = btn.dataset.spec;
    baudReadout.textContent = `${selectedBaud} BAUD`;
    log("INFO", `Target board switched to ${selectedBoard.toUpperCase()} (${selectedBaud} baud Caterina).`);
    if (loadedMeta) {
      loadedMeta.boardCheck = checkBoardCompatibility(loadedMeta.name, selectedBoard);
      renderVerification();
      refreshButtons();
      if (!loadedMeta.boardCheck.compatible) {
        log("ERROR", `Board compatibility check failed: ${loadedMeta.boardCheck.message}`);
      }
    }
  });

  // 2. Fetch latest GitHub Release tag and date
  async function loadLatestRelease() {
    const tagEl = document.getElementById("releaseTag");
    const metaEl = document.getElementById("releaseMeta");

    try {
      const res = await fetch(`https://api.github.com/repos/${REPO}/releases/latest`);
      if (!res.ok) throw new Error("Release fetch failed");
      const data = await res.json();
      const date = new Date(data.published_at).toISOString().slice(0, 10);

      tagEl.textContent = data.tag_name;
      metaEl.textContent = `${data.tag_name} (${date})`;
    } catch {
      metaEl.textContent = "Latest on GitHub";
    }
  }
  loadLatestRelease();

  // 3. Interactive PCB 3D tilt (reduced-motion safe) and keyboard-accessible hotspots
  const pcbCard = document.getElementById("pcbCard");
  const hotspotStatus = document.getElementById("hotspotStatus");
  const hotspotDetail = document.getElementById("hotspotDetail");
  const DEFAULT_HOTSPOT_DETAIL = "Hover or focus a hardware block to inspect signal path.";

  pcbCard.addEventListener("mousemove", (e) => {
    if (!motionQuery.matches) return;
    const rect = pcbCard.getBoundingClientRect();
    const x = (e.clientX - rect.left) / rect.width - 0.5;
    const y = (e.clientY - rect.top) / rect.height - 0.5;
    pcbCard.style.transform = `perspective(900px) rotateY(${x * 6}deg) rotateX(${-y * 6}deg)`;
  });

  pcbCard.addEventListener("mouseleave", () => {
    pcbCard.style.transform = "";
  });

  function showHotspot(el) {
    hotspotStatus.textContent = el.dataset.name;
    hotspotStatus.style.color = "var(--accent)";
    hotspotDetail.textContent = el.dataset.detail;
  }

  function resetHotspot() {
    hotspotStatus.textContent = "INSPECT MODULE";
    hotspotStatus.style.color = "var(--muted)";
    hotspotDetail.textContent = DEFAULT_HOTSPOT_DETAIL;
  }

  document.querySelectorAll(".hotspot").forEach((el) => {
    el.addEventListener("mouseenter", () => showHotspot(el));
    el.addEventListener("mouseleave", resetHotspot);
    el.addEventListener("focus", () => showHotspot(el));
    el.addEventListener("blur", resetHotspot);
  });

  // 4. Caterina 1200 bps Web Serial Flasher Workbench
  const connectBtn = document.getElementById("connectBtn");
  const disconnectBtn = document.getElementById("disconnectBtn");
  const bootloaderBtn = document.getElementById("bootloaderBtn");
  const flashBtn = document.getElementById("flashBtn");
  const clearLogBtn = document.getElementById("clearLogBtn");
  const firmwareFile = document.getElementById("firmwareFile");
  const fileHint = document.getElementById("fileHint");
  const progressBar = document.getElementById("progressBar");
  const progressTrack = document.getElementById("progressTrack");
  const progressPct = document.getElementById("progressPct");
  const statusLine = document.getElementById("statusLine");
  const logOutput = document.getElementById("logOutput");
  const unsupportedBanner = document.getElementById("unsupportedBanner");
  const verifyPanel = document.getElementById("verifyPanel");
  const verifyStatus = document.getElementById("verifyStatus");
  const verifySha256 = document.getElementById("verifySha256");
  const verifyBoard = document.getElementById("verifyBoard");
  const verifySignature = document.getElementById("verifySignature");

  let port = null;
  let firmwareBytes = null;
  let loadedMeta = null;

  function log(level, message) {
    const ts = new Date().toLocaleTimeString("en-GB", { hour12: false });
    logOutput.textContent += `[${ts}] [${level}] ${message}\n`;
    logOutput.scrollTop = logOutput.scrollHeight;
  }

  function setStatus(text, progress) {
    statusLine.textContent = text;
    if (typeof progress === "number") {
      progressBar.style.width = `${progress}%`;
      progressTrack.setAttribute("aria-valuenow", String(progress));
      progressPct.textContent = `${progress}%`;
    }
  }

  function isFlashAllowed() {
    if (!port || !firmwareBytes || !loadedMeta) return false;
    if (!loadedMeta.boardCheck || !loadedMeta.boardCheck.compatible) return false;
    if (loadedMeta.source === "release" && !loadedMeta.checksumVerified) return false;
    return true;
  }

  function renderVerification(override) {
    if (!verifyPanel) return;
    if (override) {
      verifyPanel.setAttribute("data-state", override.state || "error");
      if (verifyStatus) verifyStatus.textContent = override.status || "BLOCKED";
      if (verifySha256) verifySha256.textContent = override.sha256 || "—";
      if (verifyBoard) verifyBoard.textContent = override.board || "—";
      if (verifySignature) verifySignature.textContent = override.signature || "—";
      return;
    }
    if (!loadedMeta) {
      verifyPanel.setAttribute("data-state", "idle");
      if (verifyStatus) verifyStatus.textContent = "NO IMAGE LOADED";
      if (verifySha256) verifySha256.textContent = "—";
      if (verifyBoard) verifyBoard.textContent = "—";
      if (verifySignature) verifySignature.textContent = "Verify Cosign offline via scripts/verify_release.py --cosign";
      return;
    }
    const boardOk = loadedMeta.boardCheck && loadedMeta.boardCheck.compatible;
    let state = "verified";
    let statusText = "SHA-256 VERIFIED (SubtleCrypto)";
    if (!boardOk) {
      state = "error";
      statusText = "BLOCKED: BOARD MISMATCH";
    } else if (loadedMeta.source === "release" && !loadedMeta.checksumVerified) {
      state = "error";
      statusText = "BLOCKED: CHECKSUM UNVERIFIED";
    } else if (loadedMeta.source === "local") {
      state = "warn";
      statusText = "LOCAL IMAGE (UNVERIFIED SIGNATURE)";
    }
    verifyPanel.setAttribute("data-state", state);
    if (verifyStatus) verifyStatus.textContent = statusText;
    if (verifySha256) {
      verifySha256.textContent = loadedMeta.sha256 ? `${loadedMeta.sha256.slice(0, 16)}…${loadedMeta.sha256.slice(-8)}` : "—";
      if (typeof verifySha256.setAttribute === "function" && loadedMeta.sha256) {
        verifySha256.setAttribute("title", loadedMeta.sha256);
      }
    }
    if (verifyBoard) verifyBoard.textContent = loadedMeta.boardCheck ? loadedMeta.boardCheck.message : "—";
    if (verifySignature) {
      if (loadedMeta.source === "release") {
        verifySignature.textContent = loadedMeta.sigstorePresent
          ? `Sigstore bundle present (${loadedMeta.tagName}) — verify offline: scripts/verify_release.py --cosign`
          : `Sigstore bundle MISSING on release ${loadedMeta.tagName}`;
      } else {
        verifySignature.textContent = "Local file — compare SHA-256 against SHA256SUMS-firmware.txt";
      }
    }
  }

  function refreshButtons() {
    connectBtn.hidden = Boolean(port);
    disconnectBtn.hidden = !port;
    flashBtn.disabled = !isFlashAllowed();
  }

  if (!isSerialSupported) {
    unsupportedBanner.hidden = false;
    connectBtn.disabled = true;
    bootloaderBtn.disabled = true;
    log("WARN", "Web Serial API unavailable in this browser.");
  } else {
    log("INFO", "RubberOtter Caterina 1200 bps Web Serial Flasher ready.");
  }

  connectBtn.addEventListener("click", async () => {
    try {
      const selected = await navigator.serial.requestPort();
      await selected.open({ baudRate: selectedBaud });
      port = selected;
      setStatus(`CONNECTED @ ${selectedBaud} BAUD`, 0);
      log("OK", `Serial port opened at ${selectedBaud} baud for ${selectedBoard.toUpperCase()}.`);
      refreshButtons();
    } catch (err) {
      log("ERROR", err instanceof Error ? err.message : String(err));
    }
  });

  disconnectBtn.addEventListener("click", async () => {
    if (!port) return;
    try {
      await port.close();
      log("INFO", "Serial port closed.");
    } catch (err) {
      log("ERROR", err instanceof Error ? err.message : String(err));
    } finally {
      port = null;
      setStatus("DISCONNECTED", 0);
      refreshButtons();
    }
  });

  bootloaderBtn.addEventListener("click", async () => {
    try {
      const targetPort = port || (await navigator.serial.requestPort());
      if (port) {
        await port.close();
        port = null;
      }
      log("INFO", "Opening port at 1200 bps to trigger Caterina bootloader reset...");
      await targetPort.open({ baudRate: 1200 });
      await new Promise((resolve) => setTimeout(resolve, 200));
      await targetPort.close();
      setStatus("BOOTLOADER ACTIVE (8s WINDOW)", 0);
      log("OK", "1200 bps reset pulse sent. Scanning for Caterina bootloader port...");
      let reconnected = false;
      for (let i = 0; i < 10; i++) {
        await new Promise((resolve) => setTimeout(resolve, 500));
        const ports = await navigator.serial.getPorts();
        const candidate = ports.find((p) => p !== targetPort) || ports[0];
        if (candidate) {
          try {
            await candidate.open({ baudRate: 57600 });
            port = candidate;
            reconnected = true;
            setStatus("BOOTLOADER PORT READY", 0);
            log("OK", "Auto-connected to Caterina bootloader port. Click Flash Firmware.");
            break;
          } catch (_) { /* port still enumerating */ }
        }
      }
      if (!reconnected) {
        log("WARN", "Auto-detect timed out. Recovery: 1) Double-tap RST pin to GND, 2) Click Connect USB Serial within 8s, 3) Select the new bootloader port.");
      }
      refreshButtons();
    } catch (err) {
      log("ERROR", `Bootloader reset failed: ${err instanceof Error ? err.message : String(err)}`);
    }
  });

  firmwareFile.addEventListener("change", async (event) => {
    const file = event.target.files && event.target.files[0];
    if (!file) {
      firmwareBytes = null;
      loadedMeta = null;
      fileHint.textContent = "No firmware loaded. Select a .hex release image.";
      renderVerification();
      refreshButtons();
      return;
    }
    try {
      const rawBytes = new Uint8Array(await file.arrayBuffer());
      const isHexText = rawBytes.length > 0 && rawBytes[0] === 0x3a; // ':'
      const parsed = isHexText ? parseIntelHex(new TextDecoder().decode(rawBytes)) : rawBytes;
      if (!parsed.length || parsed.length > ATMEGA32U4_MAX_FLASH) {
        throw new Error(`Firmware image size (${parsed.length} B) exceeds ATmega32U4 ${ATMEGA32U4_MAX_FLASH}-byte flash limit.`);
      }
      const sha256 = await computeSha256Hex(rawBytes);
      const boardCheck = checkBoardCompatibility(file.name, selectedBoard);
      firmwareBytes = parsed;
      loadedMeta = {
        name: file.name,
        source: "local",
        sha256,
        checksumVerified: false,
        sigstorePresent: false,
        sbomPresent: false,
        boardCheck,
      };
      const kb = (parsed.length / 1024).toFixed(1);
      fileHint.textContent = `Loaded ${file.name} (${kb} KB binary)`;
      log("INFO", `Loaded local ${file.name} (${kb} KB, SHA-256 ${sha256.slice(0, 16)}...).`);
      if (!boardCheck.compatible) {
        log("ERROR", `Board compatibility check failed: ${boardCheck.message}`);
      }
      renderVerification();
    } catch (err) {
      firmwareBytes = null;
      loadedMeta = null;
      const msg = err instanceof Error ? err.message : String(err);
      fileHint.textContent = `Invalid firmware image: ${msg}`;
      log("ERROR", `Rejected ${file.name}: ${msg}`);
      renderVerification({
        state: "error",
        status: "BLOCKED: INVALID IMAGE",
        sha256: "—",
        board: file.name,
        signature: msg,
      });
    } finally {
      refreshButtons();
    }
  });

  function parseIntelHex(hexText) {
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

  async function avr109Flash(serialPort, bin, onProgress) {
    const writer = serialPort.writable.getWriter();
    const reader = serialPort.readable ? serialPort.readable.getReader() : null;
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
          if (id) log("INFO", `AVR109 bootloader ID: ${id}`);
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
        const ackMs = ((typeof performance !== "undefined" ? performance.now() : Date.now()) - t0).toFixed(1);
        if (offset === 0) log("INFO", `First page ACK latency: ${ackMs} ms`);
        onProgress(Math.min(100, Math.round(((offset + page.length) / bin.length) * 100)));
      }
      await writer.write(new Uint8Array([0x45])); // 'E' exit bootloader
      await readAck("exit-bootloader");
    } finally {
      writer.releaseLock();
      if (reader) reader.releaseLock();
    }
  }

  const fetchReleaseBtn = document.getElementById("fetchReleaseBtn");
  if (fetchReleaseBtn) {
    fetchReleaseBtn.addEventListener("click", async () => {
      fetchReleaseBtn.disabled = true;
      log("INFO", `Fetching latest release .hex for ${selectedBoard.toUpperCase()} from GitHub Releases...`);
      try {
        const res = await fetch(`https://api.github.com/repos/${REPO}/releases/latest`);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const rel = await res.json();
        const assets = Array.isArray(rel.assets) ? rel.assets : [];
        const match = selectReleaseHexAsset(assets, selectedBoard);
        if (!match) {
          throw new Error(`No compatible .hex asset found for ${selectedBoard.toUpperCase()} in release ${rel.tag_name || "latest"}.`);
        }
        const hexRes = await fetch(match.browser_download_url);
        if (!hexRes.ok) throw new Error(`Asset download HTTP ${hexRes.status}`);
        const rawBytes = new Uint8Array(await hexRes.arrayBuffer());
        const parsedBin = parseIntelHex(new TextDecoder().decode(rawBytes));
        const actualSha256 = await computeSha256Hex(rawBytes);

        // Gather expected SHA-256 from SHA256SUMS-firmware.txt and/or GitHub API asset.digest
        let sumsSha256 = null;
        const sumsAsset = assets.find((a) => a && a.name === "SHA256SUMS-firmware.txt");
        if (sumsAsset && sumsAsset.browser_download_url) {
          try {
            const sumsRes = await fetch(sumsAsset.browser_download_url);
            if (sumsRes.ok) {
              const sumsMap = parseSha256Sums(await sumsRes.text());
              sumsSha256 = sumsMap.get(match.name) || null;
            }
          } catch (_) {
            log("WARN", "Could not fetch SHA256SUMS-firmware.txt in-browser; falling back to GitHub API asset digest.");
          }
        }
        let apiSha256 = null;
        if (typeof match.digest === "string" && match.digest.toLowerCase().startsWith("sha256:")) {
          apiSha256 = match.digest.slice(7).trim().toLowerCase();
        }
        if (sumsSha256 && apiSha256 && sumsSha256 !== apiSha256) {
          throw new Error("Checksum source conflict between SHA256SUMS-firmware.txt and GitHub API digest.");
        }
        const expectedSha256 = sumsSha256 || apiSha256;
        if (!expectedSha256) {
          throw new Error(`No SHA-256 checksum metadata available for ${match.name}; refusing unverified remote image.`);
        }
        if (actualSha256 !== expectedSha256) {
          throw new Error(`SHA-256 mismatch for ${match.name}: expected ${expectedSha256.slice(0, 16)}..., got ${actualSha256.slice(0, 16)}...`);
        }

        const sigstorePresent = assets.some((a) => a && a.name === "SHA256SUMS-firmware.txt.sigstore.json");
        const sbomPresent = assets.some((a) => a && a.name === "rubberotter-sbom.spdx.json");
        const boardCheck = checkBoardCompatibility(match.name, selectedBoard);

        firmwareBytes = parsedBin;
        loadedMeta = {
          name: match.name,
          tagName: rel.tag_name || "latest",
          source: "release",
          sha256: actualSha256,
          checksumVerified: true,
          sigstorePresent,
          sbomPresent,
          boardCheck,
        };
        const kb = (parsedBin.length / 1024).toFixed(1);
        fileHint.textContent = `Verified ${match.name} (${kb} KB binary · ${loadedMeta.tagName})`;
        log("OK", `Verified ${match.name} (${kb} KB, SHA-256 ${actualSha256.slice(0, 16)}...).`);
        if (sigstorePresent) {
          log("INFO", "Sigstore Cosign bundle present on release. Verify offline via: python3 scripts/verify_release.py --cosign");
        } else {
          log("WARN", "Sigstore Cosign bundle not found on this release.");
        }
        renderVerification();
      } catch (err) {
        firmwareBytes = null;
        loadedMeta = null;
        const msg = err instanceof Error ? err.message : String(err);
        log("ERROR", `Release verification failed: ${msg}`);
        renderVerification({
          state: "error",
          status: "BLOCKED: VERIFICATION FAILED",
          sha256: "—",
          board: selectedBoard.toUpperCase(),
          signature: msg,
        });
      } finally {
        fetchReleaseBtn.disabled = false;
        refreshButtons();
      }
    });
  }

  flashBtn.addEventListener("click", async () => {
    if (!isFlashAllowed() || !port.writable) return;
    flashBtn.disabled = true;
    setStatus("FLASHING AVR109...", 5);
    try {
      await avr109Flash(port, firmwareBytes, (pct) => setStatus(`FLASHING ${pct}%`, pct));
      log("OK", `Flashed ${firmwareBytes.length} bytes via AVR109 to ${selectedBoard.toUpperCase()}.`);
      setStatus("COMPLETE", 100);
    } catch (err) {
      log("ERROR", `Flash failed: ${err instanceof Error ? err.message : String(err)}`);
      setStatus("ERROR", 0);
    } finally {
      refreshButtons();
    }
  });

  clearLogBtn.addEventListener("click", () => {
    logOutput.textContent = "";
    log("INFO", "Serial log cleared.");
  });

  // 5. Accessible keyboard helper for tablists (selection follows focus)
  function wireTablistKeyboard(container, onSelect) {
    container.addEventListener("keydown", (e) => {
      const tabs = Array.from(container.querySelectorAll('[role="tab"]'));
      const current = tabs.indexOf(document.activeElement);
      if (current === -1) return;

      let next = -1;
      if (e.key === "ArrowRight") next = (current + 1) % tabs.length;
      else if (e.key === "ArrowLeft") next = (current - 1 + tabs.length) % tabs.length;
      else if (e.key === "Home") next = 0;
      else if (e.key === "End") next = tabs.length - 1;

      if (next !== -1) {
        e.preventDefault();
        tabs[next].focus();
        tabs[next].scrollIntoView({ block: "nearest", inline: "nearest" });
        onSelect(tabs[next]);
      }
    });
  }

  // 6. Interactive RubberOtter v1 Payload Simulator
  const PRESETS = {
    chain: {
      script: `press gui 50 && delay 250 && type "terminal" && delay 150 && enter\ndelay 350 && type "echo \\"RubberOtter HID active\\"" && enter`,
      events: [
        { delay: 240, type: "hid", text: "[BLE 0xFFE1] RX STX VER=0x01 SEQ=0x01 LEN=112 XOR=OK" },
        { delay: 300, type: "hid", text: "[ATmega32U4] PRESS: LEFT_GUI (50ms)" },
        { delay: 340, type: "hid", text: "[ATmega32U4] TYPE: terminal + KEY_RETURN" },
        { delay: 400, type: "host", text: 'zsh % echo "RubberOtter HID active"' },
        { delay: 260, type: "host", text: "RubberOtter HID active" },
        { delay: 200, type: "hid", text: "[BLE 0xFFE1] TX ACK [0x02 0x01 0x01 0x01 0x00 0x03]" }
      ]
    },
    haptic: {
      script: `vibrate 150 && type "make test" && enter\nmacro define m0 { vibrate 100 && type "git status" && enter }`,
      events: [
        { delay: 240, type: "hid", text: "[BLE 0xFFE1] RX STX VER=0x01 SEQ=0x02 XOR=OK" },
        { delay: 280, type: "hid", text: "[GPIO PIN 2] HAPTIC PULSE HIGH (150ms)" },
        { delay: 320, type: "hid", text: "[ATmega32U4] TYPE: make test + KEY_RETURN" },
        { delay: 340, type: "host", text: "Ran 18 tests in 0.14s: OK" },
        { delay: 260, type: "hid", text: "[EEPROM] Saved macro slot m0" },
        { delay: 200, type: "hid", text: "[BLE 0xFFE1] TX ACK [0x02 0x01 0x02 0x01 0x00 0x03]" }
      ]
    },
    jiggler: {
      script: `jiggler toggle\nmouse move 24 -12 && mouse click left`,
      events: [
        { delay: 240, type: "hid", text: "[BLE 0xFFE1] RX STX VER=0x01 SEQ=0x03 XOR=OK" },
        { delay: 300, type: "hid", text: "[ATmega32U4] JIGGLER STATE -> ENABLED" },
        { delay: 320, type: "hid", text: "[HID MOUSE] RELATIVE 0x80 dx=+24 dy=-12" },
        { delay: 280, type: "hid", text: "[HID MOUSE] CLICK LEFT" },
        { delay: 200, type: "hid", text: "[BLE 0xFFE1] TX ACK [0x02 0x01 0x03 0x01 0x00 0x03]" }
      ]
    }
  };

  let activePreset = "chain";
  let simRunning = false;

  const simPresetsEl = document.getElementById("simPresets");
  const simCode = document.getElementById("simCode");
  const termOutput = document.getElementById("termOutput");
  const simState = document.getElementById("simState");
  const runSimBtn = document.getElementById("runSimBtn");

  function renderPreset(key) {
    activePreset = key;
    simCode.textContent = PRESETS[key].script;
    simPresetsEl.querySelectorAll('[role="tab"]').forEach((tab) => {
      const selected = tab.dataset.preset === key;
      tab.setAttribute("aria-selected", String(selected));
    });
  }

  simPresetsEl.addEventListener("click", (e) => {
    const tab = e.target.closest('[role="tab"]');
    if (tab && !simRunning) {
      renderPreset(tab.dataset.preset);
      tab.scrollIntoView({ block: "nearest", inline: "nearest" });
    }
  });

  wireTablistKeyboard(simPresetsEl, (tab) => {
    if (!simRunning) renderPreset(tab.dataset.preset);
  });

  runSimBtn.addEventListener("click", async () => {
    if (simRunning) return;
    simRunning = true;
    runSimBtn.disabled = true;
    simState.textContent = "INJECTING";
    termOutput.innerHTML = `<div class="dim">// USB HID endpoint active (ATmega32U4 + HM-10)...</div>`;

    for (const evt of PRESETS[activePreset].events) {
      const wait = motionQuery.matches ? evt.delay : 40;
      await new Promise((r) => setTimeout(r, wait));
      const line = document.createElement("div");
      line.className = evt.type === "hid" ? "hid-evt" : "";
      line.textContent = evt.text;
      termOutput.appendChild(line);
      termOutput.scrollTop = termOutput.scrollHeight;
    }

    const done = document.createElement("div");
    done.className = "dim";
    done.textContent = "// Payload completed.";
    termOutput.appendChild(done);

    simState.textContent = "COMPLETE";
    simRunning = false;
    runSimBtn.disabled = false;
  });

  renderPreset(activePreset);

  // 7. CLI / MCP / Python SDK Usage Tabs + Invoker Command Copy Button
  const USAGE_SNIPPETS = {
    cli: {
      code: `# Install via Homebrew (macOS / Linux) or PyPI
brew install AtaCanYmc/tap/rubberotter
# or: pip install rubberotter

# Scan nearby BLE 0xFFE0 peripherals and USB serial ports
rubberotter scan

# Type text via ATmega32U4 USB HID
rubberotter type "Hello from RubberOtter\\n"

# Trigger 150ms haptic pulse on Pin 2
rubberotter vibrate 150

# Toggle background mouse jiggler
rubberotter jiggler toggle`,
      meta: "Install via brew install AtaCanYmc/tap/rubberotter or pip install rubberotter. Supports BLE 0xFFE0 via Bleak and USB CDC via PySerial."
    },
    mcp: {
      code: `// Add to Claude Desktop, Cursor, or Antigravity MCP config
{
  "mcpServers": {
    "rubberotter": {
      "command": "rubberotter",
      "args": ["mcp"]
    }
  }
}

// Inspect tools or print config snippets:
// rubberotter mcp --list-tools
// rubberotter mcp --config-claude`,
      meta: "Runs a JSON-RPC 2.0 stdio MCP server exposing HID keyboard, mouse, haptic, and macro tools."
    },
    sdk: {
      code: `from rubberotter import RubberOtter

# Auto-discovers HM-10 BLE 0xFFE0 or USB CDC serial port
with RubberOtter() as otter:
    otter.vibrate(150)
    otter.type("git status\\n")
    otter.delay(100)
    otter.mouse_click("left")
    otter.jiggler_toggle()
    otter.macro_save("m0", 'vibrate 100 && type "echo done\\n"')
    otter.macro_run("m0")`,
      meta: "Also provides AsyncRubberOtter for asyncio workflows and RubberOtterToolRegistry for OpenAI/Anthropic schemas."
    }
  };

  let activeUsage = "cli";
  const usageTabsEl = document.getElementById("usageTabs");
  const usageCode = document.getElementById("usageCode");
  const usageMeta = document.getElementById("usageMeta");

  function renderUsage(key) {
    activeUsage = key;
    usageCode.textContent = USAGE_SNIPPETS[key].code;
    usageMeta.textContent = USAGE_SNIPPETS[key].meta;
    usageTabsEl.querySelectorAll('[role="tab"]').forEach((tab) => {
      const selected = tab.dataset.usage === key;
      tab.setAttribute("aria-selected", String(selected));
    });
  }

  usageTabsEl.addEventListener("click", (e) => {
    const tab = e.target.closest('[role="tab"]');
    if (tab) {
      renderUsage(tab.dataset.usage);
      tab.scrollIntoView({ block: "nearest", inline: "nearest" });
    }
  });

  wireTablistKeyboard(usageTabsEl, (tab) => renderUsage(tab.dataset.usage));
  renderUsage(activeUsage);

  // Copy button using Invoker Commands + progressive click fallback
  const copyTimers = new WeakMap();
  let lastAnnouncement = "";

  function reportCopy(button, ok) {
    const tip = button.nextElementSibling;
    clearTimeout(copyTimers.get(button));
    button.removeAttribute("data-copied");
    button.removeAttribute("data-failed");
    let message = ok ? "Copied" : "Copy failed";
    if (message === lastAnnouncement) message += "\u00A0";
    lastAnnouncement = message;
    tip.textContent = "";
    void button.offsetWidth;
    button.setAttribute(ok ? "data-copied" : "data-failed", "");
    requestAnimationFrame(() => {
      tip.textContent = message;
    });
    copyTimers.set(
      button,
      setTimeout(() => {
        button.removeAttribute("data-copied");
        button.removeAttribute("data-failed");
        tip.textContent = "";
      }, 2000)
    );
  }

  async function copyTarget(button, target) {
    const text = target.innerText.trim();
    if (!text) return;
    try {
      await navigator.clipboard.writeText(text);
      reportCopy(button, true);
    } catch {
      reportCopy(button, false);
    }
  }

  document.addEventListener(
    "command",
    (event) => {
      if (event.command === "--copy") copyTarget(event.source, event.target);
    },
    true
  );

  if (!("CommandEvent" in window)) {
    document.addEventListener("click", (event) => {
      const button = event.target.closest('button[command="--copy"]');
      if (!button) return;
      const target = document.getElementById(button.getAttribute("commandfor"));
      if (target) copyTarget(button, target);
    });
  }

  globalThis.__rubberOtterFlasher = {
    ATMEGA32U4_MAX_FLASH,
    BOARD_TARGETS,
    detectBoardFromFilename,
    checkBoardCompatibility,
    selectReleaseHexAsset,
    parseSha256Sums,
    computeSha256Hex,
    parseIntelHex,
    avr109Flash,
  };
})();
