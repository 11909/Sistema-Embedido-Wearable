# Ruta manual de BUZZER (D9 -> BZ1) por arriba de la fila de pines del Nano
import pcbnew, sys
f = sys.argv[1]; layer = pcbnew.F_Cu if sys.argv[2] == 'F' else pcbnew.B_Cu
b = pcbnew.LoadBoard(f)
net = b.FindNet('BUZZER')
for t in list(b.GetTracks()):
    if t.GetNetname() == 'BUZZER': b.Remove(t)
pts = [(14.01, 4.89), (14.01, 2.3), (49.5, 2.3), (53.5, 6.3), (53.5, 12.5), (55.47, 14.47), (57.0, 14.47)]
for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(100 + x1), pcbnew.FromMM(100 + y1)))
    t.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(100 + x2), pcbnew.FromMM(100 + y2)))
    t.SetWidth(pcbnew.FromMM(0.3)); t.SetLayer(layer); t.SetNet(net); b.Add(t)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(f, b)
b = pcbnew.LoadBoard(f); b.BuildConnectivity()
print('sin rutear', b.GetConnectivity().GetUnconnectedCount(False))
pcbnew.WriteDRCReport(b, f.replace('.kicad_pcb', '_drc.rpt'), pcbnew.EDA_UNITS_MILLIMETRES, True)
