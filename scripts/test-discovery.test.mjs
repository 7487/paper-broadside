import test from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import {
  mkdirSync,
  mkdtempSync,
  readFileSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

test("npm test 使用双引号通配符交给 Node 自动发现 scripts/*.test.mjs", () => {
  const pkg = JSON.parse(readFileSync("package.json", "utf8"));
  assert.equal(
    pkg.scripts?.test,
    'node --test scripts/test.mjs "scripts/*.test.mjs" && node scripts/check.mjs',
  );
});

test("node --test scripts/test.mjs 与 scripts/*.test.mjs 只执行目标测试，不执行 test-helper.mjs 与 helper.mjs", () => {
  const root = mkdtempSync(join(tmpdir(), "pb-test-discovery-"));
  const probe = join(root, "probe");
  mkdirSync(probe);
  try {
    writeFileSync(
      join(probe, "test.mjs"),
      'import test from "node:test";\ntest("base-suite", () => {});\n',
    );
    writeFileSync(
      join(probe, "feature.test.mjs"),
      'import test from "node:test";\ntest("standalone-feature-suite", () => {});\n',
    );
    writeFileSync(
      join(probe, "test-helper.mjs"),
      'throw new Error("test-helper module must not be executed as a test");\n',
    );
    writeFileSync(
      join(probe, "helper.mjs"),
      'throw new Error("helper module must not be executed as a test");\n',
    );
    const env = { ...process.env };
    delete env.NODE_TEST_CONTEXT;
    const out = execFileSync(
      process.execPath,
      ["--test", "--test-reporter=spec", "probe/test.mjs", "probe/*.test.mjs"],
      { cwd: root, encoding: "utf8", env, windowsHide: true },
    );
    assert.match(out, /base-suite/);
    assert.match(out, /standalone-feature-suite/);
    assert.doesNotMatch(out, /test-helper|helper/);
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
});
