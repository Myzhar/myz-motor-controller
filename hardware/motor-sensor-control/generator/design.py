"""MyzharBot Motor and Sensor Control v2.0: parts and nets (single source of truth).

MCU pin functions come from pinmap.py (checked by verify_pinmap.py). This file adds the
parts around the MCU and names every net. Convention: the MCU-side net uses the pinmap
name (for example ENC1_A); the connector side of a series resistor adds "_C".

LCSC numbers marked "verify" still need a check against JLCPCB's parts library before the
first quote. Board placement (pos) comes with the PCB step.
"""
from pinmap import PINMAP

BOARD_NAME = "MyzharBot Motor and Sensor Control"
BOARD_REV = "2.0"
PROJECT = "motor_sensor_control"

FP = {
    "R": "Resistor_SMD:R_0603_1608Metric",
    "C": "Capacitor_SMD:C_0603_1608Metric",
    "C0805": "Capacitor_SMD:C_0805_2012Metric",
    "LED": "LED_SMD:LED_0603_1608Metric",
    "QFP64": "Package_QFP:LQFP-64_10x10mm_P0.5mm",
    "SOT23": "Package_TO_SOT_SMD:SOT-23",
    "SOT235": "Package_TO_SOT_SMD:SOT-23-5",
    "SMA": "Diode_SMD:D_SMA",
    "FUSE": "Fuse:Fuse_1206_3216Metric",
    "XTAL": "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
    "SW": "Button_Switch_SMD:SW_SPST_TL3342",
    "XH2": "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical",
    "XH3": "Connector_JST:JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical",
    "XH4": "Connector_JST:JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical",
    "XH5": "Connector_JST:JST_XH_B5B-XH-A_1x05_P2.50mm_Vertical",
    "XH6": "Connector_JST:JST_XH_B6B-XH-A_1x06_P2.50mm_Vertical",
    "H3": "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical",
    "H6": "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical",
    "RC": "Carrier:RC_Header_3x04_P2.54mm",
    "HOLE": "MountingHole:MountingHole_3.2mm_M3",
}

# Basic-part LCSC numbers used by v1.2 or well known; the rest are marked "verify"
LCSC = {
    "R330": "C23138", "R100": "C22775", "R1k": "C21190", "R10k": "C25804", "R100k": "C25803",
    "R2k2": "C4190", "R120": "C22787 verify", "R680": "C23228 verify",
    "C100n": "C14663", "C100p": "C14858", "C1u": "C15849", "C4u7": "C19666 verify",
    "C10u": "C15850", "C20p": "C1648 verify",
}

PARTS = []


def part(ref, sym, value, fp, pins, smd, desc, lcsc="", mpn=""):
    PARTS.append(dict(ref=ref, sym=sym, value=value, fp=fp, pins=pins, smd=smd,
                      desc=desc, lcsc=lcsc, mpn=mpn, pos=None))


_n = {"R": 0, "C": 0, "D": 0}


def nxt(kind):
    _n[kind] += 1
    return f"{kind}{_n[kind]}"


def R(value, a, b, desc):
    part(nxt("R"), "Device:R", value, FP["R"], {"1": a, "2": b}, True, desc, LCSC.get("R" + value, ""))


def C(value, a, b, desc, fp="C"):
    part(nxt("C"), "Device:C", value, FP[fp], {"1": a, "2": b}, True, desc,
         LCSC.get({"100nF": "C100n", "100pF": "C100p", "1uF": "C1u", "4.7uF": "C4u7",
                   "10uF": "C10u", "20pF": "C20p"}[value], ""))


# --- MCU -----------------------------------------------------------------------------------
mcu_pins = {name: net for name, (net, *_rest) in PINMAP.items()}
mcu_pins.update({"VBAT": "+3V3", "VDD": "+3V3", "VSS": "GND", "VDDA": "+3V3A", "VSSA": "GND",
                 "VREF+": "+3V3A"})
part("U1", "MCU_ST_STM32G4:STM32G474RETx", "STM32G474RET6", FP["QFP64"], mcu_pins, True,
     "MCU, Cortex-M4F 170 MHz, 512 KB flash, 128 KB RAM", "C521608", "STM32G474RET6")
for _ in range(4):
    C("100nF", "+3V3", "GND", "VDD decoupling, one per VDD pin")
C("4.7uF", "+3V3", "GND", "VDD bulk")
part("FB1", "Device:FerriteBead_Small", "600R@100MHz", "Inductor_SMD:L_0603_1608Metric",
     {"1": "+3V3", "2": "+3V3A"}, True, "VDDA filter", "C1015 verify")
C("1uF", "+3V3A", "GND", "VDDA / VREF+ bulk")
C("100nF", "+3V3A", "GND", "VDDA / VREF+ decoupling")

# HSE crystal
part("Y1", "Device:Crystal_GND24", "8MHz", FP["XTAL"],
     {"1": "OSC_IN", "2": "GND", "3": "OSC_OUT", "4": "GND"}, True,
     "8 MHz crystal, 3225, 12 pF load", "verify")
C("20pF", "OSC_IN", "GND", "HSE load capacitor")
C("20pF", "OSC_OUT", "GND", "HSE load capacitor")

# Reset and boot buttons
part("SW1", "Switch:SW_Push", "RESET", FP["SW"], {"1": "NRST", "2": "GND"}, True,
     "RESET button", "verify")
C("100nF", "NRST", "GND", "NRST filter")
part("SW2", "Switch:SW_Push", "BOOT", FP["SW"], {"1": "BOOT_SW", "2": "+3V3"}, True,
     "BOOT button: hold, press RESET, release = ROM bootloader on USART2", "verify")
R("330", "BOOT_SW", "BOOT0", "BOOT button series resistor")
R("10k", "BOOT0", "GND", "BOOT0 pull-down: boot from flash")

# --- Power: 5 V input, protection, 3.3 V LDO -------------------------------------------------
# The board runs from the Sabertooth 2x32 5 V BEC (4.85 to 5.15 V, 1 A max) on J4 pin 1.
part("F1", "Device:Polyfuse", "1.1A", FP["FUSE"], {"1": "VIN", "2": "VIN_F"}, True,
     "Resettable fuse on the Sabertooth 5 V, 1.1 A hold", "verify")
part("Q1", "Device:Q_PMOS_GSD", "AO3401A", FP["SOT23"], {"1": "GND", "2": "+5V", "3": "VIN_F"}, True,
     "Reverse polarity protection, P-FET (drain to input, source to +5V)", "C15127 verify", "AO3401A")
part(nxt("D"), "Device:D_TVS", "SMAJ5.0CA", FP["SMA"], {"1": "+5V", "2": "GND"}, True,
     "Bidirectional TVS on +5V", "verify", "SMAJ5.0CA")
C("10uF", "+5V", "GND", "+5V bulk", "C0805")
part("U2", "Regulator_Linear:AP2112K-3.3", "AP2112K-3.3", FP["SOT235"],
     {"1": "+5V", "2": "GND", "3": "+5V", "5": "+3V3"}, True, "3.3 V LDO, 600 mA", "C51118",
     "AP2112K-3.3TRG1")
C("1uF", "+5V", "GND", "LDO input")
C("10uF", "+3V3", "GND", "LDO output", "C0805")
R("1k", "+3V3", "PWR_LED", "Power LED resistor")
part(nxt("D"), "Device:LED", "GREEN", FP["LED"], {"1": "GND", "2": "PWR_LED"}, True,
     "Power LED, +3V3 present", "C72043 verify")

# --- 5 V inputs: series 330 ohm + 100 pF at the MCU pin (as v1.2) ------------------------------
for net in ("ENC1_A", "ENC1_B", "ENC1_X", "ENC2_A", "ENC2_B", "ENC2_X", "SAB_S2", "ESTOP",
            "RC1", "RC2", "RC3", "RC4"):
    R("330", net + "_C", net, f"Series 330 ohm on {net}")
    C("100pF", net, "GND", f"Filter on {net}")
R("10k", "+3V3", "ESTOP", "E-stop pull-up: open switch = STOP")
for c in range(1, 5):
    R("100k", f"RC{c}_C", "GND", f"RC{c} pull-down, receiver unplugged = low")

# UART outputs: 100 ohm series
R("100", "SAB_S1", "SAB_S1_C", "Series 100 ohm to Sabertooth S1")
R("100", "JET_TX", "JET_TX_C", "Series 100 ohm to Jetson RX")
R("100", "JET_RX_C", "JET_RX", "Series 100 ohm from Jetson TX")

# Encoder supply through a Schottky (as v1.2): about 4.6 V, so the encoder A outputs stay under the
# 5.0 V limit of the FT_c pins PB4 and PB6. The AMT102-V accepts 3.6 to 5.5 V.
part(nxt("D"), "Device:D_Schottky", "B5819W", "Diode_SMD:D_SOD-123", {"1": "+5V_ENC", "2": "+5V"}, True,
     "Encoder supply diode, keeps PB4/PB6 inputs under 5.0 V", "C8598", "B5819W")
C("100nF", "+5V_ENC", "GND", "Encoder supply decoupling")

# --- Motor-side connectors -------------------------------------------------------------------
part("J2", "Connector_Generic:Conn_01x05", "ENC1", FP["XH5"],
     {"1": "ENC1_B_C", "2": "+5V_ENC", "3": "ENC1_A_C", "4": "ENC1_X_C", "5": "GND"}, False,
     "Encoder 1, AMT102-V order B 5V A X G (as v1.2)", "", "JST B5B-XH-A")
part("J3", "Connector_Generic:Conn_01x05", "ENC2", FP["XH5"],
     {"1": "ENC2_B_C", "2": "+5V_ENC", "3": "ENC2_A_C", "4": "ENC2_X_C", "5": "GND"}, False,
     "Encoder 2, AMT102-V order B 5V A X G (as v1.2)", "", "JST B5B-XH-A")
part("J4", "Connector_Generic:Conn_01x04", "SABERTOOTH", FP["XH4"],
     {"1": "VIN", "2": "GND", "3": "SAB_S1_C", "4": "SAB_S2_C"}, False,
     "Sabertooth: 5V (BEC, powers the board), 0V, S1, S2 (v1.2 pinout)", "",
     "JST B4B-XH-A")
part("J5", "Connector_Generic:Conn_01x03", "JETSON", FP["XH3"],
     {"1": "GND", "2": "JET_TX_C", "3": "JET_RX_C"}, False,
     "Jetson UART: GND, TX to Jetson pin 10, RX from Jetson pin 8 (v1.2 pinout)", "", "JST B3B-XH-A")
part("J6", "Connector_Generic:Conn_01x02", "E-STOP", FP["XH2"], {"1": "ESTOP_C", "2": "GND"}, False,
     "E-stop, NC switch to GND: open = STOP (v1.2 pinout)", "", "JST B2B-XH-A")
# --- CAN FD: TJA1051T/3 (5 V supply, 3.3 V VIO), ESD, jumper-selectable 120 ohm termination ----
part("U5", "Interface_CAN_LIN:TJA1051T-3", "TJA1051T/3", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
     {"1": "CAN_TX", "2": "GND", "3": "+5V", "4": "CAN_RX", "5": "+3V3", "6": "CANL", "7": "CANH",
      "8": "GND"}, True, "CAN FD transceiver, S tied low = normal mode", "C38695 verify", "TJA1051T/3,118")
C("100nF", "+5V", "GND", "U5 VCC decoupling")
C("100nF", "+3V3", "GND", "U5 VIO decoupling")
part(nxt("D"), "Device:D_TVS_Dual_AAC", "PESD2CAN", FP["SOT23"], {"1": "CANH", "2": "CANL", "3": "GND"}, True,
     "CAN bus ESD protection", "verify", "PESD2CAN")
R("120", "CANH", "CAN_TERM", "CAN termination, active with JP1 fitted")
part("JP1", "Connector_Generic:Conn_01x02", "CAN TERM", "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
     {"1": "CAN_TERM", "2": "CANL"}, False, "Fit the jumper only on the boards at the two ends of the bus",
     "", "2.54 mm 1x2 header + jumper")
for ref in ("J7", "J18"):
    part(ref, "Connector_Generic:Conn_01x03", "CAN", FP["XH3"], {"1": "CANH", "2": "CANL", "3": "GND"}, False,
         "CAN bus: CANH, CANL, GND (two connectors in parallel for daisy-chaining)", "", "JST B3B-XH-A")
part("J8", "Connector_Generic:Conn_01x06", "SWD", FP["H6"],
     {"1": "+3V3", "2": "SWCLK", "3": "GND", "4": "SWDIO", "5": "NRST", "6": "SWO"}, False,
     "SWD for ST-LINK/V2: 3V3 (VTref), SWCLK, GND, SWDIO, NRST, SWO", "", "2.54 mm 1x6 header")
rc = {}
for c in range(4):
    rc[str(3 * c + 1)] = f"RC{c + 1}_C"
    rc[str(3 * c + 2)] = "+5V"
    rc[str(3 * c + 3)] = "GND"
part("J9", "Connector_Generic:Conn_01x12", "RC IN", FP["RC"], rc, False,
     "RC receiver, 4 channels, S + - per row (v1.2 pinout)", "", "2.54 mm 3x4 header")

# --- Sonars: triggers through 5 V buffers, echoes through 1k with 10k pull-down ----------------
for pair, trig in (("A", "US_TRIG_A"), ("B", "US_TRIG_B")):
    ref = "U3" if pair == "A" else "U4"
    part(ref, "Logic_LevelTranslator:SN74LV1T34DBV", "SN74LV1T34", FP["SOT235"],
         {"1": "", "2": trig, "3": "GND", "4": f"TRIG_{pair}_5V", "5": "+5V"}, True,
         f"Trigger buffer pair {pair}, 3.3 V in, 5 V out", "C100024", "SN74LV1T34DBVR")
    C("100nF", "+5V", "GND", f"Decoupling {ref}")
trig_of = {1: "TRIG_A_5V", 3: "TRIG_A_5V", 2: "TRIG_B_5V", 4: "TRIG_B_5V"}
for s in range(1, 5):
    R("1k", f"US{s}_ECHO_C", f"US{s}_ECHO", f"Sonar {s} echo series 1k")
    R("10k", f"US{s}_ECHO_C", "GND", f"Sonar {s} echo pull-down, unplugged = low")
    part(f"J{9 + s}", "Connector_Generic:Conn_01x04", f"SONAR{s}", FP["XH4"],
         {"1": "+5V", "2": trig_of[s], "3": f"US{s}_ECHO_C", "4": "GND"}, False,
         f"HC-SR04 #{s}: 5V, TRIG, ECHO, GND", "", "JST B4B-XH-A")

# --- ToF: two I2C buses, XSHUT and INT per sensor ---------------------------------------------
for bus in ("TOFF", "TOFR"):
    R("2k2", "+3V3", f"{bus}_SCL", f"I2C pull-up {bus}_SCL")
    R("2k2", "+3V3", f"{bus}_SDA", f"I2C pull-up {bus}_SDA")
for t in range(1, 5):
    bus = "TOFF" if t <= 2 else "TOFR"
    R("10k", "+3V3", f"TOF{t}_INT", f"ToF {t} GPIO1 pull-up (open-drain output)")
    part(f"J{13 + t}", "Connector_Generic:Conn_01x06", f"TOF{t}", FP["XH6"],
         {"1": "+3V3", "2": "GND", "3": f"{bus}_SDA", "4": f"{bus}_SCL", "5": f"TOF{t}_XSHUT",
          "6": f"TOF{t}_INT"}, False,
         f"VL53L4CD #{t} ({'front' if t <= 2 else 'rear'}): 3V3, GND, SDA, SCL, XSHUT, INT",
         "", "JST B6B-XH-A")
C("10uF", "+3V3", "GND", "ToF supply bulk", "C0805")

# --- LEDs: all sink current into the MCU ------------------------------------------------------
R("1k", "+5V", "LED_HB_A", "Heartbeat LED resistor, from 5 V")
part(nxt("D"), "Device:LED", "BLUE", FP["LED"], {"1": "LED_HB", "2": "LED_HB_A"}, True,
     "Heartbeat LED, PC13 open-drain", "C72041 verify")
for i in range(1, 5):
    R("680", "+3V3", f"LED_US{i}_A", f"Sonar {i} LED resistor")
    part(nxt("D"), "Device:LED", "RED", FP["LED"], {"1": f"LED_US{i}", "2": f"LED_US{i}_A"}, True,
         f"Sonar {i} LED", "C2286 verify")
for i in range(1, 5):
    R("680", "+3V3", f"LED_TOF{i}_A", f"ToF {i} LED resistor")
    part(nxt("D"), "Device:LED", "YELLOW", FP["LED"], {"1": f"LED_TOF{i}", "2": f"LED_TOF{i}_A"}, True,
         f"ToF {i} LED", "C72038 verify")

part("TP1", "Connector:TestPoint", "PB10", "TestPoint:TestPoint_Pad_D1.0mm", {"1": "TP_PB10"}, False,
     "Spare PB10, test pad")

# --- Mounting holes ---------------------------------------------------------------------------
for i in range(4):
    part(f"H{i + 1}", "Mechanical:MountingHole", "M3", FP["HOLE"], {}, False, "M3 mounting hole")

POWER_NETS = {"VIN", "VIN_F", "+5V", "+5V_ENC", "+3V3", "+3V3A", "GND"}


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
