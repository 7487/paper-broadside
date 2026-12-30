import csv, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
for f in ['Microsoft YaHei','SimHei','DejaVu Sans']:
    if any(f == x.name for x in font_manager.fontManager.ttflist):
        plt.rcParams['font.sans-serif'] = [f]; break
plt.rcParams['axes.unicode_minus'] = False
rows = list(csv.DictReader(open('mw_work/reported_values.csv', encoding='utf-8')))
flags = list(csv.DictReader(open('mw_work/flagged_cells.csv', encoding='utf-8')))
def dev(v):
    K = round(v*1.5); return abs(v - K/1.5)
xs = [float(r['mean']) for r in rows]; ys = [dev(float(r['mean'])) for r in rows]
fx = [float(r['mean']) for r in flags]; fy = [float(r['dev']) for r in flags]
fig, ax = plt.subplots(figsize=(7.4, 4.0), dpi=160)
ax.scatter(xs, ys, s=14, color='#3b6ea5', alpha=0.55, label='论文报告的 352 个成功率均值')
ax.scatter(fx, fy, s=52, color='#c0392b', zorder=5, label='与 50×3 口径不相容的 8 个')
ax.axhline(0.05, color='#27ae60', ls='--', lw=1.5, label='四舍五入到一位小数的最大允许偏差 0.05')
for x, y, r in zip(fx, fy, flags):
    if y > 0.05:
        ax.annotate(f"{r['mean']}\n表{r['table']}", (x, y), textcoords='offset points',
                    xytext=(0, 8), ha='center', fontsize=7, color='#c0392b')
ax.set_xlabel('论文报告的成功率均值（%）')
ax.set_ylabel('与最近可达均值的偏差（百分点）')
ax.set_title('robomimic：8 个成功率的均值不是 0.667% 的倍数')
ax.set_ylim(-0.02, 0.45); ax.legend(fontsize=8, loc='upper left'); ax.grid(alpha=0.25)
fig.tight_layout(); fig.savefig('mw_work/fig_grim.png')
print('wrote fig_grim.png')
