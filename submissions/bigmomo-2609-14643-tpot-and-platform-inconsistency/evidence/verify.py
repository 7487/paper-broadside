# Reproducible verification for BigMoMo (arXiv:2609.14643v2)
# Values taken verbatim from Sec. 5.1, Sec. 5.3/Fig. 14, Sec. 5.4.2/Fig. 15, Table 5, Tables 8-9.

tpot_tab89 = 304.4        # ms/tok, Qwen3-30B-A3B @ OnePlus 15 (Tables 8-9)
best_base_tab89 = 552.6   # ms/tok (Tables 8-9)
sd_ondem_tab89 = 979.7    # ms/tok (Tables 8-9)

draft_fig14 = 12.03       # ms/tok (Sec. 5.3 / Fig. 14)
comp_fig14 = 31.51        # ms/tok (Sec. 5.3 / Fig. 14)
tpot_fig14 = 57.16        # ms/tok (Sec. 5.3 / Fig. 14)

flash_mib_per_tok = 332.2 # MiB/tok (Sec. 5.4.2)
flash_bw_mbs = 1060.0     # MB/s (~1.06 GB/s, Fig. 15)
io_lower_bound_ms = (flash_mib_per_tok * 1024 * 1024 / 1e6) / flash_bw_mbs * 1000.0

print(f"Tables 8-9 Speedup vs Best Baseline : {best_base_tab89 / tpot_tab89:.3f}x (reported 1.82x)")
print(f"Tables 8-9 Speedup vs SD-OnDemand   : {sd_ondem_tab89 / tpot_tab89:.3f}x")
print(f"Tables 8-9 / Sec.5.3-Fig.14 ratio   : {tpot_tab89 / tpot_fig14:.3f}x (304.4 vs 57.16 ms/tok)")
print(f"Physical Flash I/O lower bound      : {io_lower_bound_ms:.2f} ms/tok (332.2 MiB/tok @ 1060 MB/s)")
print(f"I/O lower bound / Fig.14 TPOT ratio : {io_lower_bound_ms / tpot_fig14:.3f}x")
print(f"HumanEval 1-problem Pass@1 step     : {100.0/164:.4f} pp (Table 5 reports 0.05 pp drop)")
