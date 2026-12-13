/**
 * Guided Setup Wizard (OS, browser Web Serial, board checks) and
 * Browser Diagnostics panel with privacy-safe summary export.
 */

import { BOARD_TARGETS } from "./verification.js";

export function detectOS(userAgent = "") {
  const ua = String(userAgent || "");
  if (/Android|iPhone|iPad|iPod/i.test(ua)) {
    return {
      name: "Mobile",
      supported: false,
      guidance: "Web Serial flashing requires desktop Chrome, Edge, or Opera. Use RubberDeck for mobile BLE control.",
    };
  }
  if (/CrOS/i.test(ua)) {
    return {
      name: "ChromeOS",
      supported: true,
      guidance: "Web Serial is built in. Connect ATmega32U4 over USB-C/Micro-USB data cable.",
    };
  }
  if (/Mac OS X|Macintosh/i.test(ua)) {
    return {
      name: "macOS",
      supported: true,
      guidance: "No driver required. Board enumerates as /dev/cu.usbmodem* during 8-second Caterina window.",
    };
  }
  if (/Windows/i.test(ua)) {
    return {
      name: "Windows",
      supported: true,
      guidance: "Windows 10/11 uses built-in usbser.sys. Watch for a new COM port after 1200 bps reset.",
    };
  }
  if (/Linux/i.test(ua)) {
    return {
      name: "Linux",
      supported: true,
      guidance: "Ensure your user is in the dialout/uucp group so Chromium can open /dev/ttyACM0.",
    };
  }
  return {
    name: "Desktop",
    supported: true,
    guidance: "Use a USB data cable (not charge-only) with desktop Chrome, Edge, or Opera.",
  };
}

export function collectBrowserCapabilities({
  navigatorObj = typeof navigator !== "undefined" ? navigator : {},
  windowObj = typeof window !== "undefined" ? window : {},
  cryptoObj = globalThis.crypto,
} = {}) {
  const os = detectOS(navigatorObj.userAgent || "");
  const webSerial = Boolean(navigatorObj && "serial" in navigatorObj);
  const subtleCrypto = Boolean(cryptoObj && cryptoObj.subtle);
  const secureContext = windowObj.isSecureContext !== false;
  const clipboard = Boolean(navigatorObj && navigatorObj.clipboard && typeof navigatorObj.clipboard.writeText === "function");
  const ready = os.supported && webSerial && subtleCrypto && secureContext;
  return { os, webSerial, subtleCrypto, secureContext, clipboard, ready };
}

export function initSetupWizard({ doc = document, capabilities, getSelectedBoard, onSelectBoard }) {
  const osEl = doc.getElementById("wizOsStatus");
  const osHintEl = doc.getElementById("wizOsHint");
  const browserEl = doc.getElementById("wizBrowserStatus");
  const browserHintEl = doc.getElementById("wizBrowserHint");
  const boardEl = doc.getElementById("wizBoardStatus");
  const readinessEl = doc.getElementById("wizReadiness");
  const wizBoardSelect = doc.getElementById("wizBoardSelect");

  if (osEl) osEl.textContent = `${capabilities.os.name} (${capabilities.os.supported ? "READY" : "DESKTOP REQUIRED"})`;
  if (osHintEl) osHintEl.textContent = capabilities.os.guidance;

  if (browserEl) {
    browserEl.textContent =
      capabilities.webSerial && capabilities.subtleCrypto
        ? "WEB SERIAL + SHA-256 READY"
        : "UNSUPPORTED BROWSER";
  }
  if (browserHintEl) {
    browserHintEl.textContent = capabilities.webSerial
      ? "Web Serial API and Web Crypto SubtleCrypto detected in secure context."
      : "Open this page in desktop Chrome, Edge, or Opera over HTTPS or localhost.";
  }

  function syncBoard(boardKey) {
    const target = BOARD_TARGETS[boardKey] || BOARD_TARGETS.pro_micro;
    if (boardEl) boardEl.textContent = `${target.label} · ${target.primaryAsset}`;
    if (wizBoardSelect && wizBoardSelect.value !== boardKey) {
      wizBoardSelect.value = boardKey;
    }
    if (readinessEl) {
      readinessEl.textContent = capabilities.ready
        ? `READY TO FLASH ${target.label}`
        : "PRE-FLIGHT CHECKS INCOMPLETE — REVIEW STEPS ABOVE";
      readinessEl.setAttribute("data-ready", String(capabilities.ready));
    }
  }

  if (wizBoardSelect) {
    wizBoardSelect.addEventListener("change", () => {
      onSelectBoard(wizBoardSelect.value);
    });
  }

  syncBoard(getSelectedBoard());
  return { syncBoard };
}

export function initDiagnosticsPanel({ doc = document, nav = navigator, capabilities, getState }) {
  const serialEl = doc.getElementById("diagSerial");
  const cryptoEl = doc.getElementById("diagCrypto");
  const contextEl = doc.getElementById("diagContext");
  const releaseEl = doc.getElementById("diagRelease");
  const latencyEl = doc.getElementById("diagLatency");
  const copyDiagBtn = doc.getElementById("copyDiagBtn");
  const copyDiagStatus = doc.getElementById("copyDiagStatus");

  if (serialEl) serialEl.textContent = capabilities.webSerial ? "AVAILABLE" : "UNAVAILABLE";
  if (cryptoEl) cryptoEl.textContent = capabilities.subtleCrypto ? "AVAILABLE (SHA-256)" : "UNAVAILABLE";
  if (contextEl) contextEl.textContent = capabilities.secureContext ? "SECURE (HTTPS/LOCALHOST)" : "INSECURE";

  function update({ releaseSummary, lastAckMs } = {}) {
    if (releaseEl && releaseSummary) {
      if (releaseSummary.offline && !releaseSummary.fromCache) {
        releaseEl.textContent = `OFFLINE (${releaseSummary.reason || "network unavailable"})`;
      } else if (releaseSummary.rateLimited) {
        releaseEl.textContent = `RATE-LIMITED (${releaseSummary.fromCache ? "using cache" : "retry later"})`;
      } else {
        releaseEl.textContent = `${releaseSummary.tagName}${releaseSummary.fromCache ? " (cached)" : " (live)"}`;
      }
    }
    if (latencyEl && typeof lastAckMs === "number") {
      latencyEl.textContent = `${lastAckMs} ms (first AVR109 page ACK)`;
    }
  }

  if (copyDiagBtn) {
    copyDiagBtn.addEventListener("click", async () => {
      const st = getState();
      const summary = [
        `RubberOtter Site Diagnostics (privacy-safe)`,
        `OS: ${capabilities.os.name}`,
        `Web Serial: ${capabilities.webSerial}`,
        `SubtleCrypto: ${capabilities.subtleCrypto}`,
        `Secure Context: ${capabilities.secureContext}`,
        `Selected Board: ${st.selectedBoard} (${st.selectedBaud} baud)`,
        `Release: ${st.releaseSummary?.tagName || "unknown"}`,
        `Last AVR109 ACK Latency: ${st.lastAckMs != null ? `${st.lastAckMs} ms` : "n/a"}`,
      ].join("\n");
      try {
        await nav.clipboard.writeText(summary);
        if (copyDiagStatus) copyDiagStatus.textContent = "Diagnostic summary copied.";
      } catch {
        if (copyDiagStatus) copyDiagStatus.textContent = "Clipboard unavailable.";
      }
    });
  }

  return { update };
}
