/**
 * Guided Setup Wizard (OS, browser Web Serial, board checks) and
 * Browser Diagnostics panel with privacy-safe summary export.
 */

import { setText } from "./i18n.js";
import { versionLabel } from "./release-service.js";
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

export function buildDiagnosticBundle(capabilities, state = {}) {
  const osFamilies = ["Mobile", "ChromeOS", "macOS", "Windows", "Linux", "Desktop"];
  const os = capabilities.os?.name;
  const board = Object.hasOwn(BOARD_TARGETS, state.selectedBoard) ? state.selectedBoard : null;
  const latency = state.lastAckMs;
  const release = state.releaseSummary;
  const releaseSource = release?.fromCache === true ? "cache"
    : release?.rateLimited === true ? "rate-limited"
    : release?.offline === true ? "offline"
    : release ? "live" : "unknown";
  return {
    schemaVersion: 1,
    os: osFamilies.includes(os) ? os : "unknown",
    browser: {
      webSerial: capabilities.webSerial === true,
      sha256: capabilities.subtleCrypto === true,
      secureContext: capabilities.secureContext === true,
    },
    board,
    caterinaBaud: board ? BOARD_TARGETS[board].caterinaBaud : null,
    releaseSource,
    firstPageAckMs: Number.isFinite(latency) && latency >= 0 ? latency : null,
  };
}

export function initSetupWizard({ doc = document, capabilities, getSelectedBoard, onSelectBoard }) {
  const osEl = doc.getElementById("wizOsStatus");
  const osHintEl = doc.getElementById("wizOsHint");
  const browserEl = doc.getElementById("wizBrowserStatus");
  const browserHintEl = doc.getElementById("wizBrowserHint");
  const boardEl = doc.getElementById("wizBoardStatus");
  const readinessEl = doc.getElementById("wizReadiness");
  const wizBoardSelect = doc.getElementById("wizBoardSelect");

  setText(osEl, capabilities.os.supported ? "{os}, ready" : "{os}, use a desktop computer", { os: capabilities.os.name });
  setText(osHintEl, capabilities.os.guidance);

  setText(browserEl, capabilities.webSerial && capabilities.subtleCrypto
    ? "Supported"
    : "Not supported");
  setText(browserHintEl, capabilities.webSerial
    ? "Web Serial API and Web Crypto SubtleCrypto detected in secure context."
    : "Open this page in desktop Chrome, Edge, or Opera over HTTPS or localhost.");

  function syncBoard(boardKey) {
    const target = BOARD_TARGETS[boardKey] || BOARD_TARGETS.pro_micro;
    if (boardEl) boardEl.textContent = `${target.label} · ${target.primaryAsset}`;
    if (wizBoardSelect && wizBoardSelect.value !== boardKey) {
      wizBoardSelect.value = boardKey;
    }
    if (readinessEl) {
      setText(readinessEl, capabilities.ready
        ? "Ready to flash {board}"
        : "Your setup is not ready. Review the checks above.", { board: target.label });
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
  const downloadDiagBtn = doc.getElementById("downloadDiagBtn");
  const copyDiagStatus = doc.getElementById("copyDiagStatus");

  setText(serialEl, capabilities.webSerial ? "Available" : "Unavailable");
  setText(cryptoEl, capabilities.subtleCrypto ? "Available (SHA-256)" : "Unavailable");
  setText(contextEl, capabilities.secureContext ? "Secure (HTTPS or localhost)" : "Not secure");

  function update({ releaseSummary, lastAckMs } = {}) {
    if (releaseEl && releaseSummary) {
      if (releaseSummary.offline && !releaseSummary.fromCache) {
        setText(releaseEl, releaseSummary.reason ? "Offline ({reason})" : "Offline (network unavailable)", { reason: releaseSummary.reason });
      } else if (releaseSummary.rateLimited) {
        setText(releaseEl, releaseSummary.fromCache ? "Rate-limited (using cache)" : "Rate-limited (retry later)");
      } else {
        setText(releaseEl, releaseSummary.fromCache ? "{tag} (cached)" : "{tag} (live)", { tag: versionLabel(releaseSummary.tagName) });
      }
    }
    if (latencyEl && typeof lastAckMs === "number") {
      setText(latencyEl, "{latency} ms (first AVR109 page ACK)", { latency: lastAckMs });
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
        setText(copyDiagStatus, "Diagnostic summary copied.");
      } catch {
        setText(copyDiagStatus, "Clipboard unavailable.");
      }
    });
  }

  downloadDiagBtn?.addEventListener("click", () => {
    let url;
    const link = doc.createElement("a");
    try {
      const json = JSON.stringify(buildDiagnosticBundle(capabilities, getState()), null, 2) + "\n";
      url = URL.createObjectURL(new Blob([json], { type: "application/json" }));
      link.href = url;
      link.download = "rubberotter-diagnostics.json";
      doc.body.append(link);
      link.click();
      setText(copyDiagStatus, "Diagnostic download started.");
    } catch {
      setText(copyDiagStatus, "Diagnostic download unavailable.");
    } finally {
      link.remove();
      if (url) setTimeout(() => URL.revokeObjectURL(url), 1000);
    }
  });

  return { update };
}
