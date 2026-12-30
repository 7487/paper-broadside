"""第 2 节引理 3 的一维检验。使用有理数计算混合奖励和补偿。"""
from fractions import Fraction as F
from math import isclose, log, sqrt

B = xi = rho = d = 1
k = K = 25
delta = F(1, 4)
b = -1
# 零噪声满足任何正的次高斯参数。令根号项与 R 的乘积为 1。
root = sqrt(d * log(4 * K / delta))
R = 1 / root
cu = B + 1
assert isclose(B + R * root, cu)
actions = (-1, 1)
assert all(abs(a) <= 1 and a * a == 1 for a in actions)
gram = rho + (k - 1)
beta = F(1, 5)
assert gram * beta**2 == 1
utility = 0
assert utility - b >= xi and 2 * cu * beta < xi
assert utility - 2 * cu * beta >= b
# 两种纯策略以及它们的任何混合都具有相同的半径。
alpha = (xi - 2 * cu * beta) / (xi - 2 * cu * beta + 2 * cu * beta)
bonus = 2 * B * cu * beta / xi
print("半径、最优动作权重、奖励补偿", beta, alpha, bonus)
for theta in (0, 1):
    safe = -theta
    best = max(a * theta for a in actions)
    mixture = (1 - alpha) * safe + alpha * best
    lhs = mixture + bonus
    print("奖励参数", theta, "混合奖励", mixture, "左边", lhs, "右边", best, "成立", lhs >= best)
    assert (lhs >= best) == (theta == 0)
