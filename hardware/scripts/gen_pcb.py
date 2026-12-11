# -*- coding: utf-8 -*-
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import pcbnew
from design import PARTS

OUT = '/home/claude/wearable/kicad/wearable_runners.kicad_pcb'
FPDIR = '/usr/share/kicad/footprints'
W, H = 74.0, 50.0          # tamaño de la placa (mm)
OX, OY = 100.0, 100.0      # origen en la hoja
mm = pcbnew.FromMM
def P(x, y): return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))

# posiciones: ref -> (x, y, rotación, cara)   (cara 'B' = inferior)
PLACE = {   # ref -> (centro x, centro y, rotación, cara)
    'A1':  (22.9, 12.5, 270, 'F'),   # Nano ESP32 horizontal, USB-C al borde izquierdo
    'BZ1': (57.0, 17.0, 0, 'F'),
    'U4':  (66.0, 14.5, 0, 'F'),     # MPU-6050
    'J1':  (6.0, 35.0, 90, 'F'),     # batería LiPo (JST-PH)
    'U1':  (13.0, 35.0, 0, 'F'),     # TP4056
    'C1':  (19.0, 31.0, 90, 'F'),
    'U2':  (23.0, 31.0, 0, 'F'),     # LDO
    'C2':  (27.0, 31.0, 90, 'F'),
    'C3':  (30.0, 31.0, 90, 'F'),
    'SW1': (22.0, 46.5, 0, 'F'),     # interruptor en el borde inferior
    'U3':  (42.0, 41.0, 90, 'B'),    # MAX30102 en la cara inferior (contacto con la piel)
    'R1':  (38.5, 29.0, 0, 'F'),
    'R2':  (38.5, 32.0, 0, 'F'),
    'C4':  (43.5, 30.5, 90, 'F'),
    'SW2': (55.0, 30.5, 0, 'F'),     # botón
    'Q1':  (64.0, 30.0, 0, 'F'),
    'R3':  (56.0, 38.0, 0, 'F'),
    'R4':  (56.0, 41.5, 0, 'F'),
    'D1':  (63.5, 38.5, 0, 'F'),
    'M1':  (70.0, 37.0, 0, 'F'),     # cables del motor vibrador
}

board = pcbnew.BOARD()
ds = board.GetDesignSettings()
ds.SetCopperLayerCount(2)
# reglas básicas (fabricables por JLCPCB/PCBWay)
ds.m_TrackMinWidth = mm(0.2)
ds.m_MinClearance = mm(0.2)
ds.m_ViasMinSize = mm(0.6)
nc = ds.m_NetSettings.m_DefaultNetClass
nc.SetTrackWidth(mm(0.3)); nc.SetClearance(mm(0.2)); nc.SetViaDiameter(mm(0.7)); nc.SetViaDrill(mm(0.35))

nets = {}
def net(name):
    if name not in nets:
        n = pcbnew.NETINFO_ITEM(board, name)
        board.Add(n)
        nets[name] = n
    return nets[name]

for part in PARTS:
    lib, name = part['fp'].split(':')
    fp = pcbnew.FootprintLoad(os.path.join(FPDIR, lib + '.pretty'), name)
    fp.SetReference(part['ref'])
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    fp.SetValue(part['value'])
    x, y, rot, side = PLACE[part['ref']]
    fp.SetPosition(P(x, y))
    fp.SetOrientationDegrees(rot)
    board.Add(fp)
    if side == 'B':
        fp.Flip(fp.GetPosition(), False)
    bb = fp.GetBoundingBox(False, False)
    c = bb.GetCenter(); tgt = P(x, y)
    fp.Move(pcbnew.VECTOR2I(tgt.x - c.x, tgt.y - c.y))
    for pad in fp.Pads():
        n = part['nets'].get(pad.GetNumber())
        if n:
            pad.SetNet(net(n))

# contorno con esquinas redondeadas
r = 3.0
def seg(x1, y1, x2, y2):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(P(x1, y1)); s.SetEnd(P(x2, y2)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1)); board.Add(s)
def arc(cx, cy, sx, sy, ang):
    a = pcbnew.PCB_SHAPE(board); a.SetShape(pcbnew.SHAPE_T_ARC)
    a.SetCenter(P(cx, cy)); a.SetStart(P(sx, sy)); a.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(ang, pcbnew.DEGREES_T))
    a.SetLayer(pcbnew.Edge_Cuts); a.SetWidth(mm(0.1)); board.Add(a)
seg(r, 0, W - r, 0); seg(W, r, W, H - r); seg(W - r, H, r, H); seg(0, H - r, 0, r)
arc(W - r, r, W - r, 0, 90); arc(W - r, H - r, W, H - r, 90); arc(r, H - r, r, H, 90); arc(r, r, 0, r, 90)

# barrenos para el brazalete (M2)
for hi, (hx, hy) in enumerate([(W - 3.5, H - 3.5), (3.5, H - 3.5), (W - 3.5, 3.5)]):
    fp = pcbnew.FootprintLoad(os.path.join(FPDIR, 'MountingHole.pretty'), 'MountingHole_2.2mm_M2')
    fp.SetReference('H%d' % (hi + 1))
    fp.SetFPID(pcbnew.LIB_ID('MountingHole', 'MountingHole_2.2mm_M2'))
    fp.SetPosition(P(hx, hy)); fp.Reference().SetVisible(False); board.Add(fp)

def rect_zone(layer, x1, y1, x2, y2, netname=None, keepout=False, name=''):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    if keepout:
        z.SetIsRuleArea(True); z.SetDoNotAllowCopperPour(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True)
        ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu); z.SetLayerSet(ls)
        z.SetZoneName(name)
    else:
        z.SetNet(net(netname)); z.SetLocalClearance(mm(0.3)); z.SetMinThickness(mm(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    ol = z.Outline(); ol.NewOutline()
    for (x, y) in [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]:
        ol.Append(mm(OX + x), mm(OY + y))
    board.Add(z)
    return z

# zona libre de cobre para la antena del módulo NORA-W106 (extremo opuesto al USB-C)
rect_zone(pcbnew.F_Cu, 43.4, 3.0, 47.5, 22.0, keepout=True, name='Antena NORA-W106 (keep-out)')
# planos de tierra en ambas caras
for L in (pcbnew.F_Cu, pcbnew.B_Cu):
    rect_zone(L, 0.3, 0.3, W - 0.3, H - 0.3, 'GND')

# textos
def text(t, x, y, layer=pcbnew.F_SilkS, size=1.0):
    tx = pcbnew.PCB_TEXT(board); tx.SetText(t); tx.SetPosition(P(x, y)); tx.SetLayer(layer)
    tx.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))); tx.SetTextThickness(mm(size * 0.15))
    if layer == pcbnew.B_SilkS: tx.SetMirrored(True)
    board.Add(tx)
text('Wearable IoT Runners v1.0 - ESCOM IPN', 50, 47.5, size=0.9)
text('MAX30102 -> PIEL', 42, 36.5, pcbnew.B_SilkS, 0.9)
text('ANT', 45.4, 23.5, size=0.8)

pcbnew.SaveBoard(OUT, board)
board = pcbnew.LoadBoard(OUT)
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
pcbnew.SaveBoard(OUT, board)
print('saved', OUT, len(nets), 'nets')
