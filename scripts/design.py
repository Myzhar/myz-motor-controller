"""MyzharBot Motor and Sensor Control v2.0: parts and nets (single source of truth).

MCU pin functions come from pinmap.py (checked by verify_pinmap.py). This file adds the
parts around the MCU and names every net. Convention: the MCU-side net uses the pinmap
name (for example ENC1_A); the connector side of a series resistor adds "_C".

Parts are declared inside group("...") blocks: gen_sch.py draws one block per group.
LCSC numbers marked "verify" still need a check against JLCPCB's parts library before the
first quote. Board placement comes with the PCB step.
"""
from pinmap import PINMAP

BOARD_NAME = "MyzharBot Motor and Sensor Control"
BOARD_REV = "2.0"
PROJECT = "motor_sensor_control"

FP = {
    "R": "Resistor_SMD:R_0603_1608Metric",
    "C": "Capacitor_SMD:C_0603_1608Metric",
    "C0805": "Capacitor_SMD:C_0805_2012Metric",
    "C1206": "Capacitor_SMD:C_1206_3216Metric",
    "LED": "LED_SMD:LED_0603_1608Metric",
    "QFP64": "Package_QFP:LQFP-64_10x10mm_P0.5mm",
    "SOT23": "Package_TO_SOT_SMD:SOT-23",
    "SOT235": "Package_TO_SOT_SMD:SOT-23-5",
    "SOT223": "Package_TO_SOT_SMD:SOT-223-3_TabPin2",
    "SOIC8": "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
    "SOD123": "Diode_SMD:D_SOD-123",
    "SMA": "Diode_SMD:D_SMA",
    "FUSE1206": "Fuse:Fuse_1206_3216Metric",
    "FUSE1812": "Fuse:Fuse_1812_4532Metric",
    "XTAL": "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
    "SW": "Button_Switch_SMD:SW_SPST_TL3342",
    "XH2": "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical",
    "XH3": "Connector_JST:JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical",
    "XH4": "Connector_JST:JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical",
    "XH5": "Connector_JST:JST_XH_B5B-XH-A_1x05_P2.50mm_Vertical",
    "XH6": "Connector_JST:JST_XH_B6B-XH-A_1x06_P2.50mm_Vertical",
    "H2": "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
    "H6": "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical",
    "RC": "Carrier:RC_Header_3x04_P2.54mm",
    "TP": "TestPoint:TestPoint_Pad_D1.0mm",
    "HOLE": "MountingHole:MountingHole_3.2mm_M3",
}

# LCSC numbers by value: basic parts used on v1.2 or well known; the rest are marked "verify"
LCSC_R = {"330": "C23138", "100": "C22775", "1k": "C21190", "10k": "C25804", "100k": "C25803",
          "2k2": "C4190", "680": "C23228 verify", "1k5": "C22843 verify", "120": "C22787 verify"}
LCSC_C = {"100nF": "C14663", "100pF": "C14858", "1uF": "C15849", "4.7uF": "C19666 verify",
          "10uF": "C15850", "10nF": "C57112", "47uF": "verify", "18pF": "C1647 verify"}

PARTS = []
_group = [""]
_n = {"R": 0, "C": 0, "D": 0, "TP": 0}


def group(name):
    _group[0] = name


def part(ref, sym, value, fp, pins, smd, desc, lcsc="", mpn=""):
    PARTS.append(dict(ref=ref, sym=sym, value=value, fp=fp, pins=pins, smd=smd, desc=desc,
                      lcsc=lcsc, mpn=mpn, pos=None, group=_group[0]))


def nxt(kind):
    _n[kind] += 1
    return f"{kind}{_n[kind]}"


def R(value, a, b, desc):
    part(nxt("R"), "Device:R", value, FP["R"], {"1": a, "2": b}, True, desc, LCSC_R.get(value, ""))


def C(value, a, b, desc, fp="C"):
    part(nxt("C"), "Device:C", value, FP[fp], {"1": a, "2": b}, True, desc, LCSC_C.get(value, ""))


def TP(net, desc):
    part(nxt("TP"), "Connector:TestPoint", net, FP["TP"], {"1": net}, False, desc)


# === MCU =========================================================================================
group("MCU, clock, reset and boot")
mcu_pins = {name: net for name, (net, *_rest) in PINMAP.items()}
mcu_pins.update({"VBAT": "+3V3", "VDD": "+3V3", "VSS": "GND", "VDDA": "+3V3A", "VSSA": "GND",
                 "VREF+": "+3V3A"})
part("U1", "MCU_ST_STM32G4:STM32G474RETx", "STM32G474RET6", FP["QFP64"], mcu_pins, True,
     "MCU, Cortex-M4F 170 MHz, 512 KB flash, 128 KB RAM", "C521608", "STM32G474RET6")
for _ in range(4):
    C("100nF", "+3V3", "GND", "VDD decoupling, one per VDD pin")
C("100nF", "+3V3", "GND", "VBAT decoupling")
C("4.7uF", "+3V3", "GND", "VDD bulk")
part("FB1", "Device:FerriteBead_Small", "600R@100MHz", "Inductor_SMD:L_0603_1608Metric",
     {"1": "+3V3", "2": "+3V3A"}, True, "VDDA filter", "C1015 verify")
C("1uF", "+3V3A", "GND", "VDDA / VREF+ bulk")
C("100nF", "+3V3A", "GND", "VREF+ decoupling (DS12712 figure 17)")
C("10nF", "+3V3A", "GND", "VDDA decoupling (DS12712 figure 17)")
part("Y1", "Device:Crystal_GND24", "8MHz", FP["XTAL"],
     {"1": "OSC_IN", "2": "GND", "3": "OSC_OUT", "4": "GND"}, True,
     "8 MHz crystal, 3225, 12 pF load (18 pF capacitors assume about 3 pF of stray)", "verify")
C("18pF", "OSC_IN", "GND", "HSE load capacitor")
C("18pF", "OSC_OUT", "GND", "HSE load capacitor")
part("SW1", "Switch:SW_Push", "RESET", FP["SW"], {"1": "NRST", "2": "GND"}, True, "RESET button", "verify")
C("100nF", "NRST", "GND", "NRST filter")
part("SW2", "Switch:SW_Push", "BOOT", FP["SW"], {"1": "BOOT_SW", "2": "+3V3"}, True,
     "BOOT button: hold, press RESET, release = ROM bootloader on USART2", "verify")
R("330", "BOOT_SW", "BOOT0", "BOOT button series resistor")
R("10k", "BOOT0", "GND", "BOOT0 pull-down: boot from flash")
part("J8", "Connector_Generic:Conn_01x06", "SWD", FP["H6"],
     {"1": "+3V3", "2": "SWCLK", "3": "GND", "4": "SWDIO", "5": "NRST", "6": "SWO"}, False,
     "SWD for ST-LINK/V2: 3V3 (VTref), SWCLK, GND, SWDIO, NRST, SWO", "", "2.54 mm 1x6 header")

# === Power ========================================================================================
group("Power: Sabertooth 5 V BEC, protection, 3.3 V, fused sensor feeds")
# The board runs from the Sabertooth 2x32 5 V BEC (4.85 to 5.15 V, 1 A max) on J4 pin 1.
part("F1", "Device:Polyfuse", "1.1A 16V", FP["FUSE1812"], {"1": "VIN", "2": "VIN_F"}, True,
     "Main resettable fuse, 1.1 A hold. Must be rated 16 V or more: it has to open if the BEC fails "
     "to battery voltage and the TVS conducts", "verify")
part("Q1", "Device:Q_PMOS_GSD", "AO3401A", FP["SOT23"], {"1": "GND", "2": "+5V", "3": "VIN_F"}, True,
     "Reverse polarity protection, P-FET (drain to input, source to +5V)", "C15127 verify", "AO3401A")
part(nxt("D"), "Device:D_TVS", "SMAJ5.0CA", FP["SMA"], {"1": "+5V", "2": "GND"}, True,
     "Bidirectional TVS on +5V", "verify", "SMAJ5.0CA")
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
     "Power LED, +3V3 present", "C72043 verify")
part("F2", "Device:Polyfuse", "0.5A", FP["FUSE1206"], {"1": "+5V", "2": "+5V_EXT"}, True,
     "Fuse for the 5 V that leaves the board (sonars, RC receiver, encoders, E-stop loop). Pick a "
     "low-resistance part: the HC-SR04 needs 4.5 V", "verify")
C("47uF", "+5V_EXT", "GND", "Bulk for the sonar transmit bursts", "C1206")
part("F3", "Device:Polyfuse", "0.35A", FP["FUSE1206"], {"1": "+3V3", "2": "+3V3_EXT"}, True,
     "Fuse for the 3.3 V that leaves the board (ToF sensors)", "verify")
C("10uF", "+3V3_EXT", "GND", "ToF supply bulk", "C0805")
TP("+5V", "Test point +5V")
TP("+3V3", "Test point +3V3")
TP("GND", "Test point GND")

# === Sabertooth and E-stop ========================================================================
group("Sabertooth 2x32: Packet Serial, power in, hardware E-stop loop")
R("100", "SAB_S1", "SAB_S1_C", "Series 100 ohm to Sabertooth S1")
R("10k", "+3V3", "SAB_S1", "S1 pull-up: the line idles while the MCU is in reset or in the bootloader")
R("330", "SAB_S2_C", "SAB_S2", "Series 330 ohm on SAB_S2")
C("100pF", "SAB_S2", "GND", "Filter on SAB_S2")
# Hardware E-stop: Sabertooth DIP switch 6 OFF enables its emergency stops; A1 (M1) and A2 (M2) are
# active low with internal pull-downs, so each motor runs only while its input is held at 5 V.
# +5V_EXT -> E-stop switch (NC) -> ESTOP_LOOP -> A1 and A2. The MCU only monitors the loop.
part("J6", "Connector_Generic:Conn_01x02", "E-STOP", FP["XH2"], {"1": "+5V_EXT", "2": "ESTOP_LOOP"}, False,
     "E-stop, NC switch in series with the Sabertooth enable: open = motors off, with or without the MCU",
     "", "JST B2B-XH-A")
R("2k2", "ESTOP_LOOP", "GND", "Loop pull-down: defined low when open, 2.3 mA through the switch contact")
R("100", "ESTOP_LOOP", "SAB_A1", "Series 100 ohm to Sabertooth A1 (enables M1)")
R("100", "ESTOP_LOOP", "SAB_A2", "Series 100 ohm to Sabertooth A2 (enables M2)")
R("1k", "ESTOP_LOOP", "ESTOP", "E-stop monitor to PC10: high = run, low = STOP")
C("100pF", "ESTOP", "GND", "Filter on ESTOP")
part("J4", "Connector_Generic:Conn_01x06", "SABERTOOTH", FP["XH6"],
     {"1": "VIN", "2": "GND", "3": "SAB_S1_C", "4": "SAB_S2_C", "5": "SAB_A1", "6": "SAB_A2"}, False,
     "Sabertooth: 5V (BEC, powers the board), 0V, S1, S2, A1, A2", "", "JST B6B-XH-A")
TP("SAB_S1", "Test point Sabertooth S1")
TP("SAB_S2", "Test point Sabertooth S2")

# === Jetson =======================================================================================
group("Jetson UART (USART2, ROM bootloader port)")
R("100", "JET_TX", "JET_TX_C", "Series 100 ohm to Jetson RX")
R("100", "JET_RX_C", "JET_RX_B", "Series 100 ohm from Jetson TX")
R("100k", "+3V3", "JET_RX_B", "Pull-up: cable unplugged = UART idle")
part("U6", "74xGxx:74LVC1G17", "74LVC1G17", FP["SOT235"],
     {"2": "JET_RX_B", "3": "GND", "4": "JET_RX", "5": "+3V3"}, True,
     "Schmitt buffer with power-off protection: a powered Jetson cannot back-feed PA3 (3.6 V pin, no "
     "injection allowed) while this board is off", "C7836 verify", "SN74LVC1G17DBVR")
C("100nF", "+3V3", "GND", "Decoupling U6")
part("J5", "Connector_Generic:Conn_01x03", "JETSON", FP["XH3"],
     {"1": "GND", "2": "JET_TX_C", "3": "JET_RX_C"}, False,
     "Jetson UART: GND, TX to Jetson pin 10, RX from Jetson pin 8 (v1.2 pinout)", "", "JST B3B-XH-A")
TP("JET_TX", "Test point Jetson TX")
TP("JET_RX", "Test point Jetson RX")

# === Encoders =====================================================================================
group("Encoders (AMT102-V): TIM4 and TIM3, 330 ohm + 100 pF per input")
part(nxt("D"), "Device:D_Schottky", "B5819W", FP["SOD123"], {"1": "+5V_ENC", "2": "+5V_EXT"}, True,
     "Encoder supply diode (as v1.2), required: keeps the encoder A outputs under the 5.0 V limit of PB4 and PB6", "C8598", "B5819W")
C("100nF", "+5V_ENC", "GND", "Encoder supply decoupling")
for e in (1, 2):
    for s in "ABX":
        R("330", f"ENC{e}_{s}_C", f"ENC{e}_{s}", f"Series 330 ohm on ENC{e}_{s}")
        C("100pF", f"ENC{e}_{s}", "GND", f"Filter on ENC{e}_{s}")
    part(f"J{1 + e}", "Connector_Generic:Conn_01x05", f"ENC{e}", FP["XH5"],
         {"1": f"ENC{e}_B_C", "2": "+5V_ENC", "3": f"ENC{e}_A_C", "4": f"ENC{e}_X_C", "5": "GND"}, False,
         f"Encoder {e}, AMT102-V order B 5V A X G (as v1.2)", "", "JST B5B-XH-A")

# === RC receiver ==================================================================================
group("RC receiver: 4 PWM channels on TIM1")
for c in range(1, 5):
    R("330", f"RC{c}_C", f"RC{c}", f"Series 330 ohm on RC{c}")
    C("100pF", f"RC{c}", "GND", f"Filter on RC{c}")
    R("100k", f"RC{c}_C", "GND", f"RC{c} pull-down, receiver unplugged = low")
rc = {}
for c in range(4):
    rc[str(3 * c + 1)] = f"RC{c + 1}_C"
    rc[str(3 * c + 2)] = "+5V_EXT"
    rc[str(3 * c + 3)] = "GND"
part("J9", "Connector_Generic:Conn_01x12", "RC IN", FP["RC"], rc, False,
     "RC receiver, 4 channels, S + - per row (v1.2 pinout)", "", "2.54 mm 3x4 header")

# === Sonars =======================================================================================
group("Sonars (HC-SR04): paired triggers from TIM15 through 5 V buffers, echoes on TIM8")
for pair, trig, ref in (("A", "US_TRIG_A", "U3"), ("B", "US_TRIG_B", "U4")):
    part(ref, "Logic_LevelTranslator:SN74LV1T34DBV", "SN74LV1T34", FP["SOT235"],
         {"1": "", "2": trig, "3": "GND", "4": f"TRIG_{pair}_5V", "5": "+5V"}, True,
         f"Trigger buffer pair {pair}, 3.3 V in, 5 V out", "C100024", "SN74LV1T34DBVR")
    C("100nF", "+5V", "GND", f"Decoupling {ref}")
    R("100k", trig, "GND", f"Pull-down: no trigger while the MCU pin floats at reset ({ref} input)")
trig_of = {1: "TRIG_A_5V", 3: "TRIG_A_5V", 2: "TRIG_B_5V", 4: "TRIG_B_5V"}
for s in range(1, 5):
    R("1k", f"US{s}_ECHO_C", f"US{s}_ECHO", f"Sonar {s} echo series 1k")
    R("10k", f"US{s}_ECHO_C", "GND", f"Sonar {s} echo pull-down, unplugged = low")
    part(f"J{9 + s}", "Connector_Generic:Conn_01x04", f"SONAR{s}", FP["XH4"],
         {"1": "+5V_EXT", "2": trig_of[s], "3": f"US{s}_ECHO_C", "4": "GND"}, False,
         f"HC-SR04 #{s}: 5V, TRIG, ECHO, GND", "", "JST B4B-XH-A")

# === ToF ==========================================================================================
group("ToF (VL53L4CD): I2C1 front, I2C3 rear, XSHUT and INT per sensor")
for bus in ("TOFF", "TOFR"):
    for sig in ("SCL", "SDA"):
        R("2k2", "+3V3_EXT", f"{bus}_{sig}", f"I2C pull-up {bus}_{sig}, on the sensor supply")
        R("100", f"{bus}_{sig}", f"{bus}_{sig}_C", f"Series 100 ohm on {bus}_{sig}: the cables run near the motors")
for t in range(1, 5):
    bus = "TOFF" if t <= 2 else "TOFR"
    R("10k", "+3V3_EXT", f"TOF{t}_INT", f"ToF {t} GPIO1 pull-up (open-drain output)")
    R("10k", "+3V3_EXT", f"TOF{t}_XSHUT", f"ToF {t} XSHUT pull-up to the sensor supply; drive the MCU pin open-drain, "
      "so XSHUT is never raised while the sensor supply is off (VL53L4CD power sequence)")
    part(f"J{13 + t}", "Connector_Generic:Conn_01x06", f"TOF{t}", FP["XH6"],
         {"1": "+3V3_EXT", "2": "GND", "3": f"{bus}_SDA_C", "4": f"{bus}_SCL_C", "5": f"TOF{t}_XSHUT",
          "6": f"TOF{t}_INT"}, False,
         f"VL53L4CD #{t} ({'front' if t <= 2 else 'rear'}): 3V3, GND, SDA, SCL, XSHUT, INT",
         "", "JST B6B-XH-A")

# === CAN ==========================================================================================
group("CAN FD: TJA1051T/3, ESD, jumper termination")
part("U5", "Interface_CAN_LIN:TJA1051T-3", "TJA1051T/3", FP["SOIC8"],
     {"1": "CAN_TX", "2": "GND", "3": "+5V", "4": "CAN_RX", "5": "+3V3", "6": "CANL", "7": "CANH",
      "8": "CAN_S"}, True, "CAN FD transceiver, 5 V supply, 3.3 V VIO", "C38695 verify", "TJA1051T/3,118")
C("100nF", "+5V", "GND", "U5 VCC decoupling")
C("100nF", "+3V3", "GND", "U5 VIO decoupling")
R("10k", "CAN_S", "GND", "S pull-down: normal mode by default; PB10 high = silent (listen only)")
part(nxt("D"), "Device:D_TVS_Dual_AAC", "PESD2CAN", FP["SOT23"], {"1": "CANH", "2": "CANL", "3": "GND"}, True,
     "CAN bus ESD protection", "verify", "PESD2CAN")
R("120", "CANH", "CAN_TERM", "CAN termination, active with JP1 fitted")
part("JP1", "Connector_Generic:Conn_01x02", "CAN TERM", FP["H2"], {"1": "CAN_TERM", "2": "CANL"}, False,
     "Fit the jumper only on the boards at the two ends of the bus", "", "2.54 mm 1x2 header + jumper")
for ref in ("J7", "J18"):
    part(ref, "Connector_Generic:Conn_01x03", "CAN", FP["XH3"], {"1": "CANH", "2": "CANL", "3": "GND"}, False,
         "CAN bus: CANH, CANL, GND (two connectors in parallel for daisy-chaining)", "", "JST B3B-XH-A")

# === LEDs =========================================================================================
group("LEDs: all sink current; PC13-PC15 together stay under 3 mA")
R("2k2", "+5V", "LED_HB_A", "Heartbeat LED resistor, from 5 V, about 1 mA")
part(nxt("D"), "Device:LED", "BLUE", FP["LED"], {"1": "LED_HB", "2": "LED_HB_A"}, True,
     "Heartbeat LED, PC13 open-drain", "C72041 verify")
for i in range(1, 5):
    R("680", "+3V3", f"LED_US{i}_A", f"Sonar {i} LED resistor, about 2 mA")
    part(nxt("D"), "Device:LED", "RED", FP["LED"], {"1": f"LED_US{i}", "2": f"LED_US{i}_A"}, True,
         f"Sonar {i} LED", "C2286 verify")
for i in range(1, 5):
    R("1k5", "+3V3", f"LED_TOF{i}_A", f"ToF {i} LED resistor, about 0.9 mA (ToF 3 and 4 are on PC14, PC15)")
    part(nxt("D"), "Device:LED", "YELLOW", FP["LED"], {"1": f"LED_TOF{i}", "2": f"LED_TOF{i}_A"}, True,
         f"ToF {i} LED", "C72038 verify")

# === Mechanical ===================================================================================
group("Mechanical")
for i in range(4):
    part(f"H{i + 1}", "Mechanical:MountingHole", "M3", FP["HOLE"], {}, False, "M3 mounting hole")

POWER_NETS = {"VIN", "VIN_F", "+5V", "+5V_EXT", "+5V_ENC", "+3V3", "+3V3_EXT", "+3V3A", "GND"}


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
