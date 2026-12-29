const text =
  /^(md|markdown|txt|log|csv|tsv|json|jsonl|py|r|[cm]?[jt]s|[jt]sx|sh|bash|c|h|cpp|hpp|cc|java|sql|yaml|yml|toml|ini|xml|tex|bib|diff|patch)$/;
const images = /^(png|jpe?g|webp|gif|avif)$/;
export const maxTextBytes = 1024 * 1024;

export function fileType(name) {
  const ext = name.match(/\.([a-z0-9]+)$/i)?.[1].toLowerCase() || "";
  const kind = text.test(ext)
    ? "text"
    : images.test(ext)
      ? "image"
      : ext === "pdf"
        ? "pdf"
        : "link";
  return { ext, kind };
}

export function describe(url) {
  const { hostname, pathname } = new URL(url);
  let name = pathname.split("/").pop();
  try {
    name = decodeURIComponent(name);
  } catch {}
  const blob =
    hostname === "github.com" &&
    pathname.match(/^\/([^/]+\/[^/]+)\/blob\/(.+)$/);
  const raw = blob
    ? "https://raw.githubusercontent.com/" + blob[1] + "/" + blob[2]
    : url;
  return { name, raw, ...fileType(name) };
}

// A script can be registered as both code and an attachment. Keep the contributor's label.
export function filesFor(e) {
  const files = new Map();
  function add(url, label) {
    if (!url || files.has(url)) return;
    const { name, kind } = describe(url);
    files.set(url, { url, label: label || name, evidence: e.id, kind });
  }
  if (e.materials && describe(e.materials).kind !== "link")
    add(e.materials, "调查记录");
  for (const file of e.attachments || []) add(file.url, file.label);
  add(e.code, "检测代码");
  return [...files.values()];
}
