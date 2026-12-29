import { writeFileSync } from "node:fs";
const str = { type: "string", pattern: "\\S" },
  date = { type: "string", format: "date" },
  url = { type: "string", format: "uri", pattern: "^https://[^/\\s]+" };
const one = (...values) => ({ enum: values }),
  id = (p) => ({ type: "string", pattern: "^" + p + "-[0-9]{6}$" });
const obj = (properties, optional = []) => ({
  type: "object",
  properties,
  additionalProperties: false,
  required: Object.keys(properties).filter((k) => !optional.includes(k)),
});
const list = (items) => ({ type: "array", items, uniqueItems: true });
const pir = id("PIR-[0-9]{4}"),
  ev = id("EVID");
const status = one("未发现公开处理", "作者回应", "关注声明", "更正", "撤稿");
const c = obj(
  {
    id: pir,
    title: str,
    journal: str,
    published: date,
    doi: { type: "string", pattern: "^10\\.[0-9]{4,9}/\\S+$" },
    paperUrl: url,
    scope: one("泛 AI", "跨领域"),
    pmid: { type: "string", pattern: "^[0-9]+$" },
    claim: str,
    category: str,
    level: one("E0", "E1", "E2", "E3"),
    assessment: one("未评估", "初步支持", "存在争议", "依据不足", "已驳回"),
    status,
    created: date,
    updated: date,
    questions: list(
      obj({ text: str, resolved: { type: "boolean" }, answer: str }, [
        "answer",
      ]),
    ),
  },
  ["pmid", "doi", "paperUrl"],
);
c.anyOf = [
  { required: ["doi"], properties: { doi: str } },
  { required: ["paperUrl"], properties: { paperUrl: url } },
];
const e = obj(
  {
    id: ev,
    caseId: pir,
    position: one("支持", "反证", "背景"),
    description: str,
    source: url,
    credit: str,
    rights: str,
    method: str,
    limitations: str,
    contributor: str,
    review: one("来源已核对", "人工已复核"),
    independence: str,
    parents: list(ev),
    group: str,
    replicated: { type: "boolean" },
    response: { type: "boolean" },
    imported: { type: "boolean" },
    date,
    model: str,
    code: url,
    materials: url,
    attachments: list(obj({ label: str, url })),
    detector: obj({
      model: str,
      version: str,
      calibration: str,
      meaning: str,
      score: { type: "number" },
    }),
  },
  ["model", "detector", "code", "materials", "attachments"],
);
const event = obj(
  { id: id("EVT"), caseId: pir, date, description: str, source: url, status },
  ["status"],
);
const save = (p, v) =>
  writeFileSync(
    p,
    JSON.stringify(
      { $schema: "http://json-schema.org/draft-07/schema#", ...v },
      null,
      2,
    ) + "\n",
  );
save("schema/case.schema.json", c);
save("schema/evidence.schema.json", e);
save("schema/event.schema.json", event);
