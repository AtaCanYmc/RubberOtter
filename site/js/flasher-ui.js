/**
 * Caterina 1200 bps Web Serial Flasher Workbench, Firmware Verification Panel,
 * and Release Health Dashboard UI controller.
 */

import { fetchLatestRelease, verifyReleaseFirmware } from "./release-service.js";
import {
  ATMEGA32U4_MAX_FLASH,
  BOARD_TARGETS,
  avr109Flash,
  checkBoardCompatibility,
  computeSha256Hex,
  parseIntelHex,
} from "./verification.js";

export function initFlasher({
  doc = document,
  nav = navigator,
  fetchImpl = globalThis.fetch,
  cryptoObj = globalThis.crypto,
  getSelectedBoard,
  getSelectedBaud,
  onLatencyRecorded = () => {},
  onReleaseLoaded = () => {},
}) {
  const connectBtn = doc.getElementById("connectBtn");
  const disconnectBtn = doc.getElementById("disconnectBtn");
  const bootloaderBtn = doc.getElementById("bootloaderBtn");
  const fetchReleaseBtn = doc.getElementById("fetchReleaseBtn");
  const flashBtn = doc.getElementById("flashBtn");
  const clearLogBtn = doc.getElementById("clearLogBtn");
  const firmwareFile = doc.getElementById("firmwareFile");
  const fileHint = doc.getElementById("fileHint");
  const progressBar = doc.getElementById("progressBar");
  const progressTrack = doc.getElementById("progressTrack");
  const progressPct = doc.getElementById("progressPct");
  const statusLine = doc.getElementById("statusLine");
  const logOutput = doc.getElementById("logOutput");
  const unsupportedBanner = doc.getElementById("unsupportedBanner");
  const verifyPanel = doc.getElementById("verifyPanel");
  const verifyStatus = doc.getElementById("verifyStatus");
  const verifySha256 = doc.getElementById("verifySha256");
  const verifyBoard = doc.getElementById("verifyBoard");
  const verifySignature = doc.getElementById("verifySignature");
  const ramBudgetEl = doc.getElementById("healthRam");
  const flashBudgetEl = doc.getElementById("healthFlash");
  const cosignBadgeEl = doc.getElementById("healthCosign");
  const sbomBadgeEl = doc.getElementById("healthSbom");

  const isSerialSupported = Boolean(nav && "serial" in nav);
  let port = null;
  let firmwareBytes = null;
  let loadedMeta = null;

  function log(level, message) {
    if (!logOutput) return;
    const ts = new Date().toLocaleTimeString("en-GB", { hour12: false });
    logOutput.textContent += `[${ts}] [${level}] ${message}\n`;
    logOutput.scrollTop = logOutput.scrollHeight;
  }

  function setStatus(text, progress) {
    if (statusLine) statusLine.textContent = text;
    if (typeof progress === "number") {
      if (progressBar) progressBar.style.width = `${progress}%`;
      if (progressTrack) progressTrack.setAttribute("aria-valuenow", String(progress));
      if (progressPct) progressPct.textContent = `${progress}%`;
    }
  }

  function isFlashAllowed() {
    if (!port || !firmwareBytes || !loadedMeta) return false;
    if (!loadedMeta.boardCheck || !loadedMeta.boardCheck.compatible) return false;
    if (loadedMeta.source === "release" && !loadedMeta.checksumVerified) return false;
    return true;
  }

  function renderMemoryBudget(boardKey) {
    const target = BOARD_TARGETS[boardKey] || BOARD_TARGETS.pro_micro;
    if (ramBudgetEl) ramBudgetEl.textContent = `${target.ramPct}% (${target.ramBytes} / 2560 B)`;
    if (flashBudgetEl) flashBudgetEl.textContent = `${target.flashPct}% (${target.flashBytes} / 28672 B)`;
  }

  function renderReleaseHealth(summary) {
    if (!summary) return;
    if (cosignBadgeEl) {
      cosignBadgeEl.textContent = summary.hasSigstore ? "COSIGN BUNDLE PRESENT" : "COSIGN CHECK OFFLINE";
    }
    if (sbomBadgeEl) {
      sbomBadgeEl.textContent = summary.hasSbom ? "SPDX SBOM ATTACHED" : "SBOM ON RELEASE";
    }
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
      if (verifySignature) {
        verifySignature.textContent = "Verify Cosign offline via scripts/verify_release.py --cosign";
      }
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
      verifySha256.textContent = loadedMeta.sha256
        ? `${loadedMeta.sha256.slice(0, 16)}…${loadedMeta.sha256.slice(-8)}`
        : "—";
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
    if (connectBtn) connectBtn.hidden = Boolean(port);
    if (disconnectBtn) disconnectBtn.hidden = !port;
    if (flashBtn) flashBtn.disabled = !isFlashAllowed();
  }

  function onBoardChanged(boardKey) {
    renderMemoryBudget(boardKey);
    if (loadedMeta) {
      loadedMeta.boardCheck = checkBoardCompatibility(loadedMeta.name, boardKey);
      renderVerification();
      refreshButtons();
      if (!loadedMeta.boardCheck.compatible) {
        log("ERROR", `Board compatibility check failed: ${loadedMeta.boardCheck.message}`);
      }
    }
  }

  if (!isSerialSupported) {
    if (unsupportedBanner) unsupportedBanner.hidden = false;
    if (connectBtn) connectBtn.disabled = true;
    if (bootloaderBtn) bootloaderBtn.disabled = true;
    log("WARN", "Web Serial API unavailable in this browser.");
  } else {
    log("INFO", "RubberOtter Caterina 1200 bps Web Serial Flasher ready.");
  }

  if (connectBtn) {
    connectBtn.addEventListener("click", async () => {
      try {
        const selectedBaud = getSelectedBaud();
        const selectedBoard = getSelectedBoard();
        const selected = await nav.serial.requestPort();
        await selected.open({ baudRate: selectedBaud });
        port = selected;
        setStatus(`CONNECTED @ ${selectedBaud} BAUD`, 0);
        log("OK", `Serial port opened at ${selectedBaud} baud for ${selectedBoard.toUpperCase()}.`);
        refreshButtons();
      } catch (err) {
        log("ERROR", err instanceof Error ? err.message : String(err));
      }
    });
  }

  if (disconnectBtn) {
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
  }

  if (bootloaderBtn) {
    bootloaderBtn.addEventListener("click", async () => {
      try {
        const targetPort = port || (await nav.serial.requestPort());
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
          const ports = await nav.serial.getPorts();
          const candidate = ports.find((p) => p !== targetPort) || ports[0];
          if (candidate) {
            try {
              await candidate.open({ baudRate: 57600 });
              port = candidate;
              reconnected = true;
              setStatus("BOOTLOADER PORT READY", 0);
              log("OK", "Auto-connected to Caterina bootloader port. Click Flash Firmware.");
              break;
            } catch {
              /* port still enumerating */
            }
          }
        }
        if (!reconnected) {
          log(
            "WARN",
            "Auto-detect timed out. Recovery: 1) Double-tap RST pin to GND, 2) Click Connect USB Serial within 8s, 3) Select the new bootloader port."
          );
        }
        refreshButtons();
      } catch (err) {
        log("ERROR", `Bootloader reset failed: ${err instanceof Error ? err.message : String(err)}`);
      }
    });
  }

  if (firmwareFile) {
    firmwareFile.addEventListener("change", async (event) => {
      const file = event.target.files && event.target.files[0];
      if (!file) {
        firmwareBytes = null;
        loadedMeta = null;
        if (fileHint) fileHint.textContent = "No firmware loaded. Select a .hex release image.";
        renderVerification();
        refreshButtons();
        return;
      }
      try {
        const rawBytes = new Uint8Array(await file.arrayBuffer());
        const isHexText = rawBytes.length > 0 && rawBytes[0] === 0x3a; // ':'
        const parsed = isHexText ? parseIntelHex(new TextDecoder().decode(rawBytes)) : rawBytes;
        if (!parsed.length || parsed.length > ATMEGA32U4_MAX_FLASH) {
          throw new Error(
            `Firmware image size (${parsed.length} B) exceeds ATmega32U4 ${ATMEGA32U4_MAX_FLASH}-byte flash limit.`
          );
        }
        const sha256 = await computeSha256Hex(rawBytes, cryptoObj);
        const boardCheck = checkBoardCompatibility(file.name, getSelectedBoard());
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
        if (fileHint) fileHint.textContent = `Loaded ${file.name} (${kb} KB binary)`;
        log("INFO", `Loaded local ${file.name} (${kb} KB, SHA-256 ${sha256.slice(0, 16)}...).`);
        if (!boardCheck.compatible) {
          log("ERROR", `Board compatibility check failed: ${boardCheck.message}`);
        }
        renderVerification();
      } catch (err) {
        firmwareBytes = null;
        loadedMeta = null;
        const msg = err instanceof Error ? err.message : String(err);
        if (fileHint) fileHint.textContent = `Invalid firmware image: ${msg}`;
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
  }

  if (fetchReleaseBtn) {
    fetchReleaseBtn.addEventListener("click", async () => {
      const boardKey = getSelectedBoard();
      fetchReleaseBtn.disabled = true;
      log("INFO", `Fetching latest release .hex for ${boardKey.toUpperCase()} from GitHub Releases...`);
      try {
        const release = await fetchLatestRelease({ fetchImpl, bypassCache: true });
        onReleaseLoaded(release);
        renderReleaseHealth(release);
        if (release.offline && !release.assets.length) {
          throw new Error(release.reason || "Offline; cannot fetch GitHub Release assets.");
        }
        const verified = await verifyReleaseFirmware({
          boardKey,
          release,
          fetchImpl,
          cryptoObj,
          onWarn: (msg) => log("WARN", msg),
        });
        firmwareBytes = verified.binary;
        loadedMeta = verified.meta;
        const kb = (firmwareBytes.length / 1024).toFixed(1);
        if (fileHint) fileHint.textContent = `Verified ${loadedMeta.name} (${kb} KB binary · ${loadedMeta.tagName})`;
        log("OK", `Verified ${loadedMeta.name} (${kb} KB, SHA-256 ${loadedMeta.sha256.slice(0, 16)}...).`);
        if (loadedMeta.sigstorePresent) {
          log("INFO", "Sigstore Cosign bundle present on release. Verify offline: python3 scripts/verify_release.py --cosign");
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
          board: boardKey.toUpperCase(),
          signature: msg,
        });
      } finally {
        fetchReleaseBtn.disabled = false;
        refreshButtons();
      }
    });
  }

  if (flashBtn) {
    flashBtn.addEventListener("click", async () => {
      if (!isFlashAllowed() || !port.writable) return;
      flashBtn.disabled = true;
      setStatus("FLASHING AVR109...", 5);
      try {
        const result = await avr109Flash(
          port,
          firmwareBytes,
          (pct) => setStatus(`FLASHING ${pct}%`, pct),
          log
        );
        if (typeof result?.firstPageAckMs === "number") {
          onLatencyRecorded(result.firstPageAckMs);
        }
        log("OK", `Flashed ${firmwareBytes.length} bytes via AVR109 to ${getSelectedBoard().toUpperCase()}.`);
        setStatus("COMPLETE", 100);
      } catch (err) {
        log("ERROR", `Flash failed: ${err instanceof Error ? err.message : String(err)}`);
        setStatus("ERROR", 0);
      } finally {
        refreshButtons();
      }
    });
  }

  if (clearLogBtn) {
    clearLogBtn.addEventListener("click", () => {
      if (logOutput) logOutput.textContent = "";
      log("INFO", "Serial log cleared.");
    });
  }

  renderMemoryBudget(getSelectedBoard());
  return { log, onBoardChanged, renderReleaseHealth, refreshButtons };
}
