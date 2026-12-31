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
  return year >= 1900 && year <= 2100 && month >= 1 && month <= 12 && day >= 1 && day <= 31;
};

export const rules = [
  {
    id: "private-key",
    label: "私钥内容",
    level: "block",
    pattern: /-----BEGIN (?:[A-Z0-9 ]+ )*PRIVATE KEY-----/g,
  },
  {
    id: "api-key",
    label: "疑似访问密钥",
    level: "block",
    pattern:
      /\b(?:sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{16,}|gho_[A-Za-z0-9]{16,}|github_pat_[A-Za-z0-9_]{16,}|AKIA[0-9A-Z]{16}|ASIA[0-9A-Z]{16}|hf_[A-Za-z0-9]{16,}|xox[baprs]-[A-Za-z0-9-]{12,}|AIza[0-9A-Za-z_-]{30,})\b/g,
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
    pattern:
      /(?:api[_-]?key|secret[_-]?key|access[_-]?key|secret|token|password|passwd|pwd|passphrase)\s*[:=]\s*["'`]?([A-Za-z0-9_\-+/=.]{16,})/gi,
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
    pattern: /[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}/g,
  },
  {
    id: "mobile",
    label: "手机号",
    level: "check",
    pattern: /(?<![\w-])1[3-9]\d{9}(?![\w-])/g,
  },
  {
    id: "bank-card",
    label: "疑似银行卡号",
    level: "check",
    pattern: /(?<![\w-])\d{16,19}(?![\w-])/g,
    verify: (value, line) => /(?:卡号|银行卡|账号|帐号|account|card)/i.test(line),
  },
  {
    id: "windows-user",
    label: "本机用户名",
    level: "check",
    pattern: /[A-Za-z]:\\Users\\([A-Za-z0-9._-]{1,64})/g,
    group: 1,
  },
  {
    id: "posix-user",
    label: "本机路径",
    level: "check",
    pattern: /(?:\/Users\/|\/home\/)([A-Za-z0-9._-]{1,64})/g,
    group: 1,
  },
];

// 提示本身不能回显完整密钥，只保留判断所需的两端。
export function mask(value) {
  const text = String(value);
  const at = text.indexOf("@");
  if (at > 0) return text.slice(0, 1) + "***" + text.slice(at);
  if (text.length <= 4) return "***";
  return text.slice(0, 2) + "***" + text.slice(-2);
}

export function scanText(text, where) {
  const findings = [];
  const lines = String(text).split(/\r?\n/);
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
        const value = rule.group ? match[rule.group] : match[0];
        findings.push({
          id: rule.id,
          label: rule.label,
          level: rule.levelOf ? rule.levelOf(match[0]) : rule.level,
          where,
          line: index + 1,
          preview: mask(value),
        });
      }
    });
  }
  return findings;
}

// 只读文本类附件：图片与 PDF 的元数据需要人工检查，机器扫描容易误报。
export async function scanFiles(items) {
  const findings = [];
  const notes = [];
  for (const item of items) {
    const file = item.file;
    const name = file?.name ?? "";
    if (!name) continue;
    findings.push(...scanText(name, "附件名：" + name));
    if (fileType(name).kind !== "text") continue;
    if (file.size > maxTextBytes) {
      notes.push(name + " 超过 1 MB，未扫描内容");
      continue;
    }
    try {
      findings.push(...scanText(await file.text(), "附件：" + name));
    } catch {
      notes.push(name + " 读取失败，未扫描内容");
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
