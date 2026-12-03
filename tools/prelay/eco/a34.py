"""a34.py <board.kicad_pcb> [nudges.json]: the assembly-spacing rule (quality A34) and courtyard overlaps on a
board with parts moved in memory: nudges = {ref or regex: [dx, dy]} in the board frame (+Y up)."""
import sys, json, re, os
sys.path.insert(0, r"C:\Users\gus\Sync\Documents\Archive\3D\public-steel-guitar-bronner\cadkit\pcbflow")
import pcbnew, quality as Q
b = pcbnew.LoadBoard(sys.argv[1])
nud = json.load(open(sys.argv[2])) if len(sys.argv) > 2 else {}
nud.pop("@regions", None)
fps = {f.GetReference(): f for f in b.GetFootprints()}
for k, (dx, dy) in nud.items():
    for r, f in fps.items():
        if re.fullmatch(k, r):
            f.Move(pcbnew.VECTOR2I(pcbnew.FromMM(dx), pcbnew.FromMM(-dy)))
parts = []
for r, f in fps.items():
    if any(q.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for q in f.Pads()) or not f.Pads():
        continue
    e = Q._asm_extent(f)
    if e is not None:
        parts.append((r, e, f.IsFlipped(), Q._asm_class(f), f))
n = 0
for i, (a, ea, fa, ca, f1) in enumerate(parts):
    for bb, eb, fb, cb, f2 in parts[i + 1:]:
        if fa != fb or abs(f1.GetPosition().x - f2.GetPosition().x) > pcbnew.FromMM(8) or abs(f1.GetPosition().y - f2.GetPosition().y) > pcbnew.FromMM(8):
            continue
        d = Q._asm_gap(ea, eb)
        hard = Q.ASM_EXCESS.get(ca, Q.ASM_EXCESS_DEFAULT) + Q.ASM_EXCESS.get(cb, Q.ASM_EXCESS_DEFAULT)
        rec = Q._ASM_REC.get((ca, cb))
        if d < hard - Q.ASM_TOL - 1e-6:
            print("HARD %s/%s %.3f needs %.2f" % (a, bb, d, hard - Q.ASM_TOL)); n += 1
        elif rec and d < rec - 1e-6 and d <= 2.0:
            print("soft %s/%s %.3f rec %.2f" % (a, bb, d, rec)); n += 1
        lay = pcbnew.B_CrtYd if fa else pcbnew.F_CrtYd
        c1 = pcbnew.SHAPE_POLY_SET(f1.GetCourtyard(lay)); c1.BooleanIntersection(f2.GetCourtyard(lay))
        if c1.OutlineCount() and c1.Area() > 0 and not (re.match(r"(Rg|Qd)", a) and re.match(r"(Rg|Qd)", bb)):
            bx = c1.BBox(); print("COURTYARD %s/%s overlap %.3f x %.3f" % (a, bb, pcbnew.ToMM(bx.GetWidth()), pcbnew.ToMM(bx.GetHeight()))); n += 1
print(n, "finding(s)")
