# -*- coding: utf-8 -*-
"""Importa un archivo Specctra .ses (Freerouting) a un .kicad_pcb (KiCad 7)."""
import re, sys, pcbnew
pcbf, sesf = sys.argv[1], sys.argv[2]
POWER = {}
b = pcbnew.LoadBoard(pcbf)
for t in list(b.GetTracks()):
    b.Remove(t)
s = open(sesf).read()
res = int(re.search(r'\(routes\s*\(resolution um (\d+)\)', s).group(1))
k = 1.0 / (1000.0 * res)       # unidades ses -> mm
nets = {n.GetNetname(): n for n in b.GetNetsByName().values()} if hasattr(b.GetNetsByName(), 'values') else {}
def getnet(name):
    return b.FindNet(name)
layers = {'F.Cu': pcbnew.F_Cu, 'B.Cu': pcbnew.B_Cu}
nw = nv = 0
def parse(txt):
    toks = re.findall(r'\(|\)|"[^"]*"|[^\s()]+', txt)
    st = [[]]
    for t in toks:
        if t == '(':
            st.append([])
        elif t == ')':
            x = st.pop(); st[-1].append(x)
        else:
            st[-1].append(t.strip('"'))
    return st[0][0]
def find(node, key):
    return [c for c in node if isinstance(c, list) and c and c[0] == key]
tree = parse(s)
routes = find(tree, 'routes')[0]
netout = find(routes, 'network_out')[0]
for netnode in find(netout, 'net'):
    name = netnode[1]; net = getnet(name)
    for w in find(netnode, 'wire'):
        for path in find(w, 'path'):
            layer = layers[path[1]]
            width = POWER.get(name, int(path[2]) * k)
            pts = list(map(int, path[3:]))
            xy = [(pts[i] * k, -pts[i + 1] * k) for i in range(0, len(pts), 2)]
            for (x1, y1), (x2, y2) in zip(xy, xy[1:]):
                t = pcbnew.PCB_TRACK(b)
                t.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(x1), pcbnew.FromMM(y1)))
                t.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(x2), pcbnew.FromMM(y2)))
                t.SetWidth(pcbnew.FromMM(width)); t.SetLayer(layer); t.SetNet(net); b.Add(t); nw += 1
    for v in find(netnode, 'via'):
        size, drill = re.search(r'_(\d+):(\d+)_um', v[1]).groups()
        via = pcbnew.PCB_VIA(b)
        via.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(int(v[2]) * k), pcbnew.FromMM(-int(v[3]) * k)))
        via.SetWidth(pcbnew.FromMM(int(size) / 1000)); via.SetDrill(pcbnew.FromMM(int(drill) / 1000))
        via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); via.SetNet(net); b.Add(via); nv += 1
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(pcbf, b)
b = pcbnew.LoadBoard(pcbf); b.BuildConnectivity()
print('segmentos', nw, 'vías', nv, 'sin rutear', b.GetConnectivity().GetUnconnectedCount(False))
print('drc', pcbnew.WriteDRCReport(b, pcbf.replace('.kicad_pcb', '_drc.rpt'), pcbnew.EDA_UNITS_MILLIMETRES, True))
