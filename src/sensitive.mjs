// 投稿公开前的敏感字段预检。只提示命中项，不改写正文，也不代替人工判断。
// 分两级：高置信度（必须处理）与易误报（请人工确认），后者不单独阻断提交。
import { fileType, maxTextBytes } from "./attachments.mjs";

export const levels = { block: "必须处理", check: "请人工确认" };

// 身份证校验位（GB 11643 MOD 11-2），用来把随机 18 位数字挡在“必须处理”之外。
const idCardChecksum = (value) => {
  const weights = [7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2];
  const codes = "10X98765432";
  const sum = weights.reduce((acc, w, i) => acc + w * Number(value[i]), 0);
  return codes[sum % 11] === value[17].toUpperCase();
};

// 行政区划前两位与出生日期，用来排除长十六进制串里碰巧出现的 18 位数字。
const idCardShape = (value) => {
  const regions =
    "11,12,13,14,15,21,22,23,31,32,33,34,35,36,37,41,42,43,44,45,46,50,51,52,53,54,61,62,63,64,65,71,81,82,83";
  if (!regions.split(",").includes(value.slice(0, 2))) return false;
  const year = Number(value.slice(6, 10));
  const month = Number(value.slice(10, 12));
  const day = Number(value.slice(12, 14));
  return (
    year >= 1900 &&
    year <= 2100 &&
    month >= 1 &&
    month <= 12 &&
    day >= 1 &&
    day <= 31
  );
};

export const rules = [
  {
    id: "private-key",
    label: "私钥内容",
    level: "block",
    // 长度有上限，避免嵌套量词造成的回溯爆炸。
    pattern: /-----BEGIN [^-\n]{0,200}PRIVATE KEY[^-\n]{0,200}-----/g,
  },
  {
    id: "api-key",
    label: "疑似访问密钥",
    level: "block",
    // 前缀前不允许再出现字母数字或下划线，避免把 risk-analysis 这类词误判成密钥。
    pattern:
      /(?<![A-Za-z0-9_-])(?:sk-[A-Za-z0-9_-]{16,}|sk_live_[A-Za-z0-9]{16,}|gh[pousr]_[A-Za-z0-9]{16,}|github_pat_[A-Za-z0-9_]{16,}|glpat-[A-Za-z0-9_-]{16,}|npm_[A-Za-z0-9]{30,}|AKIA[0-9A-Z]{16}|ASIA[0-9A-Z]{16}|hf_[A-Za-z0-9]{16,}|xox[baprs]-[A-Za-z0-9-]{12,}|xapp-[0-9]-[A-Za-z0-9-]{12,}|AIza[0-9A-Za-z_-]{30,})/g,
  },
  {
    id: "jwt",
    label: "疑似登录令牌",
    level: "block",
    pattern: /\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b/g,
  },
  {
    id: "credential",
    label: "疑似凭据赋值",
    level: "block",
    // 键名与冒号之间允许引号和空格，覆盖 JSON 里的 "api_key": "…"。
    pattern:
      /(?:api[_-]?key|secret[_-]?key|access[_-]?key|secret|token|password|passwd|pwd|passphrase)["'`\s]*[:=]["'`\s]*([A-Za-z0-9_\-+/=.@]{16,})/gi,
    group: 1,
  },
  {
    id: "auth-header",
    label: "疑似认证头令牌",
    level: "block",
    pattern:
      /\bauthorization["'`\s]*[:=]["'`\s]*(?:bearer|basic)\s+([A-Za-z0-9_\-+/=.]{16,})/gi,
    group: 1,
  },
  {
    id: "id-card",
    label: "疑似身份证号",
    level: "check",
    levelOf: (value) => (idCardChecksum(value) ? "block" : "check"),
    pattern: /(?<![\w-])(\d{17}[\dXx])(?![\w-])/g,
    verify: (value) => idCardShape(value),
  },
  {
    id: "email",
    label: "邮箱地址",
    level: "check",
    pattern:
      /[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}/g,
    verify: (value) =>
      !/^git@(?:github\.com|gitlab\.com|bitbucket\.org|gitee\.com)$/i.test(
        value,
      ),
  },
  {
    id: "mobile",
    label: "手机号",
    level: "check",
    // 允许 +86 前缀和数字间的空格或连字符。
    pattern: /(?<![\w-])(?:\+?86[-\s]?)?1[3-9](?:[-\s]?\d){9}(?![\w-])/g,
  },
  {
    id: "bank-card",
    label: "疑似银行卡号",
    level: "check",
    pattern: /(?<![\w-])\d{16,19}(?![\w-])/g,
    verify: (value, line) => {
      if (!/(?:卡号|银行卡|账号|帐号|\baccount\b|\bcard\b)/i.test(line))
        return false;
      // 已经被身份证规则覆盖的号码不再重复报一次。
      return !(value.length === 18 && idCardShape(value));
    },
  },
  {
    id: "windows-user",
    label: "本机用户名",
    level: "check",
    pattern: /[A-Za-z]:\\Users\\([\p{L}\p{N}._-]{1,64})/gu,
    group: 1,
  },
  {
    id: "posix-user",
    label: "本机路径",
    level: "check",
    pattern: /(?:\/Users\/|\/home\/)([\p{L}\p{N}._-]{1,64})/gu,
    group: 1,
  },
];

// 提示本身不能回显完整密钥，只保留判断所需的两端。
export function mask(value, kind) {
  const text = String(value);
  if (
    kind === "email" ||
    (kind === undefined && /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(text))
  ) {
    const at = text.indexOf("@");
    if (at > 0) return text.slice(0, 1) + "***" + text.slice(at);
  }
  if (text.length <= 8) return "***";
  return text.slice(0, 2) + "***" + text.slice(-2);
}

export function scanText(text, where) {
  const findings = [];
  const lines = String(text).split(/\r?\n/);
  const blockedSpans = lines.map(() => []);
  for (const rule of rules) {
    const pattern = new RegExp(rule.pattern.source, rule.pattern.flags);
    lines.forEach((line, index) => {
      pattern.lastIndex = 0;
      let match;
      while ((match = pattern.exec(line))) {
        if (!match[0].length) {
          pattern.lastIndex += 1;
          continue;
        }
        if (rule.verify && !rule.verify(match[0], line)) continue;
        const start = match.index;
        const end = start + match[0].length;
        // 避免在凭据/密钥值内部再次按邮箱规则回显 @ 后面的明文。
        if (
          rule.id === "email" &&
          blockedSpans[index].some(([s, e]) => start < e && end > s)
        ) {
          continue;
        }
        const level = rule.levelOf ? rule.levelOf(match[0]) : rule.level;
        if (level === "block") blockedSpans[index].push([start, end]);
        const value = rule.group ? match[rule.group] : match[0];
        findings.push({
          id: rule.id,
          label: rule.label,
          level,
          where,
          line: index + 1,
          preview: mask(value, rule.id),
          match: match[0],
        });
      }
    });
  }
  return findings;
}

async function readAttachmentText(file) {
  if (typeof file.arrayBuffer === "function") {
    const view = new Uint8Array(await file.arrayBuffer());
    if (view.length >= 2 && view[0] === 0xff && view[1] === 0xfe) {
      return new TextDecoder("utf-16le").decode(view);
    }
    if (view.length >= 2 && view[0] === 0xfe && view[1] === 0xff) {
      return new TextDecoder("utf-16be").decode(view);
    }
    return new TextDecoder("utf-8").decode(view);
  }
  return file.text();
}

// 只读文本类附件：图片与 PDF 的元数据需要人工检查，机器扫描容易误报。
export async function scanFiles(items) {
  const findings = [];
  const notes = [];
  for (const item of items) {
    const file = item.file;
    const name = file?.name ?? "";
    if (!name) continue;
    const named = scanText(name, "附件名");
    // 文件名本身可能含密钥，写进提示与说明前先统一换成脱敏版本。
    let safe = name;
    for (const finding of named)
      safe = safe.split(finding.match).join(finding.preview);
    findings.push(
      ...named.map((finding) => ({ ...finding, where: "附件名：" + safe })),
    );
    if (fileType(name).kind !== "text") {
      notes.push(
        safe + " 未扫描（只自动扫描文本附件），请人工检查内容与元数据",
      );
      continue;
    }
    if (file.size > maxTextBytes) {
      notes.push(safe + " 超过 1 MB，未扫描内容");
      continue;
    }
    try {
      findings.push(
        ...scanText(await readAttachmentText(file), "附件：" + safe),
      );
    } catch {
      notes.push(safe + " 读取失败，未扫描内容");
    }
  }
  return { findings, notes };
}

export async function scanSubmission(text, items) {
  const files = await scanFiles(items);
  const findings = scanText(text, "正文").concat(files.findings);
  const order = { block: 0, check: 1 };
  findings.sort((a, b) => order[a.level] - order[b.level]);
  return { findings, notes: files.notes };
}

// 有命中或有没有扫到的部分时都不放行：没扫过的部分同样需要人工确认。
export function gateState(findings = [], notes = []) {
  const locked = findings.length > 0 || notes.length > 0;
  const summary = findings.length
    ? "发现 " + findings.length + " 处可能遗漏的敏感字段，处理或确认后再公开。"
    : notes.length
      ? "未发现常见敏感字段，但有 " +
        notes.length +
        " 个附件未扫描，请人工检查后再公开。"
      : "未发现常见敏感字段。图片元数据与受限材料仍需人工检查。";
  return { locked, summary };
}
