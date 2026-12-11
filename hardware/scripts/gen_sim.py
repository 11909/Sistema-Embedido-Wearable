# -*- coding: utf-8 -*-
"""Genera esquemáticos KiCad 7 listos para el simulador (ngspice)."""
import uuid, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import kilib
OUT = '/home/claude/wearable/kicad/simulacion'
os.makedirs(OUT, exist_ok=True)
U = lambda: str(uuid.uuid4())
def fmt(v):
    s = ('%.4f' % v).rstrip('0').rstrip('.')
    return '0' if s in ('-0', '') else s

MODELS = """* Modelos SPICE del wearable IoT
.model Q2N2222 NPN(IS=14.34F XTI=3 EG=1.11 VAF=74.03 BF=255.9 NE=1.307 ISE=14.34F IKF=0.2847 XTB=1.5 BR=6.092 NC=2 ISC=0 IKR=0 RC=1 CJC=7.306P MJC=0.3416 VJC=0.75 FC=0.5 CJE=22.01P MJE=0.377 VJE=0.75 TR=46.91N TF=411.1P ITF=0.6 VTF=1.7 XTF=3 RB=10)
.model D1N4148 D(IS=4.352n N=1.906 BV=110 IBV=0.0001 RS=0.6458 CJO=0.7048p VJ=0.869 M=0.03 FC=0.5 TT=3.48n)
* AP2112K-3.3 modelo de comportamiento: 3.3 V, Rdo 0.4 ohm, Iq 55 uA, EN activo > 1 V
.subckt AP2112 VIN GND EN VOUT
Breg n1 GND V = (V(EN,GND) > 1.0) ? min(3.3, max(V(VIN,GND), 0)) : 0
Vsense n1 n2 0
Rdo n2 VOUT 0.4
Bin VIN GND I = I(Vsense) + 55u
.ends
"""
open(os.path.join(OUT, 'modelos.lib'), 'w').write(MODELS)

def build(name, title, parts, texts, directive):
    root = U(); items = []
    used = sorted(set([p['lib'] for p in parts] + ['power:GND']))
    syms = {l: kilib.get_symbol(*l.split(':')) for l in used}
    pins = {l: kilib.pins(t) for l, t in syms.items()}
    cnt = {'n': 0}
    def place(lib, ref, value, x, y, props, rot=0):
        s = ['(symbol (lib_id "%s") (at %s %s %d) (unit 1) (in_bom yes) (on_board yes) (dnp no)' % (lib, fmt(x), fmt(y), rot),
             '  (uuid %s)' % U()]
        ys = [p['y'] for p in pins[lib]] or [0]
        hide = ref.startswith('#')
        s.append('  (property "Reference" "%s" (at %s %s 0) (effects (font (size 1.27 1.27))%s (justify left)))' % (ref, fmt(x + 3.5), fmt(y - 1.5), ' hide' if hide else ''))
        s.append('  (property "Value" "%s" (at %s %s 0) (effects (font (size 1.27 1.27))%s (justify left)))' % (value, fmt(x + 3.5), fmt(y + 1.5), ' hide' if hide else ''))
        s.append('  (property "Footprint" "" (at %s %s 0) (effects (font (size 1.27 1.27)) hide))' % (fmt(x), fmt(y)))
        s.append('  (property "Datasheet" "~" (at %s %s 0) (effects (font (size 1.27 1.27)) hide))' % (fmt(x), fmt(y)))
        for k, v in props.items():
            s.append('  (property "%s" "%s" (at %s %s 0) (effects (font (size 1.27 1.27)) hide))' % (k, v, fmt(x), fmt(y)))
        for p in pins[lib]:
            s.append('  (pin "%s" (uuid %s))' % (p['number'], U()))
        s.append('  (instances (project "%s" (path "/%s" (reference "%s") (unit 1))))' % (name, root, ref))
        s.append(')')
        items.append('\n'.join(s))
    dirv = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}
    for p in parts:
        X, Y = p['pos']
        place(p['lib'], p['ref'], p['value'], X, Y, p.get('props', {}))
        for pin in pins[p['lib']]:
            net = p['nets'].get(pin['number'])
            px, py = X + pin['x'], Y - pin['y']
            if net is None:
                if pin['type'] != 'no_connect':
                    items.append('(no_connect (at %s %s) (uuid %s))' % (fmt(px), fmt(py), U()))
                continue
            dx, dy = dirv[int(pin['angle']) % 360]
            ex, ey = px + dx * 5.08, py + dy * 5.08
            items.append('(wire (pts (xy %s %s) (xy %s %s)) (stroke (width 0) (type default)) (uuid %s))' % (fmt(px), fmt(py), fmt(ex), fmt(ey), U()))
            if net == 'GND' and dy != 0:
                cnt['n'] += 1
                rot = 0 if dy > 0 else 180
                place('power:GND', '#PWR%02d' % cnt['n'], 'GND', ex, ey, {}, rot)
            else:
                ang = {(-1, 0): 180, (1, 0): 0, (0, 1): 270, (0, -1): 90}[(dx, dy)]
                just = {0: 'left bottom', 90: 'left bottom', 180: 'right bottom', 270: 'right bottom'}[ang]
                if net == 'GND':
                    items.append('(global_label "GND" (shape passive) (at %s %s %d) (fields_autoplaced) (effects (font (size 1.27 1.27)) (justify %s)) (uuid %s) (property "Intersheetrefs" "${INTERSHEET_REFS}" (at %s %s 0) (effects (font (size 1.27 1.27)) hide)))'
                                 % (fmt(ex), fmt(ey), ang, just.split()[0], U(), fmt(ex), fmt(ey)))
                else:
                    items.append('(label "%s" (at %s %s %d) (fields_autoplaced) (effects (font (size 1.27 1.27)) (justify %s)) (uuid %s))'
                                 % (net, fmt(ex), fmt(ey), ang, just, U()))
    for t, x, y, sz in texts + [(directive, 20, 160, 1.8)]:
        t = t.replace('"', '\\"')
        items.append('(text "%s" (at %s %s 0) (effects (font (size %s %s)) (justify left bottom)) (uuid %s))' % (t, fmt(x), fmt(y), fmt(sz), fmt(sz), U()))
    hdr = ['(kicad_sch (version 20230121) (generator eeschema)', '  (uuid %s)' % root, '  (paper "A4")',
           '  (title_block (title "%s") (company "ESCOM - IPN") (comment 1 "Wearable IoT para corredores - simulación SPICE"))' % title,
           '  (lib_symbols'] + [syms[l] for l in used] + ['  )']
    tail = ['  (sheet_instances (path "/" (page "1")))', ')']
    open(os.path.join(OUT, name + '.kicad_sch'), 'w').write('\n'.join(hdr + items + tail) + '\n')
    open(os.path.join(OUT, name + '.kicad_pro'), 'w').write('{"meta":{"filename":"%s.kicad_pro","version":1},"boards":[],"sheets":[],"text_variables":{}}\n' % name)

LIB = {'Sim.Library': 'modelos.lib'}

# ---------- 1) Batería -> LDO + divisor ADC (barrido DC) ----------
build('sim_bateria_ldo_adc', 'Simulación 1: batería, LDO AP2112 y divisor al ADC',
      [
          dict(ref='V1', lib='Simulation_SPICE:VDC', value='3.7', pos=(40, 90), nets={'1': 'VBAT', '2': 'GND'},
               props={'Sim.Device': 'V', 'Sim.Type': 'DC', 'Sim.Pins': '1=+ 2=-', 'Sim.Params': 'dc=3.7'}),
          dict(ref='U2', lib='Regulator_Linear:AP2112K-3.3', value='AP2112K-3.3', pos=(90, 80),
               nets={'1': 'VBAT', '2': 'GND', '3': 'VBAT', '4': None, '5': 'V3V3'},
               props=dict(LIB, **{'Sim.Name': 'AP2112', 'Sim.Device': 'SUBCKT', 'Sim.Pins': '1=VIN 2=GND 3=EN 5=VOUT'})),
          dict(ref='C1', lib='Device:C', value='1u', pos=(70, 110), nets={'1': 'VBAT', '2': 'GND'}),
          dict(ref='C2', lib='Device:C', value='10u', pos=(120, 110), nets={'1': 'V3V3', '2': 'GND'}),
          dict(ref='R5', lib='Device:R', value='27.5', pos=(135, 110), nets={'1': 'V3V3', '2': 'GND'}),
          dict(ref='R1', lib='Device:R', value='100k', pos=(160, 70), nets={'1': 'VBAT', '2': 'VBAT_SENSE'}),
          dict(ref='R2', lib='Device:R', value='100k', pos=(160, 100), nets={'1': 'VBAT_SENSE', '2': 'GND'}),
          dict(ref='C4', lib='Device:C', value='100n', pos=(180, 100), nets={'1': 'VBAT_SENSE', '2': 'GND'}),
      ],
      [('Barrido de la batería LiPo de 3.0 V a 4.2 V. R5 = 27.5 ohm modela ~120 mA de consumo', 20, 30, 1.5),
       ('(ESP32-S3 con BLE + MAX30102 + MPU-6050). Graficar V(V3V3), V(VBAT) y V(VBAT_SENSE).', 20, 35, 1.5),
       ('ADC (12 bits, 3.3 V): cuentas = V(VBAT_SENSE) / 3.3 * 4095', 20, 40, 1.5)],
      '.dc V1 3.0 4.2 0.01')

# ---------- 2) Driver del motor háptico (transitorio) ----------
build('sim_motor_haptico', 'Simulación 2: driver del motor vibrador con 2N2222 y diodo flyback',
      [
          dict(ref='V1', lib='Simulation_SPICE:VDC', value='3.7', pos=(40, 90), nets={'1': 'VBAT', '2': 'GND'},
               props={'Sim.Device': 'V', 'Sim.Type': 'DC', 'Sim.Pins': '1=+ 2=-', 'Sim.Params': 'dc=3.7'}),
          dict(ref='V2', lib='Simulation_SPICE:VPULSE', value='GPIO D6', pos=(60, 120), nets={'1': 'MOTOR_CTRL', '2': 'GND'},
               props={'Sim.Device': 'V', 'Sim.Type': 'PULSE', 'Sim.Pins': '1=+ 2=-',
                      'Sim.Params': 'y1=0 y2=3.3 td=1m tr=50n tf=50n tw=10m per=20m'}),
          dict(ref='R3', lib='Device:R', value='1k', pos=(85, 110), nets={'1': 'MOTOR_CTRL', '2': 'Q1_B'}),
          dict(ref='R4', lib='Device:R', value='100k', pos=(100, 130), nets={'1': 'Q1_B', '2': 'GND'}),
          dict(ref='Q1', lib='Simulation_SPICE:NPN', value='2N2222', pos=(125, 110), nets={'1': 'MOTOR_N', '2': 'Q1_B', '3': 'GND'},
               props=dict(LIB, **{'Sim.Name': 'Q2N2222', 'Sim.Device': 'NPN', 'Sim.Pins': '1=C 2=B 3=E'})),
          dict(ref='R6', lib='Device:R', value='40', pos=(150, 55), nets={'1': 'VBAT', '2': 'M_MID'}),
          dict(ref='L1', lib='Device:L', value='1m', pos=(150, 80), nets={'1': 'M_MID', '2': 'MOTOR_N'}),
          dict(ref='D1', lib='Simulation_SPICE:D', value='1N4148', pos=(175, 70), nets={'1': 'VBAT', '2': 'MOTOR_N'},
               props=dict(LIB, **{'Sim.Name': 'D1N4148', 'Sim.Device': 'D', 'Sim.Pins': '1=K 2=A'})),
      ],
      [('Motor vibrador modelado como R6 = 40 ohm (devanado, ~70-90 mA) en serie con L1 = 1 mH.', 20, 30, 1.5),
       ('El GPIO D6 (3.3 V) enciende el motor 10 ms cada 20 ms. Graficar V(MOTOR_N), I(R6) e I(D1).', 20, 35, 1.5),
       ('Prueba: borrar D1 y volver a simular para ver el pico de voltaje sin diodo flyback.', 20, 40, 1.5)],
      '.tran 1u 45m')
print('ok')
