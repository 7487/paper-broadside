import csv, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
for f in ['Microsoft YaHei','SimHei','DejaVu Sans']:
    if any(f == x.name for x in font_manager.fontManager.ttflist):
        plt.rcParams['font.sans-serif'] = [f]; break
plt.rcParams['axes.unicode_minus'] = False
rows = list(csv.DictReader(open('mw_work/pi0_sign_check.csv', encoding='utf-8')))
fig, ax = plt.subplots(figsize=(7.0, 3.8), dpi=160)
colors = {"论文 v1–v3 文字": "#c0392b", "论文 v4 文字": "#27ae60", "openpi 约定": "#3b6ea5"}
for impl in colors:
    pts = [(int(r['step']), float(r['value'])) for r in rows if r['impl'] == impl]
    style = dict(marker='o', ms=4, color=colors[impl], label=impl)
    if impl == "论文 v4 文字":
        style.update(ls='--', marker='s', ms=6)
    ax.plot([p[0] for p in pts], [p[1] for p in pts], **style)
ax.axhline(1.0, color='#7f8c8d', ls='--', lw=1.4, label='目标动作 A = 1.0')
ax.set_xlabel('积分步数'); ax.set_ylabel('动作值')
ax.set_title('π0 流匹配采样：按 v1–v3 文字实现会远离目标动作')
ax.legend(fontsize=8); ax.grid(alpha=0.25)
fig.tight_layout(); fig.savefig('mw_work/fig_pi0.png')
print('wrote fig_pi0.png')
