/**
 * GitHub Releases service with caching, rate-limit handling, offline fallback,
 * and fail-closed SHA-256 firmware verification.
 */

import {
  checkBoardCompatibility,
  computeSha256Hex,
  parseIntelHex,
  parseSha256Sums,
  selectReleaseHexAsset,
} from "./verification.js";

export const REPO = "AtaCanYmc/RubberOtter";
export const CACHE_KEY = "rubberotter_latest_release_v1";
export const CACHE_TTL_MS = 10 * 60 * 1000;

/** Release Please tags look like "rubber-otter-v1.8.0"; show only the version. */
export function versionLabel(tagName) {
  return String(tagName).replace(/^rubber-otter-/, "");
}

export function summarizeRelease(data, { fromCache = false, rateLimited = false, offline = false, reason = "" } = {}) {
  const assets = Array.isArray(data?.assets) ? data.assets : [];
  const hexAssets = assets.filter((a) => a && typeof a.name === "string" && a.name.endsWith(".hex"));
  return {
    tagName: data?.tag_name || "latest",
    publishedAt: data?.published_at ? new Date(data.published_at).toISOString().slice(0, 10) : "Unknown",
    htmlUrl: data?.html_url || `https://github.com/${REPO}/releases`,
    assets,
    hexAssets,
    hasChecksums: assets.some((a) => a && a.name === "SHA256SUMS-firmware.txt"),
    hasSigstore: assets.some((a) => a && a.name === "SHA256SUMS-firmware.txt.sigstore.json"),
    hasSbom: assets.some((a) => a && a.name === "rubberotter-sbom.spdx.json"),
    fromCache,
    rateLimited,
    offline,
    reason,
  };
}

function readCache(storage) {
  if (!storage || typeof storage.getItem !== "function") return null;
  try {
    const raw = storage.getItem(CACHE_KEY);
    if (!raw) return null;
    return JSON.parse(raw);
  } catch {
    return null;
  }
}

function writeCache(storage, data, now) {
  if (!storage || typeof storage.setItem !== "function") return;
  try {
    storage.setItem(CACHE_KEY, JSON.stringify({ savedAt: now, data }));
  } catch {
    // Ignore quota/private-mode storage errors
  }
}

export async function fetchLatestRelease({
  fetchImpl = globalThis.fetch,
  storage = typeof globalThis.localStorage !== "undefined" ? globalThis.localStorage : null,
  now = Date.now(),
  bypassCache = false,
} = {}) {
  const cached = readCache(storage);
  if (!bypassCache && cached && now - cached.savedAt < CACHE_TTL_MS && cached.data) {
    return summarizeRelease(cached.data, { fromCache: true });
  }

  try {
    const res = await fetchImpl(`https://api.github.com/repos/${REPO}/releases/latest`);
    if (!res.ok) {
      const remaining = typeof res.headers?.get === "function" ? res.headers.get("x-ratelimit-remaining") : null;
      const rateLimited = res.status === 403 || res.status === 429 || remaining === "0";
      if (cached && cached.data) {
        return summarizeRelease(cached.data, {
          fromCache: true,
          rateLimited,
          reason: rateLimited ? "GitHub API rate limit reached; showing cached release." : `HTTP ${res.status}`,
        });
      }
      return summarizeRelease(null, {
        offline: !rateLimited,
        rateLimited,
        reason: rateLimited
          ? "GitHub API rate limit reached. Load a local .hex file or retry later."
          : `Release API HTTP ${res.status}`,
      });
    }
    const data = await res.json();
    writeCache(storage, data, now);
    return summarizeRelease(data, { fromCache: false });
  } catch (err) {
    if (cached && cached.data) {
      return summarizeRelease(cached.data, {
        fromCache: true,
        offline: true,
        reason: "Offline; showing cached release metadata.",
      });
    }
    return summarizeRelease(null, {
      offline: true,
      reason: err instanceof Error ? err.message : "Network unavailable (offline mode).",
    });
  }
}

export async function verifyReleaseFirmware({
  boardKey,
  release,
  fetchImpl = globalThis.fetch,
  cryptoObj = globalThis.crypto,
  onWarn = () => {},
}) {
  const assets = Array.isArray(release?.assets) ? release.assets : [];
  const match = selectReleaseHexAsset(assets, boardKey);
  if (!match) {
    throw new Error(
      `No compatible .hex asset found for ${boardKey.toUpperCase()} in release ${release?.tagName || "latest"}.`
    );
  }

  const hexRes = await fetchImpl(match.browser_download_url);
  if (!hexRes.ok) {
    throw new Error(`Asset download HTTP ${hexRes.status}`);
  }
  const rawBytes = new Uint8Array(await hexRes.arrayBuffer());
  const parsedBin = parseIntelHex(new TextDecoder().decode(rawBytes));
  const actualSha256 = await computeSha256Hex(rawBytes, cryptoObj);

  let sumsSha256 = null;
  const sumsAsset = assets.find((a) => a && a.name === "SHA256SUMS-firmware.txt");
  if (sumsAsset && sumsAsset.browser_download_url) {
    try {
      const sumsRes = await fetchImpl(sumsAsset.browser_download_url);
      if (sumsRes.ok) {
        const sumsMap = parseSha256Sums(await sumsRes.text());
        sumsSha256 = sumsMap.get(match.name) || null;
      }
    } catch {
      onWarn("Could not fetch SHA256SUMS-firmware.txt in-browser; falling back to GitHub API asset digest.");
    }
  }

  let apiSha256 = null;
  if (typeof match.digest === "string" && match.digest.toLowerCase().startsWith("sha256:")) {
    apiSha256 = match.digest.slice(7).trim().toLowerCase();
  }

  if (sumsSha256 && apiSha256 && sumsSha256 !== apiSha256) {
    throw new Error("Checksum source conflict between SHA256SUMS-firmware.txt and GitHub API digest.");
  }

  const expectedSha256 = sumsSha256 || apiSha256;
  if (!expectedSha256) {
    throw new Error(`No SHA-256 checksum metadata available for ${match.name}; refusing unverified remote image.`);
  }
  if (actualSha256 !== expectedSha256) {
    throw new Error(
      `SHA-256 mismatch for ${match.name}: expected ${expectedSha256.slice(0, 16)}..., got ${actualSha256.slice(0, 16)}...`
    );
  }

  return {
    binary: parsedBin,
    meta: {
      name: match.name,
      tagName: release?.tagName || "latest",
      source: "release",
      sha256: actualSha256,
      checksumVerified: true,
      sigstorePresent: Boolean(release?.hasSigstore),
      sbomPresent: Boolean(release?.hasSbom),
      boardCheck: checkBoardCompatibility(match.name, boardKey),
    },
  };
}
