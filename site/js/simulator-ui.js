/**
 * Safe Zero-HID Interactive Learning Lab and RubberOtter v1 Wire Payload Simulator.
 */

import { setText } from "./i18n.js";
import { wireTablistKeyboard } from "./accessibility.js";

export const LEARNING_LABS = [
  {
    id: "passive-boot",
    title: "01 · Safe Boot (PASSIVE)",
    command: 'type "hello"',
    explanation: "ATmega32U4 boots in SAFETY_PASSIVE (SAFE_MODE_DEFAULT=1). Any HID command returns ACK code 4 (ERR_SAFETY_BLOCKED).",
    ack: "TX ACK [0x02 0x01 0x01 0x00 0x04 0x03] -> ERR_SAFETY_BLOCKED",
  },
  {
    id: "arm-device",
    title: "02 · Confirm & Arm",
    command: "safety arm  # or press physical Pin 3",
    explanation: "Pressing Pin 3 (or sending safety arm when REQUIRE_PHYSICAL_CONFIRM=0) transitions PASSIVE -> ARMED.",
    ack: "TX ACK [0x02 0x01 0x02 0x01 0x00 0x03] -> OK (ARMED)",
  },
  {
    id: "macro-define",
    title: "03 · Framed Macro",
    command: 'macro define m0 { vibrate 100 && type "git status" && enter }',
    explanation: "Framed payload (<= 384 B) is validated with big-endian length and payload-only XOR checksum before EEPROM storage.",
    ack: "TX ACK [0x02 0x01 0x03 0x01 0x00 0x03] -> OK (EEPROM m0)",
  },
  {
    id: "physical-estop",
    title: "04 · Physical Pin 4 E-Stop",
    command: "[PIN 4 LOW] -> safety reset (wire rejected)",
    explanation: "Hardware Pin 4 E-Stop releases all HID keys and latches a sticky physical ESTOPPED state that wire safety reset cannot clear.",
    ack: "TX ACK [0x02 0x01 0x04 0x00 0x04 0x03] -> ERR_SAFETY_BLOCKED",
  },
];

export const SIM_PRESETS = {
  chain: {
    script: `press gui 50 && delay 250 && type "terminal" && delay 150 && enter\ndelay 350 && type "echo \\"RubberOtter HID active\\"" && enter`,
    events: [
      { delay: 240, type: "hid", text: "[BLE 0xFFE1] RX STX VER=0x01 SEQ=0x01 LEN=112 XOR=OK" },
      { delay: 300, type: "hid", text: "[ATmega32U4] PRESS: LEFT_GUI (50ms)" },
      { delay: 340, type: "hid", text: "[ATmega32U4] TYPE: terminal + KEY_RETURN" },
      { delay: 400, type: "host", text: 'zsh % echo "RubberOtter HID active"' },
      { delay: 260, type: "host", text: "RubberOtter HID active" },
      { delay: 200, type: "hid", text: "[BLE 0xFFE1] TX ACK [0x02 0x01 0x01 0x01 0x00 0x03]" },
    ],
  },
  haptic: {
    script: `vibrate 150 && type "make test" && enter\nmacro define m0 { vibrate 100 && type "git status" && enter }`,
    events: [
      { delay: 240, type: "hid", text: "[BLE 0xFFE1] RX STX VER=0x01 SEQ=0x02 XOR=OK" },
      { delay: 280, type: "hid", text: "[GPIO PIN 2] HAPTIC PULSE HIGH (150ms)" },
      { delay: 320, type: "hid", text: "[ATmega32U4] TYPE: make test + KEY_RETURN" },
      { delay: 340, type: "host", text: "Ran 85 tests in 0.24s: OK" },
      { delay: 260, type: "hid", text: "[EEPROM] Saved macro slot m0" },
      { delay: 200, type: "hid", text: "[BLE 0xFFE1] TX ACK [0x02 0x01 0x02 0x01 0x00 0x03]" },
    ],
  },
  jiggler: {
    script: `jiggler toggle\nmouse move 24 -12 && mouse click left`,
    events: [
      { delay: 240, type: "hid", text: "[BLE 0xFFE1] RX STX VER=0x01 SEQ=0x03 XOR=OK" },
      { delay: 300, type: "hid", text: "[ATmega32U4] JIGGLER STATE -> ENABLED" },
      { delay: 320, type: "hid", text: "[HID MOUSE] RELATIVE 0x80 dx=+24 dy=-12" },
      { delay: 280, type: "hid", text: "[HID MOUSE] CLICK LEFT" },
      { delay: 200, type: "hid", text: "[BLE 0xFFE1] TX ACK [0x02 0x01 0x03 0x01 0x00 0x03]" },
    ],
  },
  safety: {
    script: `safety status\nestop\nsafety arm`,
    events: [
      { delay: 220, type: "hid", text: "[USB CDC] SAFETY:ARMED POLICY:PHYS_ONLY" },
      { delay: 260, type: "hid", text: "[SAFETY] ESTOP LATCHED — Keyboard.releaseAll() + jiggler OFF" },
      { delay: 260, type: "hid", text: "[SAFETY] REJECTED safety arm -> ACK [0x02 0x01 0x04 0x00 0x04 0x03]" },
    ],
  },
};

export function initSimulator({ doc = document, motionQuery }) {
  let activePreset = "chain";
  let simRunning = false;

  const simPresetsEl = doc.getElementById("simPresets");
  const simCode = doc.getElementById("simCode");
  const termOutput = doc.getElementById("termOutput");
  const simState = doc.getElementById("simState");
  const runSimBtn = doc.getElementById("runSimBtn");

  function renderPreset(key) {
    if (!SIM_PRESETS[key]) return;
    activePreset = key;
    if (simCode) simCode.textContent = SIM_PRESETS[key].script;
    if (simPresetsEl) {
      simPresetsEl.querySelectorAll('[role="tab"]').forEach((tab) => {
        tab.setAttribute("aria-selected", String(tab.dataset.preset === key));
      });
    }
  }

  if (simPresetsEl) {
    simPresetsEl.addEventListener("click", (e) => {
      const tab = e.target?.closest?.('[role="tab"]');
      if (tab && !simRunning) {
        renderPreset(tab.dataset.preset);
      }
    });
    wireTablistKeyboard(simPresetsEl, (tab) => {
      if (!simRunning) renderPreset(tab.dataset.preset);
    }, doc);
  }

  if (runSimBtn) {
    runSimBtn.addEventListener("click", async () => {
      if (simRunning) return;
      simRunning = true;
      runSimBtn.disabled = true;
      setText(simState, "SIMULATING");
      if (termOutput) {
        const start = doc.createElement("div");
        start.className = "dim";
        setText(start, "// Zero-HID VirtualRubberOtter preview (no OS keystrokes)...");
        termOutput.replaceChildren(start);
      }

      for (const evt of SIM_PRESETS[activePreset].events) {
        const wait = motionQuery && motionQuery.matches ? evt.delay : 40;
        await new Promise((r) => setTimeout(r, wait));
        const line = doc.createElement("div");
        line.className = evt.type === "hid" ? "hid-evt" : "";
        line.textContent = evt.text;
        if (termOutput) {
          termOutput.appendChild(line);
          termOutput.scrollTop = termOutput.scrollHeight;
        }
      }

      if (termOutput) {
        const done = doc.createElement("div");
        done.className = "dim";
        setText(done, "// Simulation completed safely (0 OS HID events).");
        termOutput.appendChild(done);
      }

      setText(simState, "COMPLETE");
      simRunning = false;
      runSimBtn.disabled = false;
    });
  }

  renderPreset(activePreset);

  // Interactive Learning Lab step switcher
  const labStepsEl = doc.getElementById("labSteps");
  const labDetailEl = doc.getElementById("labDetail");
  const labCmdEl = doc.getElementById("labCmd");
  const labAckEl = doc.getElementById("labAck");

  function renderLab(index) {
    const step = LEARNING_LABS[index] || LEARNING_LABS[0];
    setText(labDetailEl, step.explanation);
    if (labCmdEl) labCmdEl.textContent = step.command;
    if (labAckEl) labAckEl.textContent = step.ack;
    if (labStepsEl) {
      labStepsEl.querySelectorAll('[role="tab"]').forEach((tab, idx) => {
        tab.setAttribute("aria-selected", String(idx === index));
      });
    }
  }

  if (labStepsEl) {
    labStepsEl.addEventListener("click", (e) => {
      const tab = e.target?.closest?.('[role="tab"]');
      if (!tab) return;
      const idx = Number(tab.dataset.labIndex);
      if (!Number.isNaN(idx)) renderLab(idx);
    });
    wireTablistKeyboard(labStepsEl, (tab) => {
      const idx = Number(tab.dataset.labIndex);
      if (!Number.isNaN(idx)) renderLab(idx);
    }, doc);
    renderLab(0);
  }
}
