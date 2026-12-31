const text =
  /^(md|markdown|txt|log|csv|tsv|json|jsonl|ipynb|sha256|py|r|[cm]?[jt]s|[jt]sx|sh|bash|c|h|cpp|hpp|cc|java|sql|yaml|yml|toml|ini|xml|tex|bib|diff|patch)$/;
const images = /^(png|jpe?g|webp|gif|avif)$/;
const arxivHosts = new Set(["arxiv.org", "www.arxiv.org", "export.arxiv.org"]);
const arxivPdfPath =
  /^\/pdf\/(?:\d{4}\.\d{4,5}|[a-z][\w.-]*\/\d{7})(?:v\d+)?(?:\.pdf)?$/i;
export const maxTextBytes = 1024 * 1024;

export function decodeTextBytes(bytes, { fatal = true } = {}) {
  const view = bytes instanceof Uint8Array ? bytes : new Uint8Array(bytes);
  if (view.length >= 2 && view[0] === 0xff && view[1] === 0xfe) {
    return new TextDecoder("utf-16le", { fatal }).decode(view);
  }
  if (view.length >= 2 && view[0] === 0xfe && view[1] === 0xff) {
    return new TextDecoder("utf-16be", { fatal }).decode(view);
  }
  return new TextDecoder("utf-8", { fatal }).decode(view);
}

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
  const info =
    arxivHosts.has(hostname.toLowerCase()) && arxivPdfPath.test(pathname)
      ? { ext: "pdf", kind: "pdf" }
      : fileType(name);
  return { name, raw, ...info };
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
