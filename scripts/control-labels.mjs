import { parse } from "parse5";

const attr = (node, name) => node.attrs?.find((a) => a.name === name)?.value;
const check = new Set(["input", "select", "textarea"]);
const labelable = new Set([...check, "button", "meter", "output", "progress"]);
const type = (node) => attr(node, "type")?.toLowerCase();
function* walk(node) {
  for (const child of node.childNodes ?? []) {
    if (!child.tagName) continue;
    yield child;
    yield* walk(child);
  }
}

const hidden = (node) =>
  attr(node, "hidden") !== undefined ||
  attr(node, "aria-hidden")?.toLowerCase() === "true";
const imageAlt = (node) =>
  node.tagName === "input" &&
  type(node) === "image" &&
  attr(node, "alt")?.trim();

// A directly referenced button can name another control. Its text must not
// leak into an enclosing label, nor may option text or form values do so.
function hasText(node, reference) {
  if (node.nodeName === "#text") return !!node.value.trim();
  // parse5 uses scripting mode, so noscript fallback text is not displayed.
  if (["style", "script", "datalist", "noscript"].includes(node.tagName))
    return false;
  // A hidden IDREF target can supply text, unlike decorative descendants
  // of an otherwise visible label.
  if (hidden(node) && !(reference && hidden(reference))) return false;
  if (
    node === reference &&
    (attr(node, "aria-label")?.trim() || imageAlt(node))
  )
    return true;
  if (
    labelable.has(node.tagName) &&
    !(node === reference && node.tagName === "button")
  )
    return false;
  if (
    attr(node, "role")?.trim().toLowerCase() === "img" &&
    attr(node, "aria-label")?.trim()
  )
    return true;
  if (node.tagName === "img") return !!attr(node, "alt")?.trim();
  return node.childNodes?.some((child) => hasText(child, reference));
}

// Check static label associations, not the full computed accessibility tree.
export function inspectControls(html) {
  const nodes = [...walk(parse(html))];
  const ids = new Map();
  const duplicateIds = new Set();
  const labelled = new Set();
  const canLabel = (node) =>
    labelable.has(node.tagName) &&
    !(node.tagName === "input" && type(node) === "hidden");
  for (const node of nodes) {
    const id = attr(node, "id");
    if (!id) continue;
    // Both label[for] and IDREFs resolve to the first element in tree order.
    if (ids.has(id)) duplicateIds.add(id);
    else ids.set(id, node);
  }
  for (const label of nodes) {
    if (label.tagName !== "label") continue;
    const id = attr(label, "for");
    const children = [...walk(label)];
    const target = id === undefined ? children.find(canLabel) : ids.get(id);
    if (!target || !canLabel(target)) continue;
    // A hidden group may be revealed with its control (e.g. privacy consent).
    if (hidden(label) && !children.includes(target)) continue;
    if (label.childNodes.some((child) => hasText(child))) labelled.add(target);
  }
  const unnamed = nodes
    .filter((node) => {
      if (!check.has(node.tagName) || !canLabel(node)) return false;
      if (
        node.tagName === "input" &&
        ["button", "submit", "reset"].includes(type(node))
      )
        return false;
      if (
        labelled.has(node) ||
        imageAlt(node) ||
        attr(node, "aria-label")?.trim() ||
        attr(node, "title")?.trim()
      )
        return false;
      const refs = attr(node, "aria-labelledby")?.split(/\s+/) ?? [];
      return !refs.some((id) => {
        const target = ids.get(id);
        return target && hasText(target, target);
      });
    })
    .map(
      (node) =>
        node.tagName +
        (attr(node, "id")
          ? "#" + attr(node, "id")
          : attr(node, "name")
            ? "[name=" + attr(node, "name") + "]"
            : ""),
    );
  return { unnamed, duplicateIds: [...duplicateIds] };
}

export function unnamedControls(html) {
  return inspectControls(html).unnamed;
}
