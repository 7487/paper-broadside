# License: MITNC-1.0 (consistent with stlin256/paper-broadside LICENSE)
import sys
PDF_PATH = sys.argv[1] if len(sys.argv) > 1 else "2603.01661v2.pdf"
import pymupdf

doc = pymupdf.open(PDF_PATH)
p6 = doc[5]
drawings = p6.get_drawings()

color_map = {
    (0.56, 0.67, 0.86): "GPU",
    (0.96, 0.69, 0.51): "NPU",
    (1.0, 0.49, 0.47):  "Ayo",
    (0.66, 0.82, 0.56): "HeRo",
}

bars, markers, grids = [], [], []
for d in drawings:
    r = d["rect"]
    if r.y0 < 90 or r.y0 > 268:
        continue
    f = d.get("fill")
    s = d.get("color")
    if f is not None:
        key = tuple(round(c,2) for c in f)
        if key in color_map and r.width > 1.5 and r.height > 0.2:
            bars.append((color_map[key], r.x0, r.x1, r.y0, r.y1))
        elif key == (1.0, 0.0, 0.0) and r.width < 5 and r.height < 5:
            markers.append(((r.x0+r.x1)/2, (r.y0+r.y1)/2))
    if s is not None and tuple(round(c,2) for c in s) == (0.85, 0.85, 0.85) and r.height < 1 and r.width > 50:
        grids.append((r.x0, r.x1, (r.y0+r.y1)/2))

# Left tick specs (top, bot) for each (row, col); right ticks are always 12..2
l_spec = {
    ("WF1","Fig5-8Gen3"):(30,5), ("WF1","Fig5-8Gen4"):(30,5), ("WF1","Fig6-8Gen3"):(12,2), ("WF1","Fig6-8Gen4"):(12,2),
    ("WF2","Fig5-8Gen3"):(30,5), ("WF2","Fig5-8Gen4"):(30,5), ("WF2","Fig6-8Gen3"):(30,5), ("WF2","Fig6-8Gen4"):(30,5),
    ("WF3","Fig5-8Gen3"):(40,15),("WF3","Fig5-8Gen4"):(40,15),("WF3","Fig6-8Gen3"):(60,10),("WF3","Fig6-8Gen4"):(60,10),
}
cols = [("Fig5-8Gen3",67,163),("Fig5-8Gen4",187,283),("Fig6-8Gen3",334,429),("Fig6-8Gen4",451,546)]
rows = [("WF1",90,144),("WF2",150,204),("WF3",210,265)]
ds = ["Finqa","Truthful","Hotpot","WikiMulti"]

max_red = (0, "")
max_ayo = (0, "")
for rn, ry0, ry1 in rows:
    for cn, cx0, cx1 in cols:
        sb = sorted([b for b in bars if cx0<=b[1]<=cx1 and ry0<=b[4]<=ry1], key=lambda x: x[1])
        sg = sorted([g[2] for g in grids if cx0-5<=g[0]<=cx1+5 and ry0<=g[2]<=ry1])
        sm = sorted([m for m in markers if cx0<=m[0]<=cx1 and ry0<=m[1]<=ry1], key=lambda x: x[0])
        ltop, lbot = l_spec[(rn,cn)]
        ytop, ybot = sg[0], sg[-1]
        ybase = max(b[4] for b in sb)
        lval = lambda y: ltop + (lbot - ltop) * (y - ytop) / (ybot - ytop)
        rval = lambda y: 12.0 + (2.0 - 12.0) * (y - ytop) / (ybot - ytop)
        # Also compute assuming ybase == 0 (if chart actually started at 0 and ticks were mis-aligned!)
        print(f"{cn} {rn} (ybase->L={lval(ybase):.2f}s, R={rval(ybase):.2f}x):")
        for i in range(4):
            g = {b[0]: (lval(b[3]), (ybase-b[3])/(ybase-ytop)*ltop) for b in sb[i*4:(i+1)*4]}
            red = rval(sm[i][1])
            red_z0 = (ybase - sm[i][1]) / (ybase - ytop) * 12.0
            r_ticks = g["GPU"][0] / g["HeRo"][0]
            r_z0 = g["GPU"][1] / g["HeRo"][1]
            ayo_ticks = g["Ayo"][0] / g["HeRo"][0]
            ayo_z0 = g["Ayo"][1] / g["HeRo"][1]
            if red > max_red[0]: max_red = (red, f"{cn} {rn} {ds[i]}")
            if ayo_ticks > max_ayo[0]: max_ayo = (ayo_ticks, f"{cn} {rn} {ds[i]}")
            print(f"  {ds[i]:9s}: L_ticks(GPU={g['GPU'][0]:5.2f}, NPU={g['NPU'][0]:5.2f}, Ayo={g['Ayo'][0]:5.2f}, HeRo={g['HeRo'][0]:5.2f}) | GPU/HeRo={r_ticks:5.2f}x (z0={r_z0:5.2f}x) vs Red={red:5.2f}x (z0={red_z0:5.2f}x) | Ayo/HeRo={ayo_ticks:4.2f}x (z0={ayo_z0:4.2f}x)")
print("\nMAX RED (grid-calibrated):", max_red)
print("MAX AYO/HERO (grid-calibrated):", max_ayo)

print()
print("=== MANUAL CLIPPED-BAR ANNOTATION SUBSTITUTION (Fig. 5 WF3@8Gen3) ===")
print("Note: Raw clipped bar tops read 43.34s (Hotpot) and 43.06s (WikiMultihop) on the 15-40s axis.")
print("Substituting the printed numeric labels 47 and 49 directly above those two clipped bars:")
print(f"  WF3@8Gen3 Hotpot    : 47.00 / 13.45 = {47.00/13.45:.2f}x (plotted red marker = 8.31x)")
print(f"  WF3@8Gen3 WikiMulti : 49.00 / 12.65 = {49.00/12.65:.2f}x (plotted red marker = 10.66x)")
