export const STARS_CACHE_KEY = "pb:stars:stlin256/paper-broadside";
export const STARS_CACHE_TTL_MS = 5 * 60 * 1000;

export function parseStarText(value) {
  if (typeof value === "number") {
    return Number.isSafeInteger(value) && value >= 0
      ? value.toLocaleString("en-US")
      : null;
  }
  if (typeof value !== "string") return null;
  const text = value.trim();
  if (/^\d+(?:,\d{3})*$/.test(text)) {
    const count = Number(text.replaceAll(",", ""));
    return Number.isSafeInteger(count) && count >= 0
      ? count.toLocaleString("en-US")
      : null;
  }
  if (/^\d+(?:\.\d+)?[kMGT]$/i.test(text)) return text;
  return null;
}

export function extractStarDisplay(data, backup) {
  if (!data || typeof data !== "object") return null;
  if (backup) {
    return typeof data.message === "string"
      ? parseStarText(data.message)
      : null;
  }
  return typeof data.stargazers_count === "number"
    ? parseStarText(data.stargazers_count)
    : null;
}

export function readStarCache(
  storage,
  now = Date.now(),
  ttlMs = STARS_CACHE_TTL_MS,
  key = STARS_CACHE_KEY,
) {
  try {
    const raw = storage?.getItem(key);
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    if (!parsed || typeof parsed !== "object") return null;
    const text = parseStarText(parsed.text);
    if (
      !text ||
      typeof parsed.source !== "string" ||
      !parsed.source.trim() ||
      !Number.isFinite(parsed.at)
    ) {
      return null;
    }
    const age = now - parsed.at;
    if (age < 0 || age >= ttlMs) return null;
    return { text, source: parsed.source, at: parsed.at };
  } catch {
    return null;
  }
}

export function writeStarCache(storage, entry, key = STARS_CACHE_KEY) {
  try {
    storage?.setItem(key, JSON.stringify(entry));
  } catch {
    // Ignore storage quota or privacy-mode errors.
  }
}
