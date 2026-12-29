# Reproducible cross-paper & internal verification for InfiNAS (ISCAS 2026) vs InfiNet (NeurIPS 2024)

print("=== 1. InfiNAS Table II (Memory-Aware, ImageNet-1K) vs NeurIPS 2024 InfiNet-B ===")
infinet_b_neurips24 = {"Model": "InfiNet-B (NeurIPS 2024 Table 1)", "Order": "inf", "Params_M": 82, "FLOPs_G": 12.8, "Top1": 84.5}
infinas_mem_row     = {"Model": "InfiNAS (ISCAS 2026 Table II)",    "Order": "8",   "Params_M": 82, "FLOPs_G": 12.8, "Top1": 84.5}
infinet_mem_row     = {"Model": "InfiNet (ISCAS 2026 Table II)",    "Order": "inf", "Params_M": 83, "FLOPs_G": 15.1, "Top1": 84.4}
print("  NeurIPS'24 InfiNet-B :", infinet_b_neurips24)
print("  ISCAS'26   InfiNAS   :", infinas_mem_row)
print("  ISCAS'26   InfiNet   :", infinet_mem_row)
print("  Exact 3-tuple match (InfiNAS == NeurIPS'24 InfiNet-B):",
      (infinas_mem_row["Params_M"], infinas_mem_row["FLOPs_G"], infinas_mem_row["Top1"]) ==
      (infinet_b_neurips24["Params_M"], infinet_b_neurips24["FLOPs_G"], infinet_b_neurips24["Top1"]))

print("\n=== 2. InfiNAS Table II Small-Model FLOPs Inversion & Budget Exceedance ===")
small_rows = [
    ("ConvNeXt-S", 50, 8.7, 17.0, 15.4),
    ("Swin-S",     48, 8.7, 17.0, 15.5),
    ("HorNet-S",   49, 8.8, 17.7, 15.6),
    ("InfiNet-S",  49, 7.2, 17.6, 15.1),
    ("InfiNAS-S",  48, None, 17.8, 12.8),
]
for name, pm, ref_f, tab_small_f, tab_base_f in small_rows:
    ratio = f"{tab_small_f/ref_f:.2f}x ref" if ref_f else "N/A"
    print(f"  {name:10s} ({pm}M): TableII_Small={tab_small_f}G ({ratio}) > TableII_Base(82-89M)={tab_base_f}G | vs 5G budget={tab_small_f/5.0:.2f}x")

print("\n=== 3. InfiNAS CIFAR-100 Tables III/IV vs Table V Contradictions ===")
diffs = [
    ("Order=8, Rank=5", "Table III: 1.07M / 5.25M FLOPs / 2.62MB / 74.53%", "Table V: 1.07M / 6.63M FLOPs / 2.62MB / 75.65% (matches Order=8, Rank=9!)"),
    ("Order=4, Rank=9", "Table IV : 1.37M / 6.04M FLOPs / 3.25MB / 75.26%", "Table V: 1.37M / 6.67M FLOPs / 3.32MB / 75.45%"),
    ("Order=6, Rank=9", "Table IV : 1.37M / 6.36M FLOPs / 3.29MB / 75.41%", "Table V: 1.37M / 6.99M FLOPs / 3.32MB / 75.62%"),
]
for cfg, a, b in diffs:
    print(f"  {cfg}:\n    {a}\n    {b}")
