import turkish from "./tr.js";

const key = "rubberotter.language";
const attributes = ["aria-label", "placeholder", "title"];
const messages = new WeakMap();
let language = "en";

export function translate(source, values = {}) {
  const template = language === "tr" && Object.hasOwn(turkish, source)
    ? turkish[source]
    : source;
  return template.replace(/\{(\w+)\}/g, (token, name) => Object.hasOwn(values, name) ? values[name] : token);
}

export function getTextSource(element) {
  return messages.get(element)?.source ?? element.textContent.trim().replace(/\s+/g, " ");
}

export function setText(element, source, values) {
  if (!element) return;
  messages.set(element, { source, values });
  element.setAttribute("data-i18n", "");
  const content = translate(source, values);
  if (element.textContent !== content) element.textContent = content;
}

export function initLanguage() {
  const control = document.querySelector("[data-language]");
  if (!control) return;

  const attributeMessages = new WeakMap();
  function apply(value) {
    language = value;
    document.documentElement.lang = value;
    for (const element of document.querySelectorAll("[data-i18n]")) {
      const message = messages.get(element) ?? {
        source: getTextSource(element),
      };
      setText(element, message.source, message.values);
    }
    for (const attribute of attributes) {
      for (const element of document.querySelectorAll(`[data-i18n-${attribute}]`)) {
        const sources = attributeMessages.get(element) ?? {};
        sources[attribute] ??= element.getAttribute(`data-i18n-${attribute}`) || element.getAttribute(attribute);
        attributeMessages.set(element, sources);
        element.setAttribute(attribute, translate(sources[attribute]));
      }
    }
  }

  let saved;
  try {
    saved = localStorage.getItem(key);
  } catch {
    // Browser storage can be blocked for this origin.
  }
  const preferred = navigator.language?.toLowerCase().split("-")[0];
  control.value = ["en", "tr"].includes(saved) ? saved : preferred === "tr" ? "tr" : "en";
  apply(control.value);

  control.addEventListener("change", () => {
    apply(control.value);
    try {
      localStorage.setItem(key, control.value);
    } catch {
      // The preference still applies to this page.
    }
  });
}
