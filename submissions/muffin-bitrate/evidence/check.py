"""ICML 2025，MUFFIN，第 5 页和第 20 页附录 G。只算定长索引。"""
from decimal import Decimal as D

bits = 9
assert 2 ** bits == 512
for count, printed in [(300, "2.7"), (150, "1.35"), (100, "0.9")]:
    rate = D(count * bits) / 1000
    byte_rate = rate / 8
    ratio = D(printed) / byte_rate
    print(count, "索引/秒", rate, "kbit/s", byte_rate, "kB/s", "倍数", ratio)
    assert D(printed) == rate and ratio == 8

# 改为 1024 个码字，只检查另一配置的敏感性。
assert 2 ** 10 == 1024
print("假设每秒 100 个 10 bit 索引", D(100 * 10) / 1000, "kbit/s")
