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

// Check static label associations, not the full computed accessibility tree.
// Text inside a control (option labels, textarea values) isn't its own label.
function hasText(node) {
  if (node.nodeName === "#text") return !!node.value.trim();
  if (labelable.has(node.tagName) || ["style", "script"].includes(node.tagName))
    return false;
  if (node.tagName === "img") return !!attr(node, "alt")?.trim();
  return node.childNodes?.some(hasText);
}

export function unnamedControls(html) {
  const nodes = [...walk(parse(html))];
  const ids = new Map();
  const labelled = new Set();
  const canLabel = (node) =>
    labelable.has(node.tagName) &&
    !(node.tagName === "input" && type(node) === "hidden");
  for (const node of nodes) {
    const id = attr(node, "id");
    if (id) ids.set(id, node);
  }
  for (const label of nodes) {
    if (label.tagName !== "label" || !hasText(label)) continue;
    const id = attr(label, "for");
    const target =
      id === undefined ? [...walk(label)].find(canLabel) : ids.get(id);
    if (target) labelled.add(target);
  }
  return nodes
    .filter((node) => {
      if (!check.has(node.tagName) || !canLabel(node)) return false;
      if (
        node.tagName === "input" &&
        ["button", "submit", "reset"].includes(type(node))
      )
        return false;
      if (
        labelled.has(node) ||
        attr(node, "aria-label")?.trim() ||
        attr(node, "title")?.trim()
      )
        return false;
      const refs = attr(node, "aria-labelledby")?.split(/\s+/) ?? [];
      return !refs.some((id) => ids.has(id) && hasText(ids.get(id)));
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
}
