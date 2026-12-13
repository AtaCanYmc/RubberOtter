/**
 * Keyboard navigation, Invoker Command copy buttons, interactive PCB hotspots,
 * and click-to-load YouTube facade (zero third-party cookies on initial paint).
 */

import { setText, translate } from "./i18n.js";

export function wireTablistKeyboard(container, onSelect, doc = document) {
  if (!container) return;
  container.addEventListener("keydown", (e) => {
    const tabs = Array.from(container.querySelectorAll('[role="tab"]'));
    const current = tabs.indexOf(doc.activeElement);
    if (current === -1) return;

    let next = -1;
    if (e.key === "ArrowRight") next = (current + 1) % tabs.length;
    else if (e.key === "ArrowLeft") next = (current - 1 + tabs.length) % tabs.length;
    else if (e.key === "Home") next = 0;
    else if (e.key === "End") next = tabs.length - 1;

    if (next !== -1) {
      e.preventDefault();
      tabs[next].focus();
      if (typeof tabs[next].scrollIntoView === "function") {
        tabs[next].scrollIntoView({ block: "nearest", inline: "nearest" });
      }
      onSelect(tabs[next]);
    }
  });
}

export function initHotspots({ doc = document, pcbCard, motionQuery }) {
  const hotspotStatus = doc.getElementById("hotspotStatus");
  const hotspotDetail = doc.getElementById("hotspotDetail");
  const DEFAULT_HOTSPOT_DETAIL = "Hover or focus a hardware block to inspect signal path.";

  if (pcbCard) {
    pcbCard.addEventListener("mousemove", (e) => {
      if (!motionQuery || !motionQuery.matches) return;
      const rect = pcbCard.getBoundingClientRect();
      const x = (e.clientX - rect.left) / rect.width - 0.5;
      const y = (e.clientY - rect.top) / rect.height - 0.5;
      pcbCard.style.transform = `perspective(900px) rotateY(${x * 6}deg) rotateX(${-y * 6}deg)`;
    });
    pcbCard.addEventListener("mouseleave", () => {
      pcbCard.style.transform = "";
    });
  }

  function showHotspot(el) {
    if (hotspotStatus) {
      setText(hotspotStatus, el.dataset.name);
      hotspotStatus.style.color = "var(--accent)";
    }
    setText(hotspotDetail, el.dataset.detail);
  }

  function resetHotspot() {
    if (hotspotStatus) {
      setText(hotspotStatus, "INSPECT MODULE");
      hotspotStatus.style.color = "var(--muted)";
    }
    setText(hotspotDetail, DEFAULT_HOTSPOT_DETAIL);
  }

  doc.querySelectorAll(".hotspot").forEach((el) => {
    el.addEventListener("mouseenter", () => showHotspot(el));
    el.addEventListener("mouseleave", resetHotspot);
    el.addEventListener("focus", () => showHotspot(el));
    el.addEventListener("blur", resetHotspot);
  });
}

export function initCopyButtons({ doc = document, nav = navigator, win = window } = {}) {
  const copyTimers = new WeakMap();
  let lastAnnouncement = "";

  function reportCopy(button, ok) {
    const tip = button.nextElementSibling;
    clearTimeout(copyTimers.get(button));
    button.removeAttribute("data-copied");
    button.removeAttribute("data-failed");
    let message = translate(ok ? "Copied" : "Copy failed");
    if (message === lastAnnouncement) message += "\u00A0";
    lastAnnouncement = message;
    if (tip) tip.textContent = "";
    void button.offsetWidth;
    button.setAttribute(ok ? "data-copied" : "data-failed", "");
    const announce = () => {
      if (tip) tip.textContent = message;
    };
    if (typeof win.requestAnimationFrame === "function") win.requestAnimationFrame(announce);
    else announce();
    copyTimers.set(
      button,
      setTimeout(() => {
        button.removeAttribute("data-copied");
        button.removeAttribute("data-failed");
        if (tip) tip.textContent = "";
      }, 2000)
    );
  }

  async function copyTarget(button, target) {
    const text = (target.innerText || target.textContent || "").trim();
    if (!text) return;
    try {
      await nav.clipboard.writeText(text);
      reportCopy(button, true);
    } catch {
      reportCopy(button, false);
    }
  }

  doc.addEventListener(
    "command",
    (event) => {
      if (event.command === "--copy") copyTarget(event.source, event.target);
    },
    true
  );

  if (!("CommandEvent" in win)) {
    doc.addEventListener("click", (event) => {
      const button = event.target?.closest?.('button[command="--copy"]');
      if (!button) return;
      const target = doc.getElementById(button.getAttribute("commandfor"));
      if (target) copyTarget(button, target);
    });
  }
}

export function initClickToLoadVideo({ doc = document } = {}) {
  const container = doc.getElementById("ytFacade");
  const btn = doc.getElementById("ytFacadeBtn");
  if (!container || !btn) return;

  btn.addEventListener("click", () => {
    const videoId = btn.dataset.videoId || "ODv8zLot6Ss";
    const iframe = doc.createElement("iframe");
    iframe.setAttribute("src", `https://www.youtube-nocookie.com/embed/${videoId}?autoplay=1`);
    const title = "RubberOtter Platform Walkthrough Video";
    iframe.setAttribute("title", translate(title));
    iframe.setAttribute("data-i18n-title", title);
    iframe.setAttribute(
      "allow",
      "accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
    );
    iframe.setAttribute("allowfullscreen", "");
    iframe.style.width = "100%";
    iframe.style.height = "100%";
    iframe.style.border = "0";
    container.innerHTML = "";
    container.appendChild(iframe);
  });
}
