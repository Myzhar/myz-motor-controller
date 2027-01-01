"""MyzharBot Motor and Sensor Control v2.0: parts and nets (single source of truth).

MCU pin functions come from pinmap.py (checked by verify_pinmap.py). This file adds the
parts around the MCU and names every net. Convention: the MCU-side net uses the pinmap
name (for example ENC1_A); the connector side of a series resistor adds "_C".

Parts are declared inside group("...", "sheet") blocks: gen_sch.py draws one A4 sheet per group.
LCSC numbers were checked against JLCPCB's parts library and live stock on 2026-12-27; check the
stock again before ordering. Board placement comes with the PCB step.

References are stable: parts added later take an explicit free number (ref="R65"), so adding one
never renumbers the others. Q1 (reverse polarity P-FET) was replaced by the eFuse U7.
"""
from pinmap import PINMAP

BOARD_NAME = "MyzharBot Motor and Sensor Control"
BOARD_REV = "2.0"
BOARD_LICENSE = "Copyright 2026 Walter Lucetti (Myzhar). Licensed under CERN-OHL-P v2"
BOARD_URL = "https://github.com/Myzhar/myz-motor-controller"
PROJECT = "motor_sensor_control"

FP = {
    "R": "Resistor_SMD:R_0603_1608Metric",
    "C": "Capacitor_SMD:C_0603_1608Metric",
    "C0805": "Capacitor_SMD:C_0805_2012Metric",
    "C1206": "Capacitor_SMD:C_1206_3216Metric",
    "R1206": "Resistor_SMD:R_1206_3216Metric",
    "LED": "LED_SMD:LED_0603_1608Metric",
    "QFP64": "Package_QFP:LQFP-64_10x10mm_P0.5mm",
    "SOT23": "Package_TO_SOT_SMD:SOT-23",
    "SOT235": "Package_TO_SOT_SMD:SOT-23-5",
    "SOT223": "Package_TO_SOT_SMD:SOT-223-3_TabPin2",
    "SOIC8": "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
    "HTSSOP16": "Package_SO:HTSSOP-16-1EP_4.4x5mm_P0.65mm_EP3.4x5mm_Mask2.46x2.31mm_ThermalVias",
    "SOD123": "Diode_SMD:D_SOD-123",
    "SMA": "Diode_SMD:D_SMA",
    "FUSE1206": "Fuse:Fuse_1206_3216Metric",
    "FUSE1812": "Fuse:Fuse_1812_4532Metric",
    "XTAL": "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
    "SW": "Button_Switch_SMD:SW_SPST_B3U-1000P",
    **{f"PA{n}": f"MyzharBot:JST_PA_B{n:02d}B-PASK-1_1x{n:02d}_P2.00mm_Vertical" for n in (2, 6)},      # from gen_footprints.py
    **{f"GH{n}": f"Connector_JST:JST_GH_BM{n:02d}B-GHS-TBT_1x{n:02d}-1MP_P1.25mm_Vertical" for n in (3, 4, 5, 6)},
    "H5": "Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical",
    "H6": "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical",
    "RC": "Carrier:RC_Header_3x06_P2.54mm",
    "TP": "TestPoint:TestPoint_Pad_D1.0mm",
    "HOLE": "MountingHole:MountingHole_3.2mm_M3",
}

# LCSC numbers by value, all JLCPCB basic parts
LCSC_R = {"330": "C23138", "100": "C22775", "1k": "C21190", "10k": "C25804", "100k": "C25803",
          "2k2": "C4190", "680": "C23228", "3k": "C4211", "3k3": "C22978", "12k": "C22790"}
LCSC_C = {"100nF": "C14663", "100pF": "C14858", "1uF": "C15849", "4.7uF": "C19666",
          "10uF": "C15850", "10nF": "C57112", "47uF": "C96123", "18pF": "C1647"}

# JST connector headers by footprint: (LCSC number, part number). All top entry.
# GH (1.25 mm, locking): signal cables, placed by JLCPCB. PA (2.0 mm, locking, with boss): 5 V power cables, soldered by hand.
JST = {"PA2": ("C398555", "JST B02B-PASK-1"), "PA6": ("C160281", "JST B06B-PASK-1"),
       "GH3": ("C161691", "JST BM03B-GHS-TBT"), "GH4": ("C161692", "JST BM04B-GHS-TBT"), "GH5": ("C189891", "JST BM05B-GHS-TBT"),
       "GH6": ("C189892", "JST BM06B-GHS-TBT")}

PARTS = []
_group = [""]
_n = {"R": 0, "C": 0, "D": 0, "TP": 0}


SHEETS = []     # (sheet name, title), in page order


def group(title, sheet):
    """The parts that follow go on the sheet <sheet>.kicad_sch; an empty name is the first page (the index)"""
    _group[0] = sheet
    if sheet:
        SHEETS.append((sheet, title))


def part(ref, sym, value, fp, pins, smd, desc, lcsc="", mpn="", fitted=True):
    """smd: placed by JLCPCB; fitted=False: the pads stay empty, the part is in no assembly file"""
    PARTS.append(dict(ref=ref, sym=sym, value=value, fp=fp, pins=pins, smd=smd, desc=desc,
                      lcsc=lcsc, mpn=mpn, fitted=fitted, pos=None, group=_group[0]))


def nxt(kind):
    _n[kind] += 1
    return f"{kind}{_n[kind]}"


def R(value, a, b, desc, ref=None, fp="R", lcsc=None):
    part(ref or nxt("R"), "Device:R", value, FP[fp], {"1": a, "2": b}, True, desc, lcsc or LCSC_R[value])


def C(value, a, b, desc, fp="C", ref=None, lcsc=None):
    part(ref or nxt("C"), "Device:C", value, FP[fp], {"1": a, "2": b}, True, desc, lcsc or LCSC_C[value])


def J(ref, value, kind, nets, desc):
    """JST header; nets in pin order from pin 1, "" = pin not connected"""
    lcsc, mpn = JST[kind]
    n = int(kind[2:])
    assert len(nets) == n, ref
    part(ref, f"Connector_Generic:Conn_01x{n:02d}", value, FP[kind], {str(i): net for i, net in enumerate(nets, 1)}, kind[:2] == "GH", desc, lcsc, mpn)


def TP(net, desc, ref=None):
    part(ref or nxt("TP"), "Connector:TestPoint", net, FP["TP"], {"1": net}, False, desc)


# === MCU =========================================================================================
group("MCU: STM32G474RET6", "mcu")
mcu_pins = {name: net for name, (net, *_rest) in PINMAP.items()}
mcu_pins.update({"VBAT": "+3V3", "VDD": "+3V3", "VSS": "GND", "VDDA": "+3V3A", "VSSA": "GND",
                 "VREF+": "+3V3A"})
part("U1", "MCU_ST_STM32G4:STM32G474RETx", "STM32G474RET6", FP["QFP64"], mcu_pins, True,
     "MCU, Cortex-M4F 170 MHz, 512 KB flash, 128 KB RAM", "C521608", "STM32G474RET6")
group("MCU support: decoupling, crystal, reset, boot and debug", "mcu_support")
for _ in range(4):
    C("100nF", "+3V3", "GND", "VDD decoupling, one per VDD pin")
C("100nF", "+3V3", "GND", "VBAT decoupling")
C("4.7uF", "+3V3", "GND", "VDD bulk")
part("FB1", "Device:FerriteBead_Small", "600R@100MHz", "Inductor_SMD:L_0603_1608Metric",
     {"1": "+3V3", "2": "+3V3A"}, True, "VDDA filter", "C1002", "GZ1608D601TF")
C("1uF", "+3V3A", "GND", "VDDA bulk")
C("100nF", "+3V3A", "GND", "VREF+ decoupling (DS12712 figure 17)")
C("1uF", "+3V3A", "GND", "VREF+ bulk, its own capacitor next to the VDDA one (DS12712 figure 17)", ref="C38")
C("10nF", "+3V3A", "GND", "VDDA decoupling (DS12712 figure 17)")
part("Y1", "Device:Crystal_GND24", "8MHz", FP["XTAL"],
     {"1": "OSC_IN", "2": "GND", "3": "OSC_OUT", "4": "GND"}, True,
     "8 MHz crystal, 3225, 12 pF load (18 pF capacitors assume about 3 pF of stray). Keep a low ESR part "
     "(150 ohm max here): the MCU accepts a critical gm of 1.5 mA/V at most, this one needs 0.34",
     "C2682775", "X32258MOB4SI")
C("18pF", "OSC_IN", "GND", "HSE load capacitor")
C("18pF", "OSC_OUT", "GND", "HSE load capacitor")
part("SW1", "Switch:SW_Push", "RESET", FP["SW"], {"1": "NRST", "2": "GND"}, True, "RESET button", "C231329", "Omron B3U-1000P")
C("100nF", "NRST", "GND", "NRST filter")
part("SW2", "Switch:SW_Push", "BOOT", FP["SW"], {"1": "BOOT_SW", "2": "+3V3"}, True,
     "BOOT button: hold, press RESET, release = ROM bootloader on USART2", "C231329", "Omron B3U-1000P")
R("330", "BOOT_SW", "BOOT0", "BOOT button series resistor")
R("10k", "BOOT0", "GND", "BOOT0 pull-down: boot from flash")
part("J8", "Connector_Generic:Conn_01x06", "SWD", FP["H6"],
     {"1": "+3V3", "2": "SWCLK", "3": "GND", "4": "SWDIO", "5": "NRST", "6": "SWO"}, False,
     "SWD for ST-LINK/V2: 3V3 (VTref), SWCLK, GND, SWDIO, NRST, SWO", "", "2.54 mm 1x6 header")

# === Power ========================================================================================
group("Power: Sabertooth 5 V BEC, protection, 3.3 V, fused sensor feeds", "power")
# The board runs from the Sabertooth 2x32 5 V BEC (4.85 to 5.15 V, 1 A max) on J4 pin 1.
# Input chain: J4 -> F1 (fuse) -> U7 (eFuse: over-voltage cut-off, reverse polarity, current limit) -> +5V.
part("F1", "Device:Polyfuse", "1.1A 33V", FP["FUSE1812"], {"1": "VIN", "2": "VIN_F"}, True,
     "Main resettable fuse, 1.1 A hold, 33 V: backup in case U7 or the input TVS fails short",
     "C269134", "SMD1812B110TF/33")
part("D14", "Device:D_TVS", "SMAJ33CA", FP["SMA"], {"1": "VIN_F", "2": "GND"}, True,
     "Input TVS: absorbs the cable spike when U7 cuts the current (clamps at 53 V, U7 stands 62 V)",
     "C309884", "SMAJ33CA")
C("1uF", "VIN_F", "GND", "U7 input, 50 V part", "C0805", ref="C36", lcsc="C28323")
# RTN is the eFuse's own reference: joining it to GND would disable its reverse polarity protection.
# OVP: 12k/3k trips at 5.95 V typical (5.76 to 6.26 V) and reconnects above 5.34 V, over the 5.15 V maximum
# of the BEC. OVP pin 5 V maximum: D15 clamps it, the divider alone would give 6.7 V at 33.6 V.
part("U7", "MyzharBot:TPS26600PWP", "TPS26600PWP", FP["HTSSOP16"],
     {"1": "VIN_F", "2": "VIN_F", "3": "VIN_F", "5": "EF_OVP", "6": "EF_RTN", "8": "EF_RTN", "9": "GND",
      "11": "EF_ILIM", "12": "EF_DVDT", "15": "+5V", "16": "+5V", "17": "EF_RTN"}, True,
     "60 V eFuse: over-voltage cut-off at 5.95 V, reverse polarity protection, 1 A current limit with auto-retry",
     "C544399", "TPS26600PWPR")
R("12k", "VIN_F", "EF_OVP", "Over-voltage divider, top (1%)", ref="R65")
R("3k", "EF_OVP", "EF_RTN", "Over-voltage divider, bottom (1%)", ref="R66")
part("D15", "Device:D_Zener", "BZT52C4V3", FP["SOD123"], {"1": "EF_OVP", "2": "EF_RTN"}, True,
     "Keeps the OVP pin under its 5 V limit during a battery-voltage fault", "C19077399", "BZT52C4V3")
R("12k", "EF_ILIM", "EF_RTN", "Current limit: 12 / 12k = 1.0 A, the BEC maximum", ref="R67")
C("100nF", "EF_DVDT", "EF_RTN", "Output ramp of about 4 ms: keeps the inrush near 0.1 A", ref="C37")
part(nxt("D"), "Device:D_Zener", "SMAJ5.0A", FP["SMA"], {"1": "+5V", "2": "GND"}, True,
     "Unidirectional TVS on +5V: takes what passes before U7 opens, and the negative spike when it does. "
     "Its 6.4 V minimum breakdown is above the U7 trip point", "C78401", "SMAJ5.0A")
C("10uF", "+5V", "GND", "+5V bulk", "C0805")
part("U2", "Regulator_Linear:AMS1117-3.3", "LDL1117S33R", FP["SOT223"],
     {"1": "GND", "2": "+3V3", "3": "+5V"}, True,
     "3.3 V LDO in SOT-223 (1117 pinout: GND, VOUT, VIN, tab = VOUT). Chosen over the AMS1117 because its "
     "loop is designed for ceramic output capacitors (the AMS1117 needs a tantalum) and it accepts 18 V in",
     "C435835", "LDL1117S33R")
C("10uF", "+5V", "GND", "LDO input", "C0805")
C("10uF", "+3V3", "GND", "LDO output (ceramic, as the LDL1117 datasheet requires)", "C0805")
R("1k", "+3V3", "PWR_LED", "Power LED resistor")
part(nxt("D"), "Device:LED", "GREEN", FP["LED"], {"1": "GND", "2": "PWR_LED"}, True,
     "Power LED, +3V3 present", "C965804", "XL-1608UGC-04")
part("F2", "Device:Polyfuse", "0.5A 33V", FP["FUSE1206"], {"1": "+5V", "2": "+5V_EXT"}, True,
     "Fuse for the 5 V that leaves the board (sonars, RC receiver, encoders, E-stop loop). "
     "Low-resistance part (0.7 ohm max): the HC-SR04 needs 4.5 V", "C70077", "nSMD050-33V")
C("47uF", "+5V_EXT", "GND", "Bulk for the sonar transmit bursts", "C1206")
part("F3", "Device:Polyfuse", "0.35A 24V", FP["FUSE1206"], {"1": "+3V3", "2": "+3V3_EXT"}, True,
     "Fuse for the 3.3 V that leaves the board (ToF sensors)", "C70073", "nSMD035-24V")
C("10uF", "+3V3_EXT", "GND", "ToF supply bulk", "C0805")
TP("+5V", "Test point +5V")
TP("+3V3", "Test point +3V3")
TP("GND", "Test point GND")
TP("GND", "Test point GND, second one for the probe clip", ref="TP13")

# === Sabertooth and E-stop ========================================================================
group("Sabertooth 2x32: Packet Serial, power in, hardware E-stop loop", "sabertooth")
R("100", "SAB_S1", "SAB_S1_C", "Series 100 ohm to Sabertooth S1")
R("10k", "+3V3", "SAB_S1", "S1 pull-up: the line idles while the MCU is in reset or in the bootloader")
R("330", "SAB_S2_C", "SAB_S2", "Series 330 ohm on SAB_S2")
C("100pF", "SAB_S2", "GND", "Filter on SAB_S2")
# Hardware E-stop: Sabertooth DIP switch 6 OFF enables its emergency stops; A1 (M1) and A2 (M2) are
# active low with internal pull-downs, so each motor runs only while its input is held at 5 V.
# +5V_EXT -> E-stop switch (NC) -> ESTOP_LOOP -> A1 and A2. The MCU only monitors the loop.
J("J6", "E-STOP", "PA2", ["+5V_EXT", "ESTOP_LOOP"],
  "E-stop, NC switch in series with the Sabertooth enable: open = motors off, with or without the MCU")
R("2k2", "ESTOP_LOOP", "GND", "Loop pull-down: defined low when open, 2.3 mA through the switch contact")
R("100", "ESTOP_LOOP", "SAB_A1", "Series 100 ohm to Sabertooth A1 (enables M1)")
R("100", "ESTOP_LOOP", "SAB_A2", "Series 100 ohm to Sabertooth A2 (enables M2)")
R("10k", "ESTOP_LOOP", "ESTOP", "E-stop monitor to PC10: high = run, low = STOP. Must stay at 10k or more: PC10 is "
  "USART3 TX, an output, in the ROM bootloader (AN2606), and must not lift an open loop (0.6 V at most here)")
C("100pF", "ESTOP", "GND", "Filter on ESTOP")
J("J4", "SABERTOOTH", "PA6", ["VIN", "GND", "SAB_S1_C", "SAB_S2_C", "SAB_A1", "SAB_A2"],
  "Sabertooth: 5V (BEC, powers the board), 0V, S1, S2, A1, A2")
TP("SAB_S1", "Test point Sabertooth S1")
TP("SAB_S2", "Test point Sabertooth S2")
TP("ESTOP", "Test point E-stop monitor (PC10)", ref="TP10")

# === Jetson =======================================================================================
group("Jetson UART (USART2, ROM bootloader port)", "jetson")
R("100", "JET_TX", "JET_TX_C", "Series 100 ohm to Jetson RX")
R("100", "JET_RX_C", "JET_RX_B", "Series 100 ohm from Jetson TX")
R("100k", "+3V3", "JET_RX_B", "Pull-up: cable unplugged = UART idle")
part("U6", "74xGxx:74LVC1G17", "74LVC1G17", FP["SOT235"],
     {"2": "JET_RX_B", "3": "GND", "4": "JET_RX", "5": "+3V3"}, True,
     "Schmitt buffer with power-off protection: a powered Jetson cannot back-feed PA3 (3.6 V pin, no "
     "injection allowed) while this board is off", "C202202", "SN74LVC1G17QDBVRQ1")
C("100nF", "+3V3", "GND", "Decoupling U6")
J("J5", "UART", "GH3", ["GND", "JET_TX_C", "JET_RX_C"],
  "Jetson UART: GND, TX to Jetson pin 10, RX from Jetson pin 8 (v1.2 pinout)")
TP("JET_TX", "Test point Jetson TX")
TP("JET_RX", "Test point Jetson RX")

# === Encoders =====================================================================================
group("Encoders (AMT102-V): TIM4 and TIM3, 330 ohm + 100 pF per input", "encoders")
part(nxt("D"), "Device:D_Schottky", "B5819W", FP["SOD123"], {"1": "+5V_ENC", "2": "+5V_EXT"}, True,
     "Encoder supply diode (as v1.2), required: keeps the encoder A outputs under the 5.0 V limit of PB4 and PB6", "C8598", "B5819W")
C("100nF", "+5V_ENC", "GND", "Encoder supply decoupling")
for e in (1, 2):
    for s in "ABX":
        R("330", f"ENC{e}_{s}_C", f"ENC{e}_{s}", f"Series 330 ohm on ENC{e}_{s}")
        C("100pF", f"ENC{e}_{s}", "GND", f"Filter on ENC{e}_{s}")
    part(f"J{1 + e}", "Connector_Generic:Conn_01x05", f"ENC{e}", FP["H5"],
         {"1": f"ENC{e}_B_C", "2": "+5V_ENC", "3": f"ENC{e}_A_C", "4": f"ENC{e}_X_C", "5": "GND"}, False,
         f"Encoder {e}, AMT102-V order B 5V A X G; takes the existing encoder cables (Dupont), no latch", "", "2.54 mm 1x5 header")

# === RC receiver ==================================================================================
group("RC receiver: 6 PWM channels, 1 to 4 on TIM1, 5 on TIM5, 6 on EXTI14", "rc")
for c in range(1, 7):       # channels 5 and 6 were added later: explicit references
    R("330", f"RC{c}_C", f"RC{c}", f"Series 330 ohm on RC{c}", ref=f"R{77 + c}" if c > 4 else None)
    C("100pF", f"RC{c}", "GND", f"Filter on RC{c}", ref=f"C{34 + c}" if c > 4 else None)
    R("100k", f"RC{c}_C", "GND", f"RC{c} pull-down, receiver unplugged = low", ref=f"R{79 + c}" if c > 4 else None)
rc = {}
for c in range(6):
    rc[str(3 * c + 1)] = f"RC{c + 1}_C"
    rc[str(3 * c + 2)] = "+5V_EXT"
    rc[str(3 * c + 3)] = "GND"
part("J9", "Connector_Generic:Conn_01x18", "RC IN", FP["RC"], rc, False,
     "RC receiver, 6 channels, S + - per row", "", "2.54 mm 3x6 header")

# === Sonars =======================================================================================
group("Sonars (HC-SR04): paired triggers from TIM15 through 5 V buffers, echoes on TIM8", "sonars")
for pair, trig, ref in (("A", "US_TRIG_A", "U3"), ("B", "US_TRIG_B", "U4")):
    part(ref, "Logic_LevelTranslator:SN74LV1T34DBV", "SN74LV1T34", FP["SOT235"],
         {"1": "", "2": trig, "3": "GND", "4": f"TRIG_{pair}_5V", "5": "+5V"}, True,
         f"Trigger buffer pair {pair}, 3.3 V in, 5 V out", "C100024", "SN74LV1T34DBVR")
    C("100nF", "+5V", "GND", f"Decoupling {ref}")
    R("100k", trig, "GND", f"Pull-down: no trigger while the MCU pin floats at reset ({ref} input)")
trig_of = {1: "TRIG_A_5V", 3: "TRIG_A_5V", 2: "TRIG_B_5V", 4: "TRIG_B_5V"}
for s in range(1, 5):
    R("100", trig_of[s], f"US{s}_TRIG_C", f"Sonar {s} trigger series 100 ohm: a shorted cable does not stop the other "
      "sonar of the pair", ref=f"R{68 + s}")
    R("1k", f"US{s}_ECHO_C", f"US{s}_ECHO", f"Sonar {s} echo series 1k")
    R("10k", f"US{s}_ECHO_C", "GND", f"Sonar {s} echo pull-down, unplugged = low")
    # 5 pins, so that a CAN plug (4 pins, up to 24 V on pin 1) does not fit. If it is forced in, its V+ meets pin 1 (open) or pin 2 (GND), never 5 V
    J(f"J{9 + s}", f"SONAR{s}", "GH5", ["", "GND", f"US{s}_ECHO_C", f"US{s}_TRIG_C", "+5V_EXT"], f"HC-SR04 #{s}: not connected, GND, ECHO, TRIG, 5V")
TP("US_TRIG_A", "Test point sonar 1/3 trigger, before the 5 V buffer", ref="TP11")
TP("US_TRIG_B", "Test point sonar 2/4 trigger, before the 5 V buffer", ref="TP12")
for s in range(1, 5):
    TP(f"US{s}_ECHO", f"Test point sonar {s} echo, MCU side of the 1k", ref=f"TP{13 + s}")

# === ToF ==========================================================================================
group("ToF (VL53L4CD): I2C1 front, I2C3 rear, XSHUT per sensor, one shared INT line per pair", "tof")
for bus in ("TOFF", "TOFR"):
    for sig in ("SCL", "SDA"):
        R("2k2", "+3V3_EXT", f"{bus}_{sig}", f"I2C pull-up {bus}_{sig}, on the sensor supply")
        R("100", f"{bus}_{sig}", f"{bus}_{sig}_C", f"Series 100 ohm on {bus}_{sig}: the cables run near the motors")
for t in range(1, 5):
    bus = "TOFF" if t <= 2 else "TOFR"
    R("10k", "+3V3_EXT", f"{bus}_INT", f"{bus}_INT pull-up, one of two in parallel: the GPIO1 outputs of a pair are open-drain and share the line")
    R("10k", "+3V3_EXT", f"TOF{t}_XSHUT", f"ToF {t} XSHUT pull-up to the sensor supply; drive the MCU pin open-drain, "
      "so XSHUT is never raised while the sensor supply is off (VL53L4CD power sequence)")
    R("330", f"TOF{t}_XSHUT", f"TOF{t}_XSHUT_C", f"Series 330 ohm on TOF{t}_XSHUT", ref=f"R{72 + t}")
    R("330", f"{bus}_INT", f"TOF{t}_INT_C", f"Series 330 ohm from ToF {t} GPIO1 to {bus}_INT", ref=f"R{76 + t}")
    J(f"J{13 + t}", f"TOF{t}", "GH6", ["+3V3_EXT", "GND", f"{bus}_SCL_C", f"{bus}_SDA_C", f"TOF{t}_INT_C", f"TOF{t}_XSHUT_C"],
      f"VL53L4CD #{t} ({'front' if t <= 2 else 'rear'}): 3V3, GND, SCL, SDA, INT, XSHUT, the pin order of the sensor module")

# === CAN ==========================================================================================
group("CAN FD: TJA1051T/3, ESD, solder-on termination", "can")
part("U5", "Interface_CAN_LIN:TJA1051T-3", "TJA1051T/3", FP["SOIC8"],
     {"1": "CAN_TX", "2": "GND", "3": "+5V", "4": "CAN_RX", "5": "+3V3", "6": "CANL", "7": "CANH",
      "8": "CAN_S"}, True, "CAN FD transceiver, 5 V supply, 3.3 V VIO", "C38695", "TJA1051T/3/1J")
C("100nF", "+5V", "GND", "U5 VCC decoupling")
C("100nF", "+3V3", "GND", "U5 VIO decoupling")
R("2k2", "+3V3", "CAN_TX", "TXD pull-up: the ROM bootloader pulls PB13 down (AN2606, SPI2), which would send a "
  "dominant pulse on the bus", ref="R68")
R("10k", "CAN_S", "GND", "S pull-down: normal mode by default; PB10 high = silent (listen only)")
part(nxt("D"), "Device:D_TVS_Dual_AAC", "PESD2CAN", FP["SOT23"], {"1": "CANH", "2": "CANL", "3": "GND"}, True,
     "CAN bus ESD protection", "C75176", "PESD2CAN,215")
R("120", "CANH", "CAN_TERM", "CAN termination, active only with R81 in place; 1206, 0.25 W", fp="R1206", lcsc="C17909")
part("R81", "Device:R", "0R", FP["R"], {"1": "CAN_TERM", "2": "CANL"}, True,
     "CAN termination link, not fitted: solder a 0R (or bridge the pads) only on the boards at the two ends of the bus",
     "C21189", "0603WAF0000T5E", fitted=False)
# Pin 1 only joins the two connectors, so the bus supply of other devices can pass through: nothing on this board uses it
for ref in ("J7", "J18"):
    J(ref, "CAN", "GH4", ["CAN_V+", "CANH", "CANL", "GND"],
      "CAN bus: V+, CANH, CANL, GND (two connectors in parallel for daisy-chaining). V+ is passed through only: 30 V, 1 A maximum, fuse it at its source")
TP("CAN_TX", "Test point CAN TX", ref="TP8")
TP("CAN_RX", "Test point CAN RX", ref="TP9")

# === LEDs =========================================================================================
group("LEDs: all sink current; PC13-PC15 together stay under 3 mA (1.5 mA worst case)", "leds")
R("3k3", "+5V", "LED_HB_A", "Heartbeat LED resistor, from 5 V, about 0.7 mA")
part(nxt("D"), "Device:LED", "BLUE", FP["LED"], {"1": "LED_HB", "2": "LED_HB_A"}, True,
     "Heartbeat LED, PC13 open-drain", "C965807", "XL-1608UBC-04")
for i in range(1, 5):
    R("680", "+3V3", f"LED_US{i}_A", f"Sonar {i} LED resistor, about 2 mA")
    part(nxt("D"), "Device:LED", "RED", FP["LED"], {"1": f"LED_US{i}", "2": f"LED_US{i}_A"}, True,
         f"Sonar {i} LED", "C2286", "KT-0603R")
for i in range(1, 5):
    R("2k2", "+3V3", f"LED_TOF{i}_A", f"ToF {i} LED resistor, about 0.7 mA (ToF 4 is on PC15)")
    part(nxt("D"), "Device:LED", "YELLOW", FP["LED"], {"1": f"LED_TOF{i}", "2": f"LED_TOF{i}_A"}, True,
         f"ToF {i} LED", "C965802", "XL-1608UYC-06")

# === Mechanical ===================================================================================
group("Mechanical", "")
for i in range(4):
    part(f"H{i + 1}", "Mechanical:MountingHole", "M3", FP["HOLE"], {}, False, "M3 mounting hole")

POWER_NETS = {"VIN", "VIN_F", "+5V", "+5V_EXT", "+5V_ENC", "+3V3", "+3V3_EXT", "+3V3A", "GND", "CAN_V+"}

# Nets fed through a passive part: gen_sch.py puts a PWR_FLAG on each, for KiCad's ERC
FLAG_NETS = ["VIN_F", "+3V3A", "GND"]


def nets():
    out = {}
    for p in PARTS:
        for pin, net in p["pins"].items():
            if net:
                out.setdefault(net, []).append(f"{p['ref']}.{pin}")
    return out


if __name__ == "__main__":
    n = nets()
    print(len(PARTS), "parts,", len(n), "nets,", sum(p["smd"] for p in PARTS), "SMD")
    single = {k: v for k, v in n.items() if len(v) < 2}
    print("single-pin nets:", single or "none")
    refs = [p["ref"] for p in PARTS]
    print("duplicate references:", sorted({r for r in refs if refs.count(r) > 1}) or "none")
    print("not fitted:", [p["ref"] for p in PARTS if not p["fitted"]])
    print("SMD parts without an LCSC number:", [p["ref"] for p in PARTS if p["smd"] and not p["lcsc"].startswith("C")] or "none")
