"""最小样例：按 π0 论文 v1–v3 的文字实现流匹配采样，与按 v4 文字及 openpi 约定的实现对比。
取一维动作 A = 1.0，噪声 ε = 0.0，δ = 0.1，共 10 步，假设模型完美拟合目标向量场。
"""
import csv
A, EPS, DELTA, STEPS = 1.0, 0.0, 0.1, 10

def paper_v1_v3():
    """路径 A^τ = τA + (1−τ)ε；目标 u = ε − A；从 τ=0 前向 Euler 积分到 τ=1。"""
    x, tau, path = 0.0, 0.0, []
    for _ in range(STEPS):
        path.append((tau, x))
        u = EPS - A
        x = x + DELTA * u
        tau += DELTA
    path.append((tau, x))
    return path

def paper_v4():
    """同一路径，目标改为 u = A − ε。"""
    x, tau, path = 0.0, 0.0, []
    for _ in range(STEPS):
        path.append((tau, x))
        u = A - EPS
        x = x + DELTA * u
        tau += DELTA
    path.append((tau, x))
    return path

def openpi():
    """openpi 约定：x_t = t·ε + (1−t)A；u_t = ε − A；dt = −1/num_steps，从 t=1 积分到 0。"""
    dt = -1.0 / STEPS
    t, path = 1.0, []
    for _ in range(STEPS):
        x = t * EPS + (1 - t) * A
        path.append((t, x))
        x = x + dt * (EPS - A)
        t = t + dt
    path.append((t, t * EPS + (1 - t) * A))
    return path

rows = []
for name, fn in [("论文 v1–v3 文字", paper_v1_v3), ("论文 v4 文字", paper_v4), ("openpi 约定", openpi)]:
    p = fn()
    for i, (tau, x) in enumerate(p):
        rows.append(dict(impl=name, step=i, tau=round(tau, 4), value=round(x, 6)))
    print(f"{name}: 末值 {p[-1][1]:.4f}  (目标动作 A = {A})")
with open('pi0_sign_check.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=["impl","step","tau","value"]); w.writeheader(); w.writerows(rows)
