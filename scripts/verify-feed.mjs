import assert from "node:assert/strict";
import { SaxesParser } from "saxes";

// Validate the published XML independently of the feed serializer.
export function verifyFeed(xml, data, site) {
  const updates = data.evidence.filter(
    (e) => e.response || e.position === "反证",
  );
  const expected = [...data.events, ...updates]
    .sort((a, b) => b.date.localeCompare(a.date) || b.id.localeCompare(a.id))
    .slice(0, 50);

  const parser = new SaxesParser();
  const channel = {};
  const items = [];
  let root, parent, field;
  parser.on("xmldecl", ({ version }) => assert.equal(version, "1.0"));
  parser.on("doctype", () => assert.fail("RSS 不应包含 DOCTYPE"));
  parser.on("opentag", ({ name, attributes }) => {
    assert(!field, "RSS 文本字段中不应嵌套元素");
    if (!root) {
      assert.equal(name, "rss");
      assert.equal(attributes.version, "2.0");
      root = true;
    } else if (!parent) {
      assert.equal(name, "channel");
      assert(!channel.link, "RSS 只能包含一个频道");
      parent = channel;
    } else if (parent === channel && name === "item") {
      parent = {};
      items.push(parent);
    } else {
      const allowed =
        parent === channel
          ? ["title", "link", "description"]
          : ["title", "link", "description", "guid", "pubDate"];
      assert(allowed.includes(name), name);
      assert(!Object.hasOwn(parent, name), "重复 RSS 字段 " + name);
      field = name;
      parent[field] = "";
    }
  });
  parser.on("text", (text) => {
    if (field) parent[field] += text;
    else assert(!text.trim(), "RSS 文本不在字段内");
  });
  parser.on("closetag", ({ name }) => {
    if (field) {
      assert(parent[field].trim(), "空 RSS 字段 " + name);
      field = undefined;
    } else if (name === "item") parent = channel;
    else if (name === "channel") {
      assert(channel.title && channel.description && channel.link);
      parent = undefined;
    }
  });
  parser.write(xml).close();

  assert.equal(channel.link, new URL("progress/", site).href);
  assert.equal(items.length, expected.length);
  assert.equal(new Set(items.map((item) => item.guid)).size, items.length);
  return items.map((item, i) => {
    const { caseId, id, date } = expected[i];
    assert(item.title && item.description, id);
    assert.equal(
      item.link,
      new URL("cases/" + caseId + "/#" + id, site).href,
      id,
    );
    assert.equal(item.guid, item.link, id);
    assert.equal(item.pubDate, new Date(date + "T00:00:00Z").toUTCString(), id);
    return item.link;
  });
}
