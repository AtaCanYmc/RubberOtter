import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";

import turkish from "../js/tr.js";

const SITE_DIR = path.resolve(import.meta.dirname, "..");
const INDEX_HTML = fs.readFileSync(path.join(SITE_DIR, "index.html"), "utf8");
const STYLES_CSS = fs.readFileSync(path.join(SITE_DIR, "styles.css"), "utf8");
const SITEMAP_XML = fs.readFileSync(path.join(SITE_DIR, "sitemap.xml"), "utf8");
const ROBOTS_TXT = fs.readFileSync(path.join(SITE_DIR, "robots.txt"), "utf8");

function hexToRgb(hex) {
  const clean = hex.replace("#", "");
  return [
    parseInt(clean.slice(0, 2), 16) / 255,
    parseInt(clean.slice(2, 4), 16) / 255,
    parseInt(clean.slice(4, 6), 16) / 255,
  ];
}

function relativeLuminance(hex) {
  const [r, g, b] = hexToRgb(hex).map((c) => (c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4)));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function contrastRatio(hex1, hex2) {
  const l1 = relativeLuminance(hex1);
  const l2 = relativeLuminance(hex2);
  return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
}

function extractCssVar(name, css) {
  const m = css.match(new RegExp(`${name}:\\s*(#[0-9a-fA-F]{6})`));
  assert.ok(m, `Missing CSS token ${name} in site/styles.css`);
  return m[1];
}

test("WCAG 2.2 AA structure: lang, skip link, landmarks, single h1, form labels, and ES module entrypoint", () => {
  assert.ok(INDEX_HTML.includes('<html lang="en">'), "Missing lang='en'");
  assert.ok(INDEX_HTML.includes('href="#main-content"'), "Missing skip-to-content link");
  assert.ok(INDEX_HTML.includes('<main id="main-content">'), "Missing main landmark");
  assert.ok(INDEX_HTML.includes("<header "), "Missing header landmark");
  assert.ok(INDEX_HTML.includes("<nav "), "Missing nav landmark");
  assert.ok(INDEX_HTML.includes("<footer "), "Missing footer landmark");
  assert.equal((INDEX_HTML.match(/<h1[\s>]/g) || []).length, 1, "Page must have exactly one <h1>");
  assert.ok(INDEX_HTML.includes('<script type="module" src="./app.js"></script>'), "Must load ES module app.js");
  assert.ok(INDEX_HTML.includes("x-release-please-version"), "Missing Release Please version marker");
  assert.ok(INDEX_HTML.includes('for="firmwareFile"') && INDEX_HTML.includes('id="firmwareFile"'), "Missing label for firmwareFile");
  assert.ok(INDEX_HTML.includes('for="wizBoardSelect"') && INDEX_HTML.includes('id="wizBoardSelect"'), "Missing label for wizBoardSelect");
});

for (const [name, selector] of [["dark", ":root"], ["light", ':root[data-theme="light"]']]) {
  test(`WCAG 2.2 AA primary text contrast in the ${name} theme`, () => {
    const start = STYLES_CSS.indexOf(`${selector} {`);
    assert.ok(start >= 0, `Missing ${name} theme`);
    const css = STYLES_CSS.slice(start, STYLES_CSS.indexOf("}", start));
    for (const [foreground, background] of [
      ["--text", "--bg"],
      ["--text", "--surface"],
      ["--muted", "--bg"],
      ["--muted", "--surface"],
      ["--accent", "--bg"],
      ["--accent-ink", "--accent"],
      ["--accent-ink", "--accent-hover"],
    ]) {
      const ratio = contrastRatio(extractCssVar(foreground, css), extractCssVar(background, css));
      assert.ok(ratio >= 4.5, `${foreground} on ${background} contrast < 4.5:1`);
    }
  });
}

test("Performance & SEO: custom domain atacanymc.com.tr/RubberOtter/, 1200x630 og-card.png, zero Google Fonts, click-to-load YouTube", () => {
  assert.ok(INDEX_HTML.includes('href="https://atacanymc.com.tr/RubberOtter/"'), "Canonical URL must use custom domain");
  assert.ok(INDEX_HTML.includes("https://atacanymc.com.tr/RubberOtter/og-card.png"), "OG/Twitter image must point to og-card.png");
  assert.ok(SITEMAP_XML.includes("https://atacanymc.com.tr/RubberOtter/"), "sitemap.xml must use custom domain");
  assert.ok(ROBOTS_TXT.includes("https://atacanymc.com.tr/RubberOtter/sitemap.xml"), "robots.txt must use custom domain");
  assert.ok(!INDEX_HTML.includes("fonts.googleapis.com"), "External Google Fonts link should be removed");
  assert.ok(!INDEX_HTML.includes("youtube.com/embed"), "YouTube iframe must be click-to-load only");

  const png = fs.readFileSync(path.join(SITE_DIR, "og-card.png"));
  assert.deepEqual(Array.from(png.subarray(0, 8)), [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);
  const width = png.readUInt32BE(16);
  const height = png.readUInt32BE(20);
  assert.equal(width, 1200, "og-card.png width must be 1200");
  assert.equal(height, 630, "og-card.png height must be 630");
});

test("every translatable string on the page has a Turkish translation", () => {
  const decode = (s) => s.replace(/&lt;/g, "<").replace(/&amp;/g, "&").replace(/\s+/g, " ").trim();
  const sources = [...INDEX_HTML.matchAll(/<\w+[^>]*\sdata-i18n(?=[\s>])[^>]*>([^<]*)</g)].map((m) => decode(m[1]));
  assert.ok(sources.length > 100);
  assert.deepEqual(sources.filter((source) => !Object.hasOwn(turkish, source)), []);
});
