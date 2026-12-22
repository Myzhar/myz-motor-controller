"""Single source of truth for the Motor IO Carrier: parts, nets, footprints and placement.

Module pin map comes from WeAct's STM32G474 Core Board V1.0 (QFN48) schematic and board
outline: top view, USB-C on the left, pads numbered left to right.
  Row A (top edge)    = P2 even pins, Row B = P2 odd pins
  Row C (bottom inner)= P1 even pins, Row D (bottom edge) = P1 odd pins
5 V tolerance (FT) and alternate functions checked against ST DS12288 tables 12 and 13.
"""

BOARD_W, BOARD_H = 80.0, 50.0
HOLES = [(4, 4), (76, 4), (4, 46), (76, 46)]

# Module placement: top-left corner of the WeAct board on the carrier (mm)
MOD_X, MOD_Y = 8.0, 11.0
MOD_W, MOD_H = 36.28, 28.14
COL0 = 6.97          # first column from the module left (USB) edge
PITCH = 2.54
ROW_Y = {"A": 1.37, "B": 3.91, "C": 24.23, "D": 26.77}

MODULE_ROWS = {
    "A": ["3V3", "GND", "PB11", "VREF+", "PB1", "PC4", "PA6", "PA4", "PA2", "PA0", "PC15", "PC13"],
    "B": ["3V3", "GND", "PB10", "PB2", "PB0", "PA7", "PA5", "PA3", "PA1", "NRST", "PC14", "VB"],
    "C": ["VCC", "GND", "PB13", "PB15", "PA8", "PA10", "PA12", "PC10", "PB3", "PB5", "PB7", "PB9"],
    "D": ["VCC", "GND", "PB12", "PB14", "PC6", "PA9", "PA11", "PA15", "PC11", "PB4", "PB6", "PB8_BOOT0"],
}

# Signal name on the module -> carrier net
MODULE_NETS = {
    "3V3": "+3V3", "GND": "GND", "VCC": "+5V",
    # Encoder 1: TIM4 encoder mode, hardware index on TIM4_ETR
    "PB6": "PB6_TIM4_CH1", "PB7": "PB7_TIM4_CH2", "PA8": "PA8_TIM4_ETR",
    # Encoder 2: TIM3 encoder mode, index by EXTI on PC11 (or TIM3_ETR on PB3 via JP1)
    "PB4": "PB4_TIM3_CH1", "PB5": "PB5_TIM3_CH2", "PC11": "PC11_ENC2_X", "PB3": "PB3_SWO",
    # Sabertooth: USART2
    "PA2": "PA2_USART2_TX", "PA15": "PA15_USART2_RX",
    # Jetson: USART1
    "PA9": "PA9_USART1_TX", "PA10": "PA10_USART1_RX",
    # E-stop
    "PC10": "PC10_ESTOP",
    # LOG port: USART3, used for logging when SWO is disabled (JP1 on 2-3)
    "PB10": "PB10_LOG_TX", "PB11": "PB11_LOG_RX",
    # AUX header
    "PB13": "PB13_AUX", "PB14": "PB14_AUX", "PC4": "PC4_AUX", "PB9": "PB9_AUX",
    # RC receiver inputs (3.3 V side of the 74LVC125A buffer)
    #   RC1 PA3: TIM2_CH4 (PWM/PPM) or LPUART1_RX (SBUS/iBUS); RC2 PA1: TIM2_CH2;
    #   RC3 PA0: TIM2_CH1; RC4 PB2: TIM5_CH1 (or TIM20_CH1)
    "PA3": "PA3_RC1", "PA1": "PA1_RC2", "PA0": "PA0_RC3", "PB2": "PB2_RC4",
    # Debug
    "NRST": "NRST",
}

# 5 V tolerance of every module pin we connect (DS12288 table 12), checked by verify.py
FT_REQUIRED = ["PB6", "PB7", "PA8", "PB4", "PB5", "PC11", "PB3", "PA15", "PC10", "PC4", "PB9"]


def module_pads():
    """Yield (pad_name, signal, x, y) in carrier coordinates."""
    for row, sigs in MODULE_ROWS.items():
        for c, sig in enumerate(sigs):
            yield f"{row}{c + 1}", sig, MOD_X + COL0 + PITCH * c, MOD_Y + ROW_Y[row]


FP = {
    "R": "Resistor_SMD:R_0603_1608Metric",
    "C": "Capacitor_SMD:C_0603_1608Metric",
    "C0805": "Capacitor_SMD:C_0805_2012Metric",
    "D": "Diode_SMD:D_SOD-123",
    "LED": "LED_SMD:LED_0603_1608Metric",
    "XH2": "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical",
    "XH3": "Connector_JST:JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical",
    "XH4": "Connector_JST:JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical",
    "XH5": "Connector_JST:JST_XH_B5B-XH-A_1x05_P2.50mm_Vertical",
    "H3": "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical",
    "H6": "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical",
    "HOLE": "MountingHole:MountingHole_3.2mm_M3",
    "RC": "Carrier:RC_Header_3x04_P2.54mm",
    "SOIC14": "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm",
}

# Each part: ref, symbol, value, footprint, {pin: net}, (x, y, rot), smd(assembled), description
PARTS = []


def part(ref, sym, value, fp, pins, pos, smd, desc, mpn=""):
    PARTS.append(dict(ref=ref, sym=sym, value=value, fp=fp, pins=pins, pos=pos, smd=smd,
                      desc=desc, mpn=mpn))


# --- Connectors (through-hole, hand-soldered) ---------------------------------------------
part("J2", "Connector_Generic:Conn_01x05", "ENC1", FP["XH5"],
     {"1": "ENC1_B", "2": "+5V", "3": "ENC1_A", "4": "ENC1_X", "5": "GND"},
     (12.0, 46.0, 0), False, "Encoder 1 (AMT102-V order, straight-through cable): B 5V A X G", "JST B5B-XH-A")
part("J3", "Connector_Generic:Conn_01x05", "ENC2", FP["XH5"],
     {"1": "ENC2_B", "2": "+5V", "3": "ENC2_A", "4": "ENC2_X", "5": "GND"},
     (28.0, 46.0, 0), False, "Encoder 2 (AMT102-V order, straight-through cable): B 5V A X G", "JST B5B-XH-A")
part("J6", "Connector_Generic:Conn_01x02", "E-STOP", FP["XH2"],
     {"1": "ESTOP_IN", "2": "GND"},
     (46.0, 46.0, 0), False, "E-stop NC switch to GND (open = stop)", "JST B2B-XH-A")
part("J4", "Connector_Generic:Conn_01x04", "SABERTOOTH", FP["XH4"],
     {"1": "SAB_5V", "2": "GND", "3": "SAB_S1", "4": "SAB_S2"},
     (12.5, 5.5, 0), False, "Sabertooth 2x32: 5V 0V S1 S2", "JST B4B-XH-A")
part("J5", "Connector_Generic:Conn_01x03", "JETSON", FP["XH3"],
     {"1": "GND", "2": "JET_TX", "3": "JET_RX"},
     (27.5, 5.5, 0), False, "Jetson UART: GND, TX (to Jetson RX pin 10), RX (from Jetson TX pin 8)", "JST B3B-XH-A")
part("J7", "Connector_Generic:Conn_01x06", "AUX", FP["H6"],
     {"1": "+3V3", "2": "GND", "3": "PB13_AUX", "4": "PB14_AUX", "5": "PC4_AUX", "6": "PB9_AUX"},
     (39.0, 5.5, 90), False, "AUX: 3V3 GND PB13 PB14 (3.3 V only), PC4, PB9 (5 V tolerant)", "2.54 mm 1x6 header")
part("J9", "Connector_Generic:Conn_01x03", "LOG", FP["H3"],
     {"1": "LOG_TX", "2": "LOG_RX", "3": "GND"},
     (64.0, 34.0, 0), False, "LOG UART (USART3, 3.3 V only): TX out, RX in, GND; use when SWO is disabled", "2.54 mm 1x3 header")
part("J8", "Connector_Generic:Conn_01x03", "DEBUG", FP["H3"],
     {"1": "PB3_SWO", "2": "NRST", "3": "GND"},
     (57.0, 34.0, 0), False, "ST-LINK extras: SWO, NRST, GND (SWDIO/SWCLK on the module header)", "2.54 mm 1x3 header")
part("JP1", "Connector_Generic:Conn_01x03", "ENC2_IDX", FP["H3"],
     {"1": "PC11_ENC2_X", "2": "ENC2_X_F", "3": "PB3_SWO"},
     (52.0, 34.0, 0), False, "Encoder 2 index mode: 1-2 SWO = index on PC11 (EXTI), SWO available; 2-3 IDX2 = index on PB3 (TIM3_ETR hardware), no SWO", "2.54 mm 1x3 header + shunt")

# --- Power ----------------------------------------------------------------------------
part("D1", "Device:D_Schottky", "B5819W", FP["D"], {"1": "+5V", "2": "SAB_5V"},
     (4.5, 22.0, 90), True, "Schottky: Sabertooth 5V to +5V, blocks USB backfeed", "B5819W")
part("C1", "Device:C", "10uF", FP["C0805"], {"1": "+5V", "2": "GND"}, (4.5, 28.0, 90), True,
     "Bulk +5V, 25 V X5R", "10uF 25V 0805")
part("C2", "Device:C", "100nF", FP["C"], {"1": "+5V", "2": "GND"}, (4.5, 33.0, 90), True, "Decoupling +5V")
part("C3", "Device:C", "100nF", FP["C"], {"1": "+3V3", "2": "GND"}, (39.0, 9.6, 0), True, "Decoupling +3V3 (AUX)")

# --- 5 V inputs: series resistor + filter cap at the MCU side ---------------------------
INPUTS = [  # (conn net, mcu net)
    ("ENC1_A", "PB6_TIM4_CH1"), ("ENC1_B", "PB7_TIM4_CH2"), ("ENC1_X", "PA8_TIM4_ETR"),
    ("ENC2_A", "PB4_TIM3_CH1"), ("ENC2_B", "PB5_TIM3_CH2"), ("ENC2_X", "ENC2_X_F"),
    ("SAB_S2", "PA15_USART2_RX"), ("ESTOP_IN", "PC10_ESTOP"),
]
for i, (cn, mn) in enumerate(INPUTS):
    x = 16.5 + 3.4 * i
    part(f"R{i + 1}", "Device:R", "330", FP["R"], {"1": cn, "2": mn}, (x, 19.5, 90), True,
         f"Series 330 ohm, {cn} to {mn}")
    part(f"C{i + 4}", "Device:C", "100pF", FP["C"], {"1": mn, "2": "GND"}, (x, 24.0, 90), True,
         f"Filter 100 pF on {mn}")

# --- Outputs and pull-up ------------------------------------------------------------------
part("R9", "Device:R", "100", FP["R"], {"1": "PA2_USART2_TX", "2": "SAB_S1"}, (18.0, 29.5, 90), True,
     "Series 100 ohm, USART2 TX to Sabertooth S1")
part("R10", "Device:R", "100", FP["R"], {"1": "PA9_USART1_TX", "2": "JET_TX"}, (22.0, 29.5, 90), True,
     "Series 100 ohm, USART1 TX to Jetson")
part("R11", "Device:R", "100", FP["R"], {"1": "JET_RX", "2": "PA10_USART1_RX"}, (26.0, 29.5, 90), True,
     "Series 100 ohm, Jetson TX to USART1 RX")
part("R12", "Device:R", "10k", FP["R"], {"1": "+3V3", "2": "PC10_ESTOP"}, (30.0, 29.5, 90), True,
     "E-stop pull-up 10k to 3V3")
part("R13", "Device:R", "100", FP["R"], {"1": "PB10_LOG_TX", "2": "LOG_TX"}, (57.6, 43.0, 0), True,
     "Series 100 ohm, USART3 TX to LOG header")
part("R14", "Device:R", "100", FP["R"], {"1": "LOG_RX", "2": "PB11_LOG_RX"}, (60.8, 43.0, 0), True,
     "Series 100 ohm, LOG header RX to USART3 RX")

# --- Power indicator ------------------------------------------------------------------
part("R15", "Device:R", "1k", FP["R"], {"1": "+5V", "2": "PWR_LED_A"}, (67.6, 13.5, 90), True,
     "Power LED resistor, about 2.5 mA from +5V")
part("D2", "Device:LED", "RED", FP["LED"], {"1": "GND", "2": "PWR_LED_A"}, (67.6, 10.5, 90), True,
     "Power LED (red, KT-0603R): on when the +5V rail is up", "KT-0603R")

# --- RC receiver input (v1.2) ------------------------------------------------------------
# Four servo-style channels (S + -, Futaba/JR order) from a standard PWM receiver, e.g. the
# Eachine TX6 receiver (4 to 14 V supply). The receiver is powered from +5V. Its signals
# (3.3 V or 5 V) go through a 74LVC125A (3.3 V supply, 5 V tolerant inputs) to TIM2/TIM5
# capture pins; 100k pull-downs keep the inputs quiet when the receiver is unplugged.
RC_PINS = {}
for c in range(4):
    RC_PINS[str(3 * c + 1)] = f"RC{c + 1}_IN"
    RC_PINS[str(3 * c + 2)] = "+5V"
    RC_PINS[str(3 * c + 3)] = "GND"
part("J10", "Connector_Generic:Conn_01x12", "RC_IN", FP["RC"], RC_PINS, (71.5, 17.0, 0), False,
     "RC receiver, 4 channels, each S + - (pin 3n+1 signal, 3n+2 +5V, 3n+3 GND)", "Samtec TSW-104-07-G-T 3x4")
for c in range(4):
    part(f"R{16 + c}", "Device:R", "100k", FP["R"], {"1": f"RC{c + 1}_IN", "2": "GND"},
         (68.0, 17.0 + 2.54 * c, 0), True, f"Pull-down 100k on RC channel {c + 1}")
part("U2", "Carrier:74LVC125A", "74LVC125A", FP["SOIC14"],
     {"1": "GND", "2": "RC1_IN", "3": "PA3_RC1", "4": "GND", "5": "RC2_IN", "6": "PA1_RC2", "7": "GND",
      "8": "PA0_RC3", "9": "RC3_IN", "10": "GND", "11": "PB2_RC4", "12": "RC4_IN", "13": "GND", "14": "+3V3"},
     (74.0, 31.5, 90), True, "Quad buffer, 3.3 V supply, 5 V tolerant inputs: RC signals to 3.3 V", "74LVC125AD,118")
part("C12", "Device:C", "100nF", FP["C"], {"1": "+3V3", "2": "GND"}, (68.4, 30.0, 90), True,
     "Decoupling U2")

# --- Mounting holes (non-plated, not connected) -------------------------------------------
for i, (x, y) in enumerate(HOLES):
    part(f"H{i + 1}", "Mechanical:MountingHole", "M3", FP["HOLE"], {}, (x, y, 0), False, "M3 mounting hole")

# The module socket itself (two 2x12 female headers, hand-soldered)
MODULE_REF = "U1"
MODULE_DESC = "WeAct STM32G473CEU6 Mini Core Board on 2x 2x12 2.54 mm female headers"

NET_CLASS_POWER = {"+5V", "SAB_5V", "GND", "+3V3"}
