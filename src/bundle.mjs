import { zipSync, strToU8 } from "fflate";
export function manifest(files) {
  const seen = new Set();
  return files.map((f, i) => {
    const name = f.name
      .normalize("NFC")
      .replace(/[\x00-\x1f<>:"/\\|?*#%\[\]()`]/g, "_")
      .replace(/[. ]+$/g, "");
    const safe = String(i + 1).padStart(2, "0") + "-" + (name || "file");
    if (seen.has(safe)) throw Error("重复附件名");
    seen.add(safe);
    return { file: f, path: "evidence/" + safe };
  });
}
export function markdown(text, items) {
  return items.length
    ? text +
        "\n\n## 证据附件\n\n" +
        items
          .map(
            ({ file, path }) =>
              "- [" +
              path.slice(9) +
              "](" +
              path.split("/").map(encodeURIComponent).join("/") +
              ") · " +
              file.size +
              " bytes",
          )
          .join("\n")
    : text;
}
export async function pack(folder, text, items) {
  const root = "submissions/" + folder + "/";
  const files = { [root + "README.md"]: strToU8(text) };
  for (const { file, path } of items)
    files[root + path] = new Uint8Array(await file.arrayBuffer());
  return zipSync(files, { level: 0 });
}
