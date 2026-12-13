/**
 * RubberOtter Website 2.0 & Web Serial Flasher — Zero-build ES Module entry point.
 */

import {
  initClickToLoadVideo,
  initCopyButtons,
  initHotspots,
  wireTablistKeyboard,
} from "./js/accessibility.js";
import {
  collectBrowserCapabilities,
  initDiagnosticsPanel,
  initSetupWizard,
} from "./js/diagnostics-ui.js";
import { initFlasher } from "./js/flasher-ui.js";
import { fetchLatestRelease, verifyReleaseFirmware } from "./js/release-service.js";
import { initSimulator } from "./js/simulator-ui.js";
import {
  ATMEGA32U4_MAX_FLASH,
  BOARD_TARGETS,
  avr109Flash,
  checkBoardCompatibility,
  computeSha256Hex,
  detectBoardFromFilename,
  parseIntelHex,
  parseSha256Sums,
  selectReleaseHexAsset,
} from "./js/verification.js";

import { initLanguage, setText } from "./js/i18n.js";
import { initEnclosureViewer } from "./js/enclosure-ui.js";

initLanguage();
initEnclosureViewer(document.getElementById("enclosure-viewer"));

const motionQuery =
  typeof window !== "undefined" && typeof window.matchMedia === "function"
    ? window.matchMedia("(prefers-reduced-motion: no-preference)")
    : { matches: false };

let selectedBoard = "pro_micro";
let selectedBaud = 57600;
let releaseSummary = null;
let lastAckMs = null;

const boardSpec = document.getElementById("boardSpec");
const baudReadout = document.getElementById("baudReadout");
const capabilities = collectBrowserCapabilities();

const diagnostics = initDiagnosticsPanel({
  capabilities,
  getState: () => ({ selectedBoard, selectedBaud, releaseSummary, lastAckMs }),
});

const flasher = initFlasher({
  getSelectedBoard: () => selectedBoard,
  getSelectedBaud: () => selectedBaud,
  onLatencyRecorded: (ms) => {
    lastAckMs = ms;
    diagnostics.update({ lastAckMs });
  },
  onReleaseLoaded: (summary) => {
    releaseSummary = summary;
    diagnostics.update({ releaseSummary });
  },
});

const wizard = initSetupWizard({
  capabilities,
  getSelectedBoard: () => selectedBoard,
  onSelectBoard: (boardKey) => selectBoard(boardKey),
});

function selectBoard(boardKey) {
  const target = BOARD_TARGETS[boardKey];
  if (!target) return;
  selectedBoard = boardKey;
  selectedBaud = target.caterinaBaud;
  document.querySelectorAll(".board-btn").forEach((b) => {
    const active = b.dataset.board === boardKey;
    b.classList.toggle("active", active);
    b.setAttribute("aria-pressed", String(active));
  });
  if (boardSpec) boardSpec.textContent = target.spec;
  setText(baudReadout, "{baud} BAUD", { baud: selectedBaud });
  flasher.log("INFO", `Target board switched to ${selectedBoard.toUpperCase()} (${selectedBaud} baud Caterina).`);
  flasher.onBoardChanged(selectedBoard);
  wizard.syncBoard(selectedBoard);
}

const boardSelector = document.getElementById("boardSelector");
if (boardSelector) {
  boardSelector.addEventListener("click", (e) => {
    const btn = e.target.closest(".board-btn");
    if (!btn) return;
    selectBoard(btn.dataset.board);
  });
}

// Fetch latest release metadata (with cache + rate-limit/offline fallback)
async function loadLatestRelease() {
  const tagEl = document.getElementById("releaseTag");
  const metaEl = document.getElementById("releaseMeta");
  const summary = await fetchLatestRelease();
  releaseSummary = summary;
  if (tagEl && summary.tagName && summary.tagName !== "latest") {
    tagEl.textContent = summary.tagName;
  }
  if (metaEl) {
    if (summary.offline && !summary.fromCache) {
      setText(metaEl, "Offline (local .hex ready)");
    } else if (summary.rateLimited && !summary.fromCache) {
      setText(metaEl, "GitHub rate-limited");
    } else {
      setText(metaEl, summary.fromCache ? "{tag} ({date}) · cached" : "{tag} ({date})", {
        tag: summary.tagName,
        date: summary.publishedAt,
      });
    }
  }
  flasher.renderReleaseHealth(summary);
  diagnostics.update({ releaseSummary: summary });
}
loadLatestRelease();

// Interactive PCB hotspots, simulator, learning lab, click-to-load video, copy buttons
initHotspots({ pcbCard: document.getElementById("pcbCard"), motionQuery });
initSimulator({ motionQuery });
initCopyButtons();
initClickToLoadVideo();

// CLI / MCP / Python SDK Usage Tabs
const USAGE_SNIPPETS = {
  cli: {
    code: `# Install via Homebrew (macOS / Linux) or PyPI
brew install AtaCanYmc/tap/rubberotter
# or: pip install rubberotter

# Scan nearby BLE 0xFFE0 peripherals and USB serial ports
rubberotter scan

# Run isolated zero-HID diagnostics
rubberotter doctor --simulate --ping

# Type text via ATmega32U4 USB HID (after arming)
rubberotter type "Hello from RubberOtter\\n"`,
    meta: "Install via brew install AtaCanYmc/tap/rubberotter or pip install rubberotter. Supports BLE 0xFFE0 via Bleak and USB CDC via PySerial.",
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
    meta: "Runs a JSON-RPC 2.0 stdio MCP server exposing HID keyboard, mouse, haptic, E-Stop, and macro tools with ApprovalPolicy.",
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
    meta: "Also provides AsyncRubberOtter, VirtualRubberOtter simulator, and AccessibilityProfile workflows.",
  },
};

const usageTabsEl = document.getElementById("usageTabs");
const usageCode = document.getElementById("usageCode");
const usageMeta = document.getElementById("usageMeta");

function renderUsage(key) {
  if (!USAGE_SNIPPETS[key]) return;
  if (usageCode) usageCode.textContent = USAGE_SNIPPETS[key].code;
  setText(usageMeta, USAGE_SNIPPETS[key].meta);
  if (usageTabsEl) {
    usageTabsEl.querySelectorAll('[role="tab"]').forEach((tab) => {
      tab.setAttribute("aria-selected", String(tab.dataset.usage === key));
    });
  }
}

if (usageTabsEl) {
  usageTabsEl.addEventListener("click", (e) => {
    const tab = e.target.closest('[role="tab"]');
    if (tab) renderUsage(tab.dataset.usage);
  });
  wireTablistKeyboard(usageTabsEl, (tab) => renderUsage(tab.dataset.usage));
  renderUsage("cli");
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
  fetchLatestRelease,
  verifyReleaseFirmware,
};
