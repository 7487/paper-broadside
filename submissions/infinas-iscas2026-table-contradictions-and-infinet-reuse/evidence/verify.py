# Reproducible verification for InfiNAS (IEEE ISCAS 2026, author PDF p. 4)
# License: MITNC-1.0 (consistent with stlin256/paper-broadside LICENSE)
# Scope: Within-paper CIFAR-100 Tables II-V numerical differences on identical (Order, Rank) labels.
# Note: In InfiNAS, "MAC (MB)" denotes Memory Access Cost in megabytes (not multiply-accumulate counts).

records = {
    "Table III (Order=8, Rank=5)": {"Para_M": 1.07, "FLOPs_M": 5.25, "MAC_MB": 2.62, "Top1": 74.53},
    "Table V   (Order=8, Rank=5)": {"Para_M": 1.07, "FLOPs_M": 6.63, "MAC_MB": 2.62, "Top1": 75.65},
    "Table III (Order=8, Rank=9)": {"Para_M": 1.37, "FLOPs_M": 6.63, "MAC_MB": 3.32, "Top1": 75.65},
    "Table IV  (Order=8, Rank=9)": {"Para_M": 1.37, "FLOPs_M": 6.63, "MAC_MB": 3.32, "Top1": 75.65},
    "Table II  (Mem-Aware, Ord=8)": {"Para_M": 1.37, "FLOPs_M": 6.63, "MAC_MB": 3.32, "Top1": 75.65},

    "Table IV  (Order=4, Rank=9)": {"Para_M": 1.37, "FLOPs_M": 6.04, "MAC_MB": 3.25, "Top1": 75.26},
    "Table V   (Order=4, Rank=9)": {"Para_M": 1.37, "FLOPs_M": 6.67, "MAC_MB": 3.32, "Top1": 75.45},

    "Table IV  (Order=6, Rank=9)": {"Para_M": 1.37, "FLOPs_M": 6.36, "MAC_MB": 3.29, "Top1": 75.41},
    "Table V   (Order=6, Rank=9)": {"Para_M": 1.37, "FLOPs_M": 6.99, "MAC_MB": 3.32, "Top1": 75.62},
}

pairs = [
    ("Order=8, Rank=5", "Table III (Order=8, Rank=5)", "Table V   (Order=8, Rank=5)"),
    ("Order=4, Rank=9", "Table IV  (Order=4, Rank=9)", "Table V   (Order=4, Rank=9)"),
    ("Order=6, Rank=9", "Table IV  (Order=6, Rank=9)", "Table V   (Order=6, Rank=9)"),
]

print("=== InfiNAS (ISCAS 2026, p. 4) CIFAR-100 Tables III/IV vs Table V Comparison ===")
for label, k1, k2 in pairs:
    r1, r2 = records[k1], records[k2]
    print(f"\n[{label}]")
    print(f"  {k1}: Para={r1['Para_M']:.2f}M, FLOPs={r1['FLOPs_M']:.2f}M, MAC={r1['MAC_MB']:.2f}MB, Top1={r1['Top1']:.2f}%")
    print(f"  {k2}: Para={r2['Para_M']:.2f}M, FLOPs={r2['FLOPs_M']:.2f}M, MAC={r2['MAC_MB']:.2f}MB, Top1={r2['Top1']:.2f}%")
    print(f"  Diff (V - III/IV): dPara={r2['Para_M']-r1['Para_M']:+.2f}M, dFLOPs={r2['FLOPs_M']-r1['FLOPs_M']:+.2f}M, dMAC={r2['MAC_MB']-r1['MAC_MB']:+.2f}MB, dTop1={r2['Top1']-r1['Top1']:+.2f} pp")

r_v85 = records["Table V   (Order=8, Rank=5)"]
r_389 = records["Table III (Order=8, Rank=9)"]
print("\n=== Cross-Row Equality Check ===")
print(f"  Table V (Order=8, Rank=5) FLOPs & Top1 == Table III/IV (Order=8, Rank=9)? "
      f"{(r_v85['FLOPs_M'], r_v85['Top1']) == (r_389['FLOPs_M'], r_389['Top1'])} "
      f"({r_v85['FLOPs_M']}M, {r_v85['Top1']}%)")
