"""默认核对表 5 的 GPT-4 示例。提供正式版 PDF 时用 pdftotext 核全表。"""
import hashlib
import re
import subprocess
import sys
from fractions import Fraction as F
from pathlib import Path

# 所有计算使用比例。百分数保留两位时，容许半个末位单位。
tol = F(1, 20000)
example = ["82.99", "64.55", "42.76"]


def pooled(p, q):
    s = p / (1 - p) + q / (1 - q)
    return s / (s + 2)


def ceiling(p, q):
    return 1 - (1 - p) * (1 - q) / (2 - p - q)


def check(row):
    a, p, q = (F(x) / 100 for x in row)
    lo = pooled(p - tol, q - tol)
    hi = pooled(p + tol, q + tol)
    upper = ceiling(p + tol, q + tol)
    conflict = a - tol > hi or a + tol < lo
    return conflict, a - tol > upper, pooled(p, q), upper


def table(path):
    data = Path(path).read_bytes()
    digest = "676f62f92add6e2835fc375ca3d90e4d898f968cb3bd9881bac259c8744725d0"
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("请使用所列正式版 PDF")
    text = subprocess.check_output(
        ["pdftotext", "-layout", "-f", "6", "-l", "6", "-", "-"], input=data
    ).decode("utf-8")
    rows = []
    for line in text.split("Table 5:")[0].splitlines():
        cells = re.findall(r"\b\d{1,3}\.\d{2}\b", line)
        if len(cells) >= 6:
            rows.extend([cells[-6:-3], cells[-3:]])
    if len(rows) != 64 or rows[47] != example:
        raise ValueError("请复查抽取版面")
    return rows


assert not any(check(["80.00", "80.00", "80.00"])[:2])
conflict, fails, inferred, upper = check(example)
assert conflict and fails
print("表列准确率", example[0], "单矩阵反推 %.5f%%" % (100 * inferred))
print("固定类占比上界 %.5f%%" % (100 * upper))
# 反向对照。两轮各 10 例，第一轮 9 个正例且全判正，第二轮互换类别。
assert F(9, 10) > ceiling(F(9, 19), F(9, 19))
if len(sys.argv) > 1:
    rows = table(sys.argv[1])
    checks = [check(r) for r in rows]
    print("总组数", len(rows), "单矩阵不相容", sum(r[0] for r in checks))
    print("准确率高于两类 F1 的组数", sum(F(a) > max(F(p), F(q)) for a, p, q in rows))
    print("固定类占比上界超限组号", [j for j, r in enumerate(checks, 1) if r[1]])
    for j, row in enumerate(rows, 1):
        print(j, *row)
