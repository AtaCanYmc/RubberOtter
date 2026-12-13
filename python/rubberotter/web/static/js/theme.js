(() => {
  const key = "rubberotter.theme";
  const system = window.matchMedia("(prefers-color-scheme: dark)");
  let mode = "system";
  try {
    const saved = localStorage.getItem(key);
    if (saved === "light" || saved === "dark") mode = saved;
  } catch {
    // Browser storage can be blocked for this origin.
  }

  function apply() {
    document.documentElement.dataset.theme =
      mode === "system" ? (system.matches ? "dark" : "light") : mode;
  }

  apply();
  system.addEventListener("change", apply);
  document.addEventListener("DOMContentLoaded", () => {
    const control = document.querySelector("[data-theme-control]");
    if (!control) return;
    control.value = mode;
    control.addEventListener("change", () => {
      mode = control.value;
      apply();
      try {
        localStorage.setItem(key, mode);
      } catch {
        // The preference still applies to this page.
      }
    });
  });
})();
