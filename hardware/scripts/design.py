# -*- coding: utf-8 -*-
"""Definición única del circuito del wearable: partes, pines y redes.
La usan el generador del esquemático y el del PCB."""

# Pines del firmware (ajustar aquí si el firmware usa otros)
PIN_BUZZER = 'D9'
PIN_MOTOR = 'D6'
PIN_BTN = 'D2'
PIN_MAX_INT = 'D3'
PIN_MPU_INT = 'D4'
PIN_VBAT = 'A0'

# Arduino Nano ESP32 (ABX00092): número de pin del header -> nombre
NANO_PINS = {
    1: 'D1/TX', 2: 'D0/RX', 3: 'RST', 4: 'GND', 5: 'D2', 6: 'D3', 7: 'D4', 8: 'D5',
    9: 'D6', 10: 'D7', 11: 'D8', 12: 'D9', 13: 'D10', 14: 'D11/COPI', 15: 'D12/CIPO',
    16: 'D13/SCK', 17: '3V3', 18: 'B0', 19: 'A0', 20: 'A1', 21: 'A2', 22: 'A3',
    23: 'A4/SDA', 24: 'A5/SCL', 25: 'A6', 26: 'A7', 27: 'VBUS', 28: 'B1', 29: 'GND', 30: 'VIN',
}

def nano_pin(name):
    for n, v in NANO_PINS.items():
        if v.split('/')[0] == name:
            return n
    raise KeyError(name)

nano_nets = {4: 'GND', 29: 'GND', 17: '+3V3', 23: 'SDA', 24: 'SCL',
             nano_pin(PIN_BUZZER): 'BUZZER', nano_pin(PIN_MOTOR): 'MOTOR_CTRL',
             nano_pin(PIN_BTN): 'BTN', nano_pin(PIN_MAX_INT): 'MAX_INT',
             nano_pin(PIN_MPU_INT): 'MPU_INT', nano_pin(PIN_VBAT): 'VBAT_SENSE'}

# Cada parte: ref, lib_id, value, footprint, pos(x,y mm en el esquemático), nets {pin: net}
PARTS = [
    # --- Microcontrolador ---
    dict(ref='A1', lib='Wearable:Arduino_Nano_ESP32', value='Arduino Nano ESP32 (ABX00092)',
         fp='Module:Arduino_Nano', pos=(200, 120),
         nets={str(k): v for k, v in nano_nets.items()}),
    # --- Alimentación ---
    dict(ref='J1', lib='Connector_Generic:Conn_01x02', value='LiPo 3.7V 500mAh',
         fp='Connector_JST:JST_PH_S2B-PH-K_1x02_P2.00mm_Horizontal', pos=(30, 55),
         nets={'1': 'BAT_P', '2': 'GND'}),
    dict(ref='U1', lib='Wearable:TP4056_Module', value='TP4056 USB-C c/protección',
         fp='Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical', pos=(65, 55),
         nets={'1': 'BAT_P', '2': 'GND', '3': 'VBAT_OUT', '4': 'GND'}),
    dict(ref='SW1', lib='Switch:SW_SPDT', value='Encendido',
         fp='Button_Switch_THT:SW_Slide_SPDT_Angled_CK_OS102011MA1Q', pos=(100, 55),
         nets={'2': 'VBAT_OUT', '1': 'VBAT', '3': None}),
    dict(ref='U2', lib='Regulator_Linear:AP2112K-3.3', value='AP2112K-3.3',
         fp='Package_TO_SOT_SMD:SOT-23-5', pos=(140, 55),
         nets={'1': 'VBAT', '2': 'GND', '3': 'VBAT', '4': None, '5': '+3V3'}),
    dict(ref='C1', lib='Device:C', value='1uF', fp='Capacitor_SMD:C_0805_2012Metric', pos=(125, 75),
         nets={'1': 'VBAT', '2': 'GND'}),
    dict(ref='C2', lib='Device:C', value='1uF', fp='Capacitor_SMD:C_0805_2012Metric', pos=(160, 75),
         nets={'1': '+3V3', '2': 'GND'}),
    dict(ref='C3', lib='Device:C', value='10uF', fp='Capacitor_SMD:C_0805_2012Metric', pos=(172, 75),
         nets={'1': '+3V3', '2': 'GND'}),
    # --- Medición de batería ---
    dict(ref='R1', lib='Device:R', value='100k', fp='Resistor_SMD:R_0805_2012Metric', pos=(60, 125),
         nets={'1': 'VBAT', '2': 'VBAT_SENSE'}),
    dict(ref='R2', lib='Device:R', value='100k', fp='Resistor_SMD:R_0805_2012Metric', pos=(90, 125),
         nets={'1': 'VBAT_SENSE', '2': 'GND'}),
    dict(ref='C4', lib='Device:C', value='100nF', fp='Capacitor_SMD:C_0805_2012Metric', pos=(120, 125),
         nets={'1': 'VBAT_SENSE', '2': 'GND'}),
    # --- Motor háptico ---
    dict(ref='M1', lib='Motor:Motor_DC', value='Motor vibrador 3V',
         fp='Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical', pos=(60, 192),
         nets={'1': 'VBAT', '2': 'MOTOR_N'}),
    dict(ref='D1', lib='Diode:1N4148W', value='1N4148W', fp='Diode_SMD:D_SOD-123', pos=(100, 192),
         nets={'1': 'VBAT', '2': 'MOTOR_N'}),
    dict(ref='Q1', lib='Transistor_BJT:PN2222A', value='2N2222 (PN2222A)',
         fp='Package_TO_SOT_THT:TO-92_Inline', pos=(70, 228),
         nets={'3': 'MOTOR_N', '2': 'Q1_B', '1': 'GND'}),
    dict(ref='R3', lib='Device:R', value='1k', fp='Resistor_SMD:R_0805_2012Metric', pos=(40, 228),
         nets={'1': 'MOTOR_CTRL', '2': 'Q1_B'}),
    dict(ref='R4', lib='Device:R', value='100k', fp='Resistor_SMD:R_0805_2012Metric', pos=(100, 228),
         nets={'1': 'Q1_B', '2': 'GND'}),
    # --- Sensores (módulos) ---
    dict(ref='U3', lib='Wearable:MAX30102_Module', value='MAX30102 (cara inferior)',
         fp='Connector_PinHeader_2.54mm:PinHeader_1x07_P2.54mm_Vertical', pos=(320, 70),
         nets={'1': '+3V3', '2': 'SCL', '3': 'SDA', '4': 'MAX_INT', '5': None, '6': None, '7': 'GND'}),
    dict(ref='U4', lib='Wearable:MPU6050_GY521', value='MPU-6050 (GY-521)',
         fp='Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical', pos=(320, 140),
         nets={'1': '+3V3', '2': 'GND', '3': 'SCL', '4': 'SDA', '5': None, '6': None, '7': 'GND', '8': 'MPU_INT'}),
    # --- Interfaz ---
    dict(ref='BZ1', lib='Wearable:Buzzer_Module', value='Buzzer pasivo 80dB',
         fp='Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical', pos=(320, 205),
         nets={'1': 'BUZZER', '2': '+3V3', '3': 'GND'}),
    dict(ref='SW2', lib='Switch:SW_Push', value='Botón', fp='Button_Switch_THT:SW_PUSH_6mm', pos=(250, 215),
         nets={'1': 'BTN', '2': 'GND'}),
]

# Símbolos propios: name -> (ref, footprint, pines izq [(num,nombre,tipo)], pines der, descripción)
CUSTOM = {
    'Arduino_Nano_ESP32': ('A', 'Module:Arduino_Nano',
        [(30, 'VIN', 'power_in'), (27, 'VBUS', 'power_in'), (17, '3V3', 'power_in'), (3, 'RST', 'input'),
         (18, 'B0', 'bidirectional'), (28, 'B1', 'bidirectional'),
         (19, 'A0', 'bidirectional'), (20, 'A1', 'bidirectional'), (21, 'A2', 'bidirectional'),
         (22, 'A3', 'bidirectional'), (23, 'A4/SDA', 'bidirectional'), (24, 'A5/SCL', 'bidirectional'),
         (25, 'A6', 'bidirectional'), (26, 'A7', 'bidirectional'), (4, 'GND', 'power_in'), (29, 'GND', 'power_in')],
        [(2, 'D0/RX', 'bidirectional'), (1, 'D1/TX', 'bidirectional'), (5, 'D2', 'bidirectional'),
         (6, 'D3', 'bidirectional'), (7, 'D4', 'bidirectional'), (8, 'D5', 'bidirectional'),
         (9, 'D6', 'bidirectional'), (10, 'D7', 'bidirectional'), (11, 'D8', 'bidirectional'),
         (12, 'D9', 'bidirectional'), (13, 'D10', 'bidirectional'), (14, 'D11/COPI', 'bidirectional'),
         (15, 'D12/CIPO', 'bidirectional'), (16, 'D13/SCK', 'bidirectional')],
        'Arduino Nano ESP32 (u-blox NORA-W106, ESP32-S3), lógica 3.3 V'),
    'MAX30102_Module': ('U', 'Connector_PinHeader_2.54mm:PinHeader_1x07_P2.54mm_Vertical',
        [(1, 'VIN', 'power_in'), (2, 'SCL', 'input'), (3, 'SDA', 'bidirectional'), (4, 'INT', 'output'),
         (5, 'IRD', 'passive'), (6, 'RD', 'passive'), (7, 'GND', 'power_in')], [],
        'Módulo MAX30102 (PPG rojo/IR + SpO2), I2C 0x57'),
    'MPU6050_GY521': ('U', 'Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical',
        [(1, 'VCC', 'power_in'), (2, 'GND', 'power_in'), (3, 'SCL', 'input'), (4, 'SDA', 'bidirectional'),
         (5, 'XDA', 'passive'), (6, 'XCL', 'passive'), (7, 'AD0', 'input'), (8, 'INT', 'output')], [],
        'Módulo GY-521 MPU-6050 (acelerómetro + giroscopio), I2C 0x68 con AD0=GND'),
    'TP4056_Module': ('U', 'Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical',
        [(1, 'B+', 'passive'), (2, 'B-', 'passive')], [(3, 'OUT+', 'power_out'), (4, 'OUT-', 'passive')],
        'Módulo cargador TP4056 USB-C con protección DW01 (B+/B- a la batería, OUT+/OUT- a la carga)'),
    'Buzzer_Module': ('BZ', 'Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical',
        [(1, 'I/O', 'input'), (2, 'VCC', 'power_in'), (3, 'GND', 'power_in')], [],
        'Módulo buzzer pasivo (se excita con PWM)'),
}

PWR_FLAGS = ['GND', 'BAT_P', 'VBAT_OUT', 'VBAT']
