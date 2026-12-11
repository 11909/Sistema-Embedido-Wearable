# Agrega vías de costura GND en cada isla del plano de F.Cu que también cae dentro del plano de B.Cu
import pcbnew, sys
f = sys.argv[1]
b = pcbnew.LoadBoard(f)
gnd = b.FindNet('GND')
zf = [z for z in b.Zones() if z.GetNetname() == 'GND' and z.GetLayer() == pcbnew.F_Cu][0]
zb = [z for z in b.Zones() if z.GetNetname() == 'GND' and z.GetLayer() == pcbnew.B_Cu][0]
PF = zf.GetFilledPolysList(pcbnew.F_Cu); PB = zb.GetFilledPolysList(pcbnew.B_Cu)
R = pcbnew.FromMM(0.9)
offs = [(R, 0), (-R, 0), (0, R), (0, -R), (int(R * .7), int(R * .7)), (-int(R * .7), int(R * .7)), (int(R * .7), -int(R * .7)), (-int(R * .7), -int(R * .7))]
added = 0
for i in range(PF.OutlineCount()):
    bb = PF.Outline(i).BBox()
    found = []
    step = pcbnew.FromMM(1.0)
    y = bb.GetTop()
    while y < bb.GetBottom() and len(found) < 2:
        x = bb.GetLeft()
        while x < bb.GetRight() and len(found) < 2:
            ok = True
            for dx, dy in [(0, 0)] + offs:
                p = pcbnew.VECTOR2I(x + dx, y + dy)
                if not (PF.Outline(i).PointInside(p) and PB.Contains(p)):
                    ok = False; break
            if ok and all(abs(x - fx) + abs(y - fy) > pcbnew.FromMM(10) for fx, fy in found):
                found.append((x, y))
            x += step
        y += step
    for x, y in found:
        v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(x, y))
        v.SetWidth(pcbnew.FromMM(0.7)); v.SetDrill(pcbnew.FromMM(0.35)); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetNet(gnd); b.Add(v); added += 1
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(f, b)
b = pcbnew.LoadBoard(f); b.BuildConnectivity()
print('islas F.Cu', PF.OutlineCount(), 'vías agregadas', added, 'sin rutear', b.GetConnectivity().GetUnconnectedCount(False))
pcbnew.WriteDRCReport(b, f.replace('.kicad_pcb', '_drc.rpt'), pcbnew.EDA_UNITS_MILLIMETRES, True)
