"""APSIPA ASC 2023，表 II。每对数按 SI-SDRi、SDRi 的顺序，单位 dB。"""
from decimal import Decimal as D

def pair(s):
    return tuple(map(D, s.split()))

def subtract(a, b):
    return tuple(x - y for x, y in zip(a, b))

# 第 4 行、第 6 行、第 8 行。只在同模型、同训练集、同一列内相减。
rows = {
    "Sepformer-L2M": ("15.5 16.3", "13.6 14.7", "1.9 1.6"),
    "Sepformer-WJ2": ("12.0 12.9", "9.4 10.3", "2.6 2.6"),
    "ConvTasNet-WJ2": ("4.9 5.8", "0.9 2.7", "4.0 3.1"),
}
for name, cells in rows.items():
    neutral, strong, change = map(pair, cells)
    assert subtract(neutral, strong) == change and min(change) > 0
    print(name, "中性减强情感", *change)

# 正文依次列出的 5 个数。最后一项由 0.9 在表中唯一定位。
for name, pos, printed in [
    ("Sepformer-WJ2", 0, "12.0"), ("Sepformer-L2M", 0, "15.5"),
    ("Sepformer-L2M", 2, "1.9"), ("Sepformer-WJ2", 2, "2.6"),
    ("ConvTasNet-WJ2", 1, "0.9"),
]:
    si, standard = pair(rows[name][pos])
    print(name, "正文", printed, "SI-SDRi", si, "SDRi", standard)
    assert D(printed) == si
    assert (D(printed) == standard) == (printed == "2.6")
