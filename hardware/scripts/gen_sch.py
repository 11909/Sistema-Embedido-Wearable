# -*- coding: utf-8 -*-
import uuid, re, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import kilib
from design import PARTS, CUSTOM, PWR_FLAGS

OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/wearable/kicad'
PROJ = 'wearable_runners'
os.makedirs(OUT, exist_ok=True)
U = lambda: str(uuid.uuid4())
ROOT = U()
G = 2.54

def fmt(v):
    s = ('%.4f' % v).rstrip('0').rstrip('.')
    return '0' if s in ('-0', '') else s

# ---------- símbolos propios ----------
def custom_symbol(name, libprefix=True):
    ref, fp, left, right, desc = CUSTOM[name]
    n = max(len(left), len(right))
    h = (n + 1) * G
    w = 10.16 if right else 7.62
    top = (n - 1) * G / 2
    full = ('Wearable:' if libprefix else '') + name
    s = ['(symbol "%s" (pin_names (offset 1.016)) (in_bom yes) (on_board yes)' % full]
    def prop(k, v, x, y, hide=False, just=''):
        s.append('  (property "%s" "%s" (at %s %s 0) (effects (font (size 1.27 1.27))%s%s))'
                 % (k, v, fmt(x), fmt(y), (' (justify %s)' % just) if just else '', ' hide' if hide else ''))
    prop('Reference', ref, -w, top + G * 1.5, just='left')
    prop('Value', name.replace('_', ' '), -w, -top - G * 1.5, just='left')
    prop('Footprint', fp, 0, 0, True)
    prop('Datasheet', '~', 0, 0, True)
    prop('ki_description', desc, 0, 0, True)
    s.append('  (symbol "%s_0_1" (rectangle (start %s %s) (end %s %s) (stroke (width 0.254) (type default)) (fill (type background))))'
             % (name, fmt(-w), fmt(top + G), fmt(w), fmt(-top - G)))
    s.append('  (symbol "%s_1_1"' % name)
    for i, (num, pname, typ) in enumerate(left):
        y = top - i * G
        s.append('    (pin %s line (at %s %s 0) (length 2.54) (name "%s" (effects (font (size 1.27 1.27)))) (number "%d" (effects (font (size 1.27 1.27)))))'
                 % (typ, fmt(-w - G), fmt(y), pname, num))
    for i, (num, pname, typ) in enumerate(right):
        y = top - i * G
        s.append('    (pin %s line (at %s %s 180) (length 2.54) (name "%s" (effects (font (size 1.27 1.27)))) (number "%d" (effects (font (size 1.27 1.27)))))'
                 % (typ, fmt(w + G), fmt(y), pname, num))
    s.append('  )')
    s.append(')')
    return '\n'.join(s)

# librería del proyecto
lib = ['(kicad_symbol_lib (version 20220914) (generator wearable_gen)']
for nm in CUSTOM:
    lib.append(custom_symbol(nm, libprefix=False))
lib.append(')')
open(os.path.join(OUT, 'Wearable.kicad_sym'), 'w').write('\n'.join(lib) + '\n')
open(os.path.join(OUT, 'sym-lib-table'), 'w').write(
    '(sym_lib_table\n  (lib (name "Wearable")(type "KiCad")(uri "${KIPRJMOD}/Wearable.kicad_sym")(options "")(descr "Símbolos del wearable"))\n)\n')

def symtext(lib_id):
    lb, nm = lib_id.split(':')
    if lb == 'Wearable':
        return custom_symbol(nm)
    return kilib.get_symbol(lb, nm)

used = sorted(set([p['lib'] for p in PARTS] + ['power:GND', 'power:+3V3', 'power:PWR_FLAG']))
libsyms = {lid: symtext(lid) for lid in used}
pinsof = {lid: kilib.pins(t) for lid, t in libsyms.items()}

items = []
counters = {'PWR': 0, 'FLG': 0}

def place_symbol(lib_id, ref, value, fp, x, y, extra_pins=None, hide_ref=False, rot=0):
    pins = pinsof[lib_id]
    s = ['(symbol (lib_id "%s") (at %s %s %d) (unit 1)' % (lib_id, fmt(x), fmt(y), rot),
         '  (in_bom %s) (on_board %s) (dnp no)' % (('no', 'no') if ref.startswith('#') else ('yes', 'yes')),
         '  (uuid %s)' % U()]
    ys = [p['y'] for p in pins] or [0]
    xs = [p['x'] for p in pins] or [0]
    top = max(ys) if pins else 0
    s.append('  (property "Reference" "%s" (at %s %s 0) (effects (font (size 1.27 1.27))%s))'
             % (ref, fmt(x), fmt(y - top - 3.81 if not ref.startswith('#') else y + 3), ' hide' if hide_ref else ''))
    s.append('  (property "Value" "%s" (at %s %s 0) (effects (font (size 1.27 1.27))))'
             % (value, fmt(x), fmt(y - min(ys) + 3.81 if not ref.startswith('#') else y + (-3.2 if 'GND' in lib_id or 'FLAG' in lib_id else -3.8))))
    s.append('  (property "Footprint" "%s" (at %s %s 0) (effects (font (size 1.27 1.27)) hide))' % (fp, fmt(x), fmt(y)))
    s.append('  (property "Datasheet" "~" (at %s %s 0) (effects (font (size 1.27 1.27)) hide))' % (fmt(x), fmt(y)))
    for p in pins:
        s.append('  (pin "%s" (uuid %s))' % (p['number'], U()))
    s.append('  (instances (project "%s" (path "/%s" (reference "%s") (unit 1))))' % (PROJ, ROOT, ref))
    s.append(')')
    items.append('\n'.join(s))

def wire(x1, y1, x2, y2):
    items.append('(wire (pts (xy %s %s) (xy %s %s)) (stroke (width 0) (type default)) (uuid %s))'
                 % (fmt(x1), fmt(y1), fmt(x2), fmt(y2), U()))

def label(net, x, y, ang):
    just = {0: 'left bottom', 90: 'left bottom', 180: 'right bottom', 270: 'right bottom'}[ang]
    items.append('(label "%s" (at %s %s %d) (fields_autoplaced) (effects (font (size 1.27 1.27)) (justify %s)) (uuid %s))'
                 % (net, fmt(x), fmt(y), ang, just, U()))

def power(net, x, y, out=(0, 1)):
    lid = {'GND': 'power:GND', '+3V3': 'power:+3V3'}[net]
    counters['PWR'] += 1
    if net == 'GND':
        rot = {(0, 1): 0, (-1, 0): 270, (1, 0): 90, (0, -1): 180}[out]
    else:
        rot = {(0, -1): 0, (-1, 0): 90, (1, 0): 270, (0, 1): 180}[out]
    place_symbol(lid, '#PWR%02d' % counters['PWR'], net, '', x, y, hide_ref=True, rot=rot)

def glabel(net, x, y, ang):
    just = {0: 'left', 180: 'right', 90: 'left', 270: 'right'}[ang]
    items.append('(global_label "%s" (shape passive) (at %s %s %d) (fields_autoplaced) (effects (font (size 1.27 1.27)) (justify %s)) (uuid %s) (property "Intersheetrefs" "${INTERSHEET_REFS}" (at %s %s 0) (effects (font (size 1.27 1.27)) hide)))'
                 % (net, fmt(x), fmt(y), ang, just, U(), fmt(x), fmt(y)))

def noconn(x, y):
    items.append('(no_connect (at %s %s) (uuid %s))' % (fmt(x), fmt(y), U()))

def text(t, x, y, size=1.27, bold=False):
    t = t.replace('"', '\\"')
    items.append('(text "%s" (at %s %s 0) (effects (font (size %s %s)%s) (justify left bottom)) (uuid %s))'
                 % (t, fmt(x), fmt(y), fmt(size), fmt(size), ' bold' if bold else '', U()))

dirv = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}  # pin angle -> outward dir (schematic coords, y down)
flagged = set()
for part in PARTS:
    lid = part['lib']; X, Y = part['pos']
    place_symbol(lid, part['ref'], part['value'], part['fp'], X, Y)
    for p in pinsof[lid]:
        net = part['nets'].get(p['number'], None)
        px, py = X + p['x'], Y - p['y']
        if p['type'] == 'no_connect' and net is None:
            continue
        if net is None:
            noconn(px, py); continue
        dx, dy = dirv[int(p['angle']) % 360]
        L = 5.08
        ex, ey = px + dx * L, py + dy * L
        wire(px, py, ex, ey)
        if net in ('GND', '+3V3'):
            # alarga un poco y coloca el símbolo de alimentación
            if dy == 0:
                glabel(net, ex, ey, 180 if dx < 0 else 0)
            else:
                power(net, ex, ey, (dx, dy))
        else:
            ang = {(-1, 0): 180, (1, 0): 0, (0, 1): 270, (0, -1): 90}[(dx, dy)]
            label(net, ex, ey, ang)

# PWR_FLAGs
fx = 30
for net in PWR_FLAGS:
    counters['FLG'] += 1
    x, y = fx, 270
    place_symbol('power:PWR_FLAG', '#FLG%02d' % counters['FLG'], 'PWR_FLAG', '', x, y, hide_ref=True)
    wire(x, y, x, y + 5.08)
    if net == 'GND':
        power('GND', x, y + 5.08)
    else:
        label(net, x, y + 5.08, 0)
    fx += 25

# Notas
text('WEARABLE IoT PARA CORREDORES - Nano ESP32 + MAX30102 + MPU-6050', 20, 18, 2.5, True)
text('ALIMENTACIÓN: LiPo 3.7 V -> TP4056 (carga USB-C + protección) -> interruptor -> LDO AP2112K-3.3 -> pin 3V3 del Nano', 20, 30, 1.5)
text('MEDICIÓN DE BATERÍA: divisor 100k/100k -> A0 (Vadc = Vbat/2; 4.2 V -> 2.1 V)', 20, 105, 1.5)
text('MOTOR HÁPTICO: 2N2222 en conmutación, R3 = 1k (Ib ~ 2.6 mA), R4 = 100k evita encendido al arrancar,', 20, 165, 1.5)
text('D1 = diodo flyback 1N4148W. Motor de 3 V alimentado de VBAT (3.0-4.2 V).', 20, 170, 1.5)
text('MICROCONTROLADOR', 180, 90, 1.5, True)
text('SENSORES I2C (bus SDA=A4 / SCL=A5, 3.3 V; los módulos ya traen pull-ups)', 285, 45, 1.5, True)
text('INTERFAZ: buzzer pasivo por PWM y botón con pull-up interno', 240, 190, 1.5, True)
text('BANDERAS DE ALIMENTACIÓN (ERC)', 20, 262, 1.5)

hdr = ['(kicad_sch (version 20230121) (generator eeschema)',
       '  (uuid %s)' % ROOT,
       '  (paper "A3")',
       '  (title_block (title "Wearable IoT para corredores") (date "2026-12-11") (rev "1.0")',
       '    (company "ESCOM - IPN") (comment 1 "IoT Embedded Systems") (comment 2 "Arduino Nano ESP32 + MAX30102 + MPU-6050"))',
       '  (lib_symbols']
for lid in used:
    hdr.append(libsyms[lid])
hdr.append('  )')
tail = ['  (sheet_instances (path "/" (page "1")))', ')']
open(os.path.join(OUT, PROJ + '.kicad_sch'), 'w').write('\n'.join(hdr + items + tail) + '\n')
print('ok', len(items))
