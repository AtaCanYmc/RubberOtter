import { getTextSource, initLanguage, setText, translate } from "./i18n.js";

/**
 * Rubber Otter Web Dashboard Frontend Application Controller
 */

document.addEventListener('DOMContentLoaded', () => {
  initLanguage();
  // Elements
  const portSelect = document.getElementById('portSelect');
  const scanBtn = document.getElementById('scanBtn');
  const connectBtn = document.getElementById('connectBtn');
  const connectionStatusBadge = document.getElementById('connectionStatusBadge');
  const statusText = document.getElementById('statusText');
  const usbCount = document.getElementById('usbCount');
  const bleCount = document.getElementById('bleCount');
  
  const rawCheckbox = document.getElementById('rawCheckbox');
  const noAckCheckbox = document.getElementById('noAckCheckbox');

  const typeInput = document.getElementById('typeInput');
  const typeBtn = document.getElementById('typeBtn');
  const rawCmdInput = document.getElementById('rawCmdInput');
  const sendRawBtn = document.getElementById('sendRawBtn');
  
  const jigglerBtn = document.getElementById('jigglerBtn');
  const jigglerStatus = document.getElementById('jigglerStatus');
  
  const vibrateBtn = document.getElementById('vibrateBtn');
  const vibrateDuration = document.getElementById('vibrateDuration');
  const vibrateVal = document.getElementById('vibrateVal');
  
  const bleNameInput = document.getElementById('bleNameInput');
  const setBleNameBtn = document.getElementById('setBleNameBtn');

  const macroSlotsGrid = document.getElementById('macroSlotsGrid');
  const refreshMacrosBtn = document.getElementById('refreshMacrosBtn');

  const logConsole = document.getElementById('logConsole');
  const clearLogBtn = document.getElementById('clearLogBtn');

  let isConnected = false;
  let isJigglerActive = false;
  const loadingLabels = new WeakMap();

  // Initialize
  initMacroSlots();
  performScan();
  checkStatus();
  setInterval(checkStatus, 3000);

  // Helper for Button Loader States
  function setButtonLoading(btn, isLoading, loadingText) {
    if (!btn) return;
    btn.disabled = isLoading;
    btn.toggleAttribute('data-loading', isLoading);
    if (isLoading) {
      loadingLabels.set(btn, getTextSource(btn));
      setText(btn, loadingText);
    } else {
      setText(btn, loadingLabels.get(btn));
      loadingLabels.delete(btn);
    }
  }

  // Logger
  function log(msg, type = 'info', values) {
    const entry = document.createElement('div');
    entry.className = `log-entry log-${type}`;
    const timestamp = new Date().toLocaleTimeString(document.documentElement.lang);
    entry.textContent = `[${timestamp}] ${translate(msg, values)}`;
    logConsole.appendChild(entry);
    logConsole.scrollTop = logConsole.scrollHeight;
  }

  clearLogBtn.addEventListener('click', () => {
    logConsole.innerHTML = '';
  });

  // Helper to get active mode flags
  function getModeFlags() {
    return {
      raw: rawCheckbox ? rawCheckbox.checked : false,
      no_ack: noAckCheckbox ? noAckCheckbox.checked : false,
    };
  }

  function escapeTypeCommandText(value) {
    return value.replace(/\\/g, '\\\\').replace(/"/g, '\\"');
  }

  // Scan Devices
  async function performScan() {
    log('Scanning for BLE devices & USB Serial ports...', 'info');
    setButtonLoading(scanBtn, true, 'Scanning...');
    try {
      const res = await fetch('/api/scan?timeout=2.5');
      const data = await res.json();
      
      portSelect.innerHTML = '';
      const serials = data.serial_ports || [];
      const bles = data.ble_devices || [];

      setText(usbCount, "USB: {count} found", { count: serials.length });
      setText(bleCount, "BLE: {count} found", { count: bles.length });

      if (bles.length === 0 && serials.length === 0) {
        const opt = document.createElement('option');
        opt.value = '';
        setText(opt, 'No Rubber Otter devices found');
        portSelect.appendChild(opt);
      } else {
        // Add BLE devices first
        bles.forEach(d => {
          const opt = document.createElement('option');
          opt.value = `ble:${d.address}`;
          const matchLabel = d.is_target ? ' * [MATCH - BLE]' : '';
          opt.textContent = `BLE: ${d.name} (${d.address})${matchLabel}`;
          portSelect.appendChild(opt);
        });

        // Add Serial ports
        serials.forEach(p => {
          const opt = document.createElement('option');
          opt.value = `serial:${p.device}`;
          const matchLabel = p.candidate ? ` * [${p.board}]` : '';
          opt.textContent = `Serial: ${p.device}${matchLabel}`;
          portSelect.appendChild(opt);
        });
      }
      log(`Scan complete. Found {ble} BLE devices and {usb} USB serial ports.`, 'success', { ble: bles.length, usb: serials.length });
    } catch (err) {
      log(`Scan error: {detail}`, 'error', { detail: err.message });
    } finally {
      setButtonLoading(scanBtn, false);
    }
  }

  scanBtn.addEventListener('click', performScan);

  // Check Status
  async function checkStatus() {
    try {
      const res = await fetch('/api/status');
      const data = await res.json();
      isConnected = data.connected;

      if (isConnected) {
        connectionStatusBadge.className = 'status-badge status-connected';
        setText(statusText, data.target ? 'Connected ({target})' : 'Connected (Device)', { target: data.target });
        if (!connectBtn.disabled) {
          setText(connectBtn, 'Disconnect');
          connectBtn.className = 'btn btn-secondary';
        }
      } else {
        connectionStatusBadge.className = 'status-badge status-disconnected';
        setText(statusText, 'Disconnected');
        if (!connectBtn.disabled) {
          setText(connectBtn, 'Connect');
          connectBtn.className = 'btn btn-primary';
        }
      }
    } catch (e) {
      // quiet poll failure
    }
  }

  // Connect / Disconnect
  connectBtn.addEventListener('click', async () => {
    if (isConnected) {
      log('Disconnecting from device...', 'info');
      setButtonLoading(connectBtn, true, 'Disconnecting...');
      try {
        await fetch('/api/disconnect', { method: 'POST' });
        await checkStatus();
      } finally {
        setButtonLoading(connectBtn, false);
        setText(connectBtn, 'Connect');
        connectBtn.className = 'btn btn-primary';
      }
    } else {
      const selectedVal = portSelect.value;
      let bodyData = getModeFlags();

      if (selectedVal.startsWith('ble:')) {
        bodyData.ble_address = selectedVal.replace('ble:', '');
        log(`Connecting to BLE device: {address}...`, 'info', { address: bodyData.ble_address });
      } else if (selectedVal.startsWith('serial:')) {
        bodyData.port = selectedVal.replace('serial:', '');
        log(`Connecting to Serial port: {port}...`, 'info', { port: bodyData.port });
      } else {
        log(`Connecting via BLE auto-detection...`, 'info');
      }

      setButtonLoading(connectBtn, true, 'Connecting...');
      try {
        const res = await fetch('/api/connect', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(bodyData),
        });
        const data = await res.json();
        if (data.success) {
          log(`Connected to {target} successfully!`, 'success', { target: data.target });
          await checkStatus();
        } else {
          log(`Connection failed: {detail}`, 'error', { detail: data.error });
        }
      } catch (err) {
        log(`Connection error: {detail}`, 'error', { detail: err.message });
      } finally {
        setButtonLoading(connectBtn, false);
      }
    }
  });

  // Send Command Helper
  async function sendCmd(cmdStr) {
    const modeFlags = getModeFlags();
    const modeInfo = modeFlags.raw ? ' [RAW]' : '';
    log(`Executing{mode}: '{command}'...`, 'info', { mode: modeInfo, command: cmdStr });

    try {
      const res = await fetch('/api/send', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ cmd: cmdStr, ...modeFlags }),
      });
      const data = await res.json();
      if (data.success) {
        const note = data.note ? ` (${data.note})` : '';
        log(`[ACK] ACK Received!{note} (Seq: {seq}, Status: {status})`, 'success', { note, seq: data.seq, status: data.status || 1 });
        checkStatus();
        return true;
      } else {
        log(`[ERROR] Command failed: {detail}`, 'error', { detail: data.error || 'No ACK' });
        return false;
      }
    } catch (err) {
      log(`[ERROR] Execution error: {detail}`, 'error', { detail: err.message });
      return false;
    }
  }

  // Execute Typing
  typeBtn.addEventListener('click', async () => {
    const text = typeInput.value;
    if (!text) return;
    setButtonLoading(typeBtn, true, 'Executing...');
    try {
      const escaped = escapeTypeCommandText(text);
      await sendCmd(`type "${escaped}"`);
    } finally {
      setButtonLoading(typeBtn, false);
    }
  });

  // Typing Examples Preset Buttons
  document.querySelectorAll('.type-example-btn').forEach(btn => {
    btn.addEventListener('click', async () => {
      const textToType = btn.getAttribute('data-type');
      if (textToType) {
        typeInput.value = textToType;
        setButtonLoading(btn, true, 'Typing...');
        try {
          const escaped = escapeTypeCommandText(textToType);
          await sendCmd(`type "${escaped}"`);
        } finally {
          setButtonLoading(btn, false);
        }
      }
    });
  });

  // Send Raw Frame
  sendRawBtn.addEventListener('click', async () => {
    const cmd = rawCmdInput.value.trim();
    if (!cmd) return;
    setButtonLoading(sendRawBtn, true, 'Sending...');
    try {
      await sendCmd(cmd);
    } finally {
      setButtonLoading(sendRawBtn, false);
    }
  });

  // Command Examples Preset Buttons
  document.querySelectorAll('.cmd-example-btn').forEach(btn => {
    btn.addEventListener('click', async () => {
      const cmdStr = btn.getAttribute('data-cmd');
      if (cmdStr) {
        rawCmdInput.value = cmdStr;
        setButtonLoading(btn, true, 'Sending...');
        try {
          await sendCmd(cmdStr);
        } finally {
          setButtonLoading(btn, false);
        }
      }
    });
  });

  // Jiggler Toggle
  jigglerBtn.addEventListener('click', async () => {
    const ok = await sendCmd('jiggler toggle');
    if (ok) {
      isJigglerActive = !isJigglerActive;
      setText(jigglerStatus, isJigglerActive ? 'ACTIVE' : 'OFF');
      jigglerBtn.style.borderColor = isJigglerActive ? 'var(--accent-green)' : 'var(--border-color)';
    }
  });

  // Vibration
  vibrateDuration.addEventListener('input', () => {
    vibrateVal.textContent = vibrateDuration.value;
  });

  vibrateBtn.addEventListener('click', () => {
    const dur = vibrateDuration.value;
    sendCmd(`vibrate ${dur}`);
  });

  // Mouse Controls
  document.querySelectorAll('.mouse-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const action = btn.getAttribute('data-action');
      if (action === 'click') {
        const button = btn.getAttribute('data-btn');
        fetch('/api/mouse', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ action: 'click', button, ...getModeFlags() }),
        });
        log(`Triggered Mouse Click: {button}`, 'info', { button });
      } else if (action === 'wheel') {
        const wheel = parseInt(btn.getAttribute('data-val') || '1');
        fetch('/api/mouse', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ action: 'wheel', wheel, ...getModeFlags() }),
        });
        log(`Triggered Mouse Wheel: {wheel}`, 'info', { wheel });
      }
    });
  });

  // Keyboard Shortcuts
  document.querySelectorAll('.key-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const cmd = btn.getAttribute('data-cmd');
      sendCmd(cmd);
    });
  });

  // BLE Name Config
  if (setBleNameBtn) {
    setBleNameBtn.addEventListener('click', async () => {
      const newName = bleNameInput.value.trim();
      if (newName) {
        setButtonLoading(setBleNameBtn, true, 'Updating...');
        try {
          await sendCmd(`ble name "${newName}"`);
        } finally {
          setButtonLoading(setBleNameBtn, false);
        }
      }
    });
  }

  // Macro Reload
  if (refreshMacrosBtn) {
    refreshMacrosBtn.addEventListener('click', async () => {
      log('Fetching EEPROM macros from device...', 'info');
      setButtonLoading(refreshMacrosBtn, true, 'Loading...');
      try {
        await sendCmd('macro list');
      } finally {
        setButtonLoading(refreshMacrosBtn, false);
      }
    });
  }

  // Macro Slots Setup
  function initMacroSlots() {
    const editHint = 'Click Edit to configure...';
    const slots = ['m0', 'm1', 'm2', 'm3', 'm4', 'm5'];
    const presetMacros = {
      m0: 'vibrate 150 && type "Hello Otter\\n"',
      m1: 'press GUI space && delay 150 && type "terminal\\n"',
    };
    macroSlotsGrid.innerHTML = '';

    slots.forEach(slot => {
      const card = document.createElement('div');
      card.className = 'macro-slot-card';
      const defaultBody = presetMacros[slot] || editHint;
      card.innerHTML = `
        <div class="macro-slot-title">Macro Slot ${slot}</div>
        <div class="macro-slot-body code-font" id="body_${slot}">${defaultBody}</div>
        <div class="macro-slot-actions">
          <button class="btn btn-sm btn-outline run-macro-btn" data-slot="${slot}">Run</button>
          <button class="btn btn-sm btn-secondary edit-macro-btn" data-slot="${slot}">Edit</button>
        </div>
      `;
      setText(card.querySelector('.macro-slot-title'), 'Macro Slot {slot}', { slot });
      setText(card.querySelector('.macro-slot-body'), defaultBody);
      setText(card.querySelector('.run-macro-btn'), 'Run');
      setText(card.querySelector('.edit-macro-btn'), 'Edit');
      macroSlotsGrid.appendChild(card);
    });

    document.querySelectorAll('.run-macro-btn').forEach(btn => {
      btn.addEventListener('click', async () => {
        const slot = btn.getAttribute('data-slot');
        setButtonLoading(btn, true, 'Running...');
        try {
          await sendCmd(`macro run ${slot}`);
        } finally {
          setButtonLoading(btn, false);
        }
      });
    });

    document.querySelectorAll('.edit-macro-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        const slot = btn.getAttribute('data-slot');
        const bodyEl = document.getElementById(`body_${slot}`);
        const currentBody = getTextSource(bodyEl) === editHint ? '' : bodyEl.textContent;
        const newCmd = prompt(translate('Enter command sequence for macro slot {slot}:', { slot }), currentBody);
        if (newCmd !== null) {
          if (newCmd) {
            setText(bodyEl, '{body}', { body: newCmd });
          } else {
            setText(bodyEl, 'Empty');
          }
          sendCmd(`macro define ${slot} {${newCmd}}`);
        }
      });
    });
  }
});
