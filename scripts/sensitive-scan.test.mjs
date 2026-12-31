import test from "node:test";
import assert from "node:assert/strict";
import { mask, scanFiles, scanText } from "../src/sensitive.mjs";

test("投稿预检避免含 @ 凭据与密钥文件名明文泄露，覆盖认证头与 UTF-16 附件", async () => {
  // 1) Credentials containing @ must not leak everything after @, even if shaped like an email.
  const credFindings = scanText('password = "admin@SuperSecret.Pass"', "正文");
  const credHit = credFindings.find((f) => f.id === "credential");
  assert(credHit);
  assert.equal(credHit.preview, "ad***ss");
  assert(
    credFindings.every((f) => !f.preview.includes("SuperSecret")),
    "邮箱规则不得从凭据赋值中回显 @ 后的明文",
  );
  assert.equal(mask("user@SuperSecretPass12345"), "us***45");
  assert.equal(mask("alice@example.org"), "a***@example.org");

  // 2) Secret filenames must stay masked in content findings, oversized notes, non-text notes and read-error notes.
  const secret = "sk-abcdefghijklmnopqrstuvwxyz012345";
  const secretTxt = new File(["contact alice@example.org"], secret + ".txt");
  const secretPdf = new File(["pdf"], secret + ".pdf");
  const secretBig = new File(
    [new Uint8Array(1024 * 1024 + 1)],
    secret + ".log",
  );
  const report = await scanFiles([
    { file: secretTxt },
    { file: secretPdf },
    { file: secretBig },
    {
      file: {
        name: secret + ".md",
        size: 10,
        text: async () => {
          throw new Error("boom");
        },
      },
    },
  ]);
  for (const f of report.findings) {
    assert(!f.where.includes(secret), "finding.where 不应泄露密钥文件名");
  }
  assert.equal(report.notes.length, 3);
  for (const note of report.notes) {
    assert(!note.includes(secret), "notes 不应泄露密钥文件名");
    assert(note.includes("sk***45"), "notes 应保留脱敏后的文件名");
  }

  // 3) Authorization Bearer / Basic headers are caught; git@github.com SSH URL is not flagged as email.
  const bearer = scanText(
    "Authorization: Bearer AbCdEfGhIjKlMnOpQrStUvWxYz",
    "正文",
  );
  assert(bearer.some((f) => f.id === "auth-header" && f.level === "block"));
  const basic = scanText(
    '{"Authorization": "Basic dXNlcjpwYXNzMTIzNDU2Nzg5"}',
    "正文",
  );
  assert(basic.some((f) => f.id === "auth-header" && f.level === "block"));
  assert.deepEqual(
    scanText("git clone git@github.com:stlin256/paper-broadside.git", "正文"),
    [],
  );

  // 4) UTF-16LE BOM text attachments (e.g. Windows PowerShell logs) are decoded before scanning.
  const line = "token = " + secret;
  const utf16 = new Uint8Array(2 + line.length * 2);
  utf16[0] = 0xff;
  utf16[1] = 0xfe;
  for (let i = 0; i < line.length; i++) {
    utf16[2 + i * 2] = line.charCodeAt(i);
    utf16[2 + i * 2 + 1] = 0;
  }
  const utf16Report = await scanFiles([
    { file: new File([utf16], "powershell.log") },
  ]);
  assert(utf16Report.findings.some((f) => f.id === "api-key"));
});
