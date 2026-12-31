"""Interspeech 2025，FD-Bench，表 4 的 SRR (%)，按 5-E、5-M、5-H 转录。"""
from decimal import Decimal as D

def drop(start, end):
    return 100 * (start - end) / start

for model, cells in [
    ("Moshi", ("61.7", "45.6", "34.1")),
    ("VITA-1.5", ("26.9", "18.3", "17.1")),
]:
    a, b, c = map(D, cells)
    assert a > b > c > 0
    delta = D("0.05")
    low = drop(a - delta, c + delta)
    high = drop(a + delta, c - delta)
    print(model, a, b, c, f"相对降幅 {drop(a,c):.6f}%",
          f"舍入范围约 [{low:.6f}%, {high:.6f}%]")
    if model == "VITA-1.5":
        assert high < 40
        assert drop(a + D("0.1"), c) < 40  # 即便统一截尾
    else:
        assert low > 40
assert drop(D(25), D(15)) == 40  # 恰好 40% 不算超过

# 另一种解释。先把成功率换成成功与失败之比，再算这个比值的降幅。
def odds(percent):
    return percent / (100 - percent)

alt = drop(odds(D("26.9")), odds(D("17.1")))
print(f"VITA-1.5 假设改用胜算，降幅 {alt:.6f}%")
assert alt > 40
