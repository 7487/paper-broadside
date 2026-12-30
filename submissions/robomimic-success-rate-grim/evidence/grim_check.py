"""robomimic 成功率数值的整数计数检查（GRIM）。
协议（论文第 3.3 节与附录 B.2）：每个检查点跑 50 次 rollout，报告训练过程中的最大成功率，3 个 seed 取平均。
=> 单 seed 成功率 = k/50，只能是 2% 的倍数；3 seed 均值 = K/150，只能是 0.6667% 的倍数。
用法：python grim_check.py   （读取同目录 reported_values.csv，写出 flagged_cells.csv）
"""
import csv, itertools, math

N, SEEDS = 50, 3
def r1(x): return round(x + 1e-9, 1)
def t1(x): return math.floor(x*10 + 1e-9)/10

# 枚举 3 个 seed 各自成功次数的全部组合，记录可达的 (均值, 样本标准差, 总体标准差, 标准误)
ach = {}
for ks in itertools.product(range(N+1), repeat=SEEDS):
    xs = [100.0*k/N for k in ks]; m = sum(xs)/SEEDS
    v1 = sum((x-m)**2 for x in xs)/(SEEDS-1); v0 = sum((x-m)**2 for x in xs)/SEEDS
    ach.setdefault((r1(m), t1(m)), set()).add((r1(math.sqrt(v1)), r1(math.sqrt(v0)), r1(math.sqrt(v1)/math.sqrt(SEEDS))))
means_round = {k[0] for k in ach}
means_trunc = {k[1] for k in ach}
min_err = [min(e[i] for k in ach for e in ach[k] if e[i] > 0) for i in range(3)]
CONV = ["样本标准差", "总体标准差", "标准误"]

rows = list(csv.DictReader(open('reported_values.csv', encoding='utf-8')))
flags = []
for r in rows:
    v, s = float(r['mean']), float(r['std'])
    ok_round, ok_trunc = v in means_round, v in means_trunc
    err_ok = {}
    for i, c in enumerate(CONV):
        err_ok[c] = any(e[i] == s for k in ach if k[0] == v for e in ach[k])
    err_ok_trunc = {c: any(e[i] == s for k in ach if k[1] == v for e in ach[k]) for i, c in enumerate(CONV)}
    K = round(v*1.5); nearest = K/1.5
    if not ok_round:
        flags.append(dict(table=r['table'], page=r['page'], row=r['row'], col=r['col'],
                          mean=v, std=s, nearest_attainable=round(nearest, 4),
                          dev=round(abs(v-nearest), 4),
                          ok_trunc=ok_trunc,
                          err_ok_under_trunc=",".join(c for c in CONV if err_ok_trunc[c]) or "无",
                          err_below_min=(s < min_err[0] and s < min_err[1] and s < min_err[2])))

with open('flagged_cells.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(flags[0].keys())); w.writeheader(); w.writerows(flags)

print(f"检查 {len(rows)} 个数值（8 张已逐页核对的表）")
print(f"均值在四舍五入口径下不可达: {len(flags)}")
print(f"其中截断口径可达: {sum(1 for x in flags if x['ok_trunc'])}")
print(f"两种口径都不可达: {sum(1 for x in flags if not x['ok_trunc'])}")
print(f"误差棒低于最小非零值（样本 {min_err[0]} / 总体 {min_err[1]} / 标准误 {min_err[2]}）: "
      f"{sum(1 for x in flags if x['err_below_min'])}")
print("\n明细:")
for x in flags:
    print(f"  表{x['table']:>2} 第{x['page']}页 {x['row']} / {x['col']}: {x['mean']}±{x['std']}"
          f"  最近可达 {x['nearest_attainable']}  偏差 {x['dev']}"
          f"  截断可达={x['ok_trunc']}  截断下误差棒可达={x['err_ok_under_trunc']}")
