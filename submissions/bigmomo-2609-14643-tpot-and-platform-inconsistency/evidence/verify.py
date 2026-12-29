# Reproducible verification for BigMoMo (arXiv:2609.14643v2, 2026-10-03)
# License: MITNC-1.0 (consistent with stlin256/paper-broadside LICENSE)
# Scope: Mean speedup over best speculative MoE baseline (1.82x in Abstract/Intro vs 1.76x in Sec. 5.2/Conclusion)
import math

# Sec. 5.2 (p. 9) per-model speedups over best baseline across both platforms and 5 benchmarks:
per_model_speedups = {
    "Qwen3-30B-A3B": 1.73,
    "LFM2-24B-A2B": 1.47,
    "Gemma-4-26B-A4B": 1.80,
    "ERNIE-4.5-21B-A3B": 2.03,
}
vals = list(per_model_speedups.values())
amean = sum(vals) / len(vals)
gmean = math.prod(vals) ** (1.0 / len(vals))
print("=== Sec. 5.2 (p. 9) Per-Model Speedups Over Best Baseline ===")
for k, v in per_model_speedups.items():
    print(f"  {k:18s}: {v:.2f}x")
print(f"  Arithmetic mean   : {amean:.4f}x -> {amean:.2f}x (Sec. 5.2 & Conclusion report 1.76x; Abstract/Intro report 1.82x)")
print(f"  Geometric mean    : {gmean:.4f}x -> {gmean:.2f}x")

# Table 9 (p. 12) cross-device TPOT (ms/token) and speedups over best baseline:
tab9 = [
    ("OnePlus 15",    552.6, 304.4, 1.82),
    ("OnePlus 13",    128.2,  74.1, 1.73),
    ("OnePlus Ace 5", 1030.8, 579.4, 1.78),
]
print("\n=== Table 9 (p. 12) Cross-Device Speedups Over Best Baseline ===")
t9_spds = []
for dev, bb, bm, rep in tab9:
    calc = bb / bm
    t9_spds.append(calc)
    print(f"  {dev:14s}: {bb:6.1f} / {bm:5.1f} = {calc:.4f}x (reported {rep:.2f}x)")
print(f"  3-device max      : {max(t9_spds):.4f}x -> {max(t9_spds):.2f}x (OnePlus 15; matches Conclusion 'maximum speedup of 1.82x')")
print(f"  3-device mean     : {sum(t9_spds)/len(t9_spds):.4f}x -> {sum(t9_spds)/len(t9_spds):.2f}x")
