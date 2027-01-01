#!/usr/bin/env python3
"""Generate docs/images/wiring-diagram.svg, the animated wiring diagram of the
MyzharBot Motor and Sensor Control v2.0 (hardware/motor-sensor-control).

Usage: python3 scripts/gen_wiring_diagram.py [output.svg]
Without an argument it writes docs/images/wiring-diagram.svg.
The MCU pins below follow scripts/pinmap.py: edit both together.
"""
import os
import sys

W, H = 1560, 1330
BX0, BY0, BX1, BY1 = 480, 110, 1000, 960      # board outline
out = []
a = out.append

C = {
    "5v": "#d62728", "gnd": "#444444", "pwr": "#8c564b", "uart": "#1f77b4", "sabre": "#ff7f0e",
    "enc": "#2ca02c", "dbg": "#9467bd", "3v3": "#e377c2", "rc": "#17becf", "sonar": "#bcbd22",
    "i2c": "#7f3fbf", "can": "#1a9e77", "ctl": "#8a8a8a", "estop": "#e6550d",
}

a(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
  'font-family="DejaVu Sans, Helvetica, Arial, sans-serif" role="img" aria-labelledby="t d">')
a('<title id="t">MyzharBot Motor and Sensor Control v2.0 wiring diagram</title>')
a('<desc id="d">STM32G474RET6 board wired to an NVIDIA Jetson (UART), an ST-LINK/V2 (SWD and SWO), a regulated 5 V '
  'supply, a Sabertooth 2x32 (Packet Serial), two AMT102-V encoders, an RC receiver, an E-stop, four HC-SR04 sonars '
  'and four VL53L4CD ToF sensors on two I2C buses. Animated dashes show signal direction; the LEDs blink.</desc>')
a('''<style>
  .box { fill: #f7f7f7; stroke: #333; stroke-width: 2; }
  .board { fill: #1b3a6b; stroke: #0d1f3c; stroke-width: 2; }
  .title { font-size: 15px; font-weight: bold; fill: #222; }
  .sub { font-size: 11px; fill: #555; }
  .pin { font-family: "DejaVu Sans Mono", Consolas, monospace; font-size: 11.5px; fill: #222; }
  .spin { font-family: "DejaVu Sans Mono", Consolas, monospace; font-size: 9.5px; fill: #222; }
  .bpin { font-family: "DejaVu Sans Mono", Consolas, monospace; font-size: 11.5px; fill: #ffffff; }
  .vpin { font-family: "DejaVu Sans Mono", Consolas, monospace; font-size: 10px; fill: #ffffff; }
  .bsub { font-size: 11px; fill: #c9d6ee; }
  .w { fill: none; stroke-width: 2.5; stroke-linecap: round; stroke-linejoin: round; }
  .thick { stroke-width: 4.5; }
  .flow { stroke-dasharray: 9 6; animation: flow 1.2s linear infinite; }
  .fast { animation-duration: 0.5s; }
  .slow { animation-duration: 2s; }
  .bidir { animation: flow 0.9s linear infinite alternate; }
  @keyframes flow { from { stroke-dashoffset: 0; } to { stroke-dashoffset: -30; } }
  .led { animation: blink 1s steps(1) infinite; }
  @keyframes blink { 0% { opacity: 1; } 50% { opacity: 0.18; } }
  @media (prefers-reduced-motion: reduce) { .flow, .bidir, .led { animation: none; } }
  .dot { stroke: none; }
</style>''')
a(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')
a('<text x="40" y="44" style="font-size:22px;font-weight:bold;fill:#222">MyzharBot Motor and Sensor Control v2.0: wiring</text>')
a('<text x="40" y="68" class="sub" style="font-size:13px">STM32G474RET6 on one board (hardware/motor-sensor-control). '
  'Animated dashes show signal direction. Sensor power and GND are not drawn.</text>')


def wire(d, color, cls="", extra=""):
    a(f'<path d="{d}" class="w {cls}" stroke="{color}" {extra}/>')


def term(x, y, color="#333"):
    a(f'<circle cx="{x}" cy="{y}" r="3.5" fill="{color}" class="dot"/>')


def junction(x, y, color):
    a(f'<circle cx="{x}" cy="{y}" r="5" fill="{color}" class="dot"/>')


def text(x, y, s, cls="pin", anchor="start", extra=""):
    a(f'<text x="{x}" y="{y + 4}" class="{cls}" text-anchor="{anchor}" {extra}>{s}</text>')


def vtext(x, y, s, cls="vpin"):
    a(f'<text x="{x}" y="{y}" class="{cls}" transform="rotate(-90 {x} {y})">{s}</text>')


# ================================================================ board
a(f'<rect x="{BX0}" y="{BY0}" width="{BX1 - BX0}" height="{BY1 - BY0}" rx="10" class="board"/>')
a('<text x="740" y="134" class="title" text-anchor="middle" style="fill:#fff">MyzharBot Motor and Sensor Control</text>')
text(740, 150, "v2.0, powered by the Sabertooth 5 V, no USB", "bsub", "middle")
# MCU
a('<rect x="690" y="400" width="100" height="100" rx="4" fill="#111" stroke="#666"/>')
for i, s in enumerate(["STM32", "G474RET6", "LQFP64"]):
    a(f'<text x="740" y="{437 + 16 * i}" text-anchor="middle" style="font-size:11px;fill:#ddd;font-weight:bold">{s}</text>')
# LEDs
text(740, 182, "LEDs (sink current)", "bsub", "middle")
leds = [("#3d7bff", "PC13", 0.0)] + [("#ff3b30", f"US{i}", 0.25 * i) for i in range(1, 5)] + \
       [("#ffcc00", f"ToF{i}", 0.25 * i + 0.12) for i in range(1, 5)]
for k, (col, lab, delay) in enumerate(leds):
    x = 652 + 22 * k
    a(f'<circle cx="{x}" cy="205" r="7" fill="{col}" stroke="#0d1f3c" class="led" style="animation-delay:{delay}s"/>')
    vtext(x + 4, 248, lab, "vpin")
text(740, 266, "blue heartbeat, red sonar, yellow ToF", "bsub", "middle")
# Buttons, power, buffers
for x, s in ((690, "RESET"), (790, "BOOT")):
    a(f'<rect x="{x - 26}" y="560" width="52" height="26" rx="5" fill="#2b2b2b" stroke="#c9d6ee"/>')
    a(f'<circle cx="{x}" cy="573" r="7" fill="#555" stroke="#999"/>')
    text(x, 600, s, "bsub", "middle")
text(740, 624, "BOOT + RESET = ROM bootloader on USART2", "bsub", "middle")
a('<rect x="645" y="660" width="190" height="58" rx="5" fill="#0d1f3c" stroke="#c9d6ee"/>')
text(740, 676, "Fuse, eFuse (OVP), TVS", "bsub", "middle")
text(740, 692, "LDL1117 3.3 V, sensor fuses", "bsub", "middle")
text(740, 708, "B5819W to encoder 5 V", "bsub", "middle")
a('<rect x="650" y="770" width="180" height="58" rx="5" fill="#0d1f3c" stroke="#c9d6ee"/>')
text(740, 786, "2x SN74LV1T34: triggers to 5 V", "bsub", "middle")
text(740, 802, "echo: 1k + 10k pull-down", "bsub", "middle")
text(740, 818, "ToF INT: 10k pull-up", "bsub", "middle")
a('<rect x="496" y="680" width="130" height="40" rx="5" fill="#0d1f3c" stroke="#c9d6ee"/>')
text(561, 694, "TJA1051T/3, FDCAN2", "bsub", "middle")
text(561, 710, "PB12 RX, PB13 TX", "bsub", "middle")

# ================================================================ left side
# Jetson
a('<rect x="40" y="120" width="260" height="150" rx="8" class="box"/>')
text(60, 138, "NVIDIA Jetson AGX Orin", "title")
text(60, 156, "40-pin header, 3.3 V logic", "sub")
for y, s in [(180, "10 · UART RXD"), (210, "8 · UART TXD"), (240, "6 · GND")]:
    text(290, y, s, "pin", "end")
# ST-LINK
a('<rect x="40" y="300" width="260" height="260" rx="8" class="box"/>')
text(60, 318, "ST-LINK/V2", "title")
text(60, 336, "20-pin JTAG/SWD, to J8 (1x6)", "sub")
stl = [(360, "1 · VAPP"), (395, "7 · SWDIO"), (430, "9 · SWCLK"), (465, "13 · SWO"), (500, "15 · NRST"), (530, "20 · GND")]
for y, s in stl:
    text(290, y, s, "pin", "end")
# CAN bus
a('<rect x="40" y="580" width="260" height="100" rx="8" class="box"/>')
text(60, 598, "CAN bus (J7, J18)", "title")
text(60, 616, "120 Ω termination: solder R81", "sub")
for y, s in [(640, "CANH"), (662, "CANL")]:
    text(290, y, s, "pin", "end")
# RC receiver
a('<rect x="40" y="710" width="260" height="146" rx="8" class="box"/>')
text(60, 728, "RC receiver (Eachine TX6)", "title")
text(60, 746, "PWM, powered from J9 +5V", "sub")
for i in range(6):
    text(290, 766 + 16 * i, f"CH{i + 1}", "pin", "end")
# E-stop
a('<rect x="40" y="880" width="260" height="60" rx="8" class="box"/>')
text(60, 898, "E-stop switch", "title")
text(60, 916, "NC, external, on J6", "sub")
text(60, 930, "press = motors off", "sub")
# the switch itself, drawn released: the bar closes the two contacts, the button pushes it away from them
a(f'<path d="M262,900 H228 M258,922 H228" stroke="{C["estop"]}" stroke-width="2" fill="none"/>')
a('<circle cx="228" cy="900" r="3" fill="#333"/><circle cx="228" cy="922" r="3" fill="#333"/>')
a('<path d="M232,894 V928 M232,911 H206" stroke="#333" stroke-width="2.5" fill="none"/>')
a('<path d="M206,899 V923 A12,12 0 0 1 206,899 Z" fill="#d62728" stroke="#333" stroke-width="1.5"/>')
text(290, 900, "+5V", "pin", "end")
text(290, 922, "LOOP", "pin", "end")

left = [(180, "PA2 USART2_TX"), (210, "PA3 USART2_RX"), (240, "GND"),
        (360, "3V3"), (395, "PA13 SWDIO"), (430, "PA14 SWCLK"), (465, "PB3 SWO"), (500, "NRST"), (530, "GND"),
        (640, "CANH"), (662, "CANL"),
        (766, "PC0 TIM1_CH1"), (782, "PA9 TIM1_CH2"), (798, "PC2 TIM1_CH3"), (814, "PA11 TIM1_CH4"),
        (830, "PC12 TIM5_CH2"), (846, "PC14 EXTI14"),
        (900, "+5V (fused)"), (922, "LOOP · PC10 monitor")]
for y, s in left:
    text(BX0 + 10, y, s, "bpin")
wire(f"M{BX0},180 H300", C["uart"], "flow")
wire(f"M300,210 H{BX0}", C["uart"], "flow")
wire(f"M300,240 H{BX0}", C["gnd"])
wire(f"M{BX0},360 H300", C["3v3"])
wire(f"M300,395 H{BX0}", C["dbg"], "bidir")
wire(f"M300,430 H{BX0}", C["dbg"], "flow")
wire(f"M{BX0},465 H300", C["dbg"], "flow")
wire(f"M300,500 H{BX0}", C["dbg"], "flow")
wire(f"M300,530 H{BX0}", C["gnd"])
wire(f"M300,640 H{BX0}", C["can"], "flow bidir")
wire(f"M300,662 H{BX0}", C["can"], "flow bidir")
for i in range(6):
    wire(f"M300,{766 + 16 * i} H{BX0}", C["rc"], "flow slow")
wire(f"M{BX0},900 H300", C["5v"])
wire(f"M300,922 H{BX0}", C["estop"], "flow slow")
for y, _ in left:
    term(300, y)
    term(BX0, y)

# ================================================================ right side: Sabertooth, motors, encoders
SX = 1150
a(f'<rect x="{SX}" y="110" width="240" height="260" rx="8" class="box"/>')
text(SX + 120, 132, "Sabertooth 2x32", "title", "middle")
text(SX + 120, 150, "Packet Serial, 5 V BEC (1 A), J4", "sub", "middle")
a(f'<rect x="{SX + 280}" y="160" width="95" height="130" rx="6" class="box"/>')
a(f'<rect x="{SX + 312}" y="152" width="30" height="8" fill="#333"/>')
text(SX + 327, 215, "Battery", "title", "middle")
text(SX + 327, 235, "12 V", "sub", "middle")


def motor(y, n):
    x = SX + 140
    a(f'<rect x="{x}" y="{y}" width="130" height="100" rx="10" fill="#cfd4da" stroke="#333" stroke-width="2"/>')
    a(f'<rect x="{x + 130}" y="{y + 15}" width="45" height="70" rx="4" fill="#aab2bb" stroke="#333" stroke-width="2"/>')
    a(f'<rect x="{x + 175}" y="{y + 44}" width="16" height="12" fill="#777" stroke="#333"/>')
    text(x + 65, y + 50, f"Motor {n}", "title", "middle")
    text(x + 65, y + 70, "E192 12 V", "sub", "middle")
    text(x + 152, y + 50, "gear", "sub", "middle")


def encoder(y, n):
    a(f'<rect x="{SX}" y="{y}" width="110" height="140" rx="6" fill="#e8f5e9" stroke="#333" stroke-width="2"/>')
    for i, s in enumerate(["B", "5V", "A", "X", "G"]):
        text(SX + 10, y + 20 + 25 * i, s)
    text(SX + 68, y + 62, "AMT102-V", "sub", "middle")
    text(SX + 68, y + 80, f"#{n}", "title", "middle")


motor(430, 1)
encoder(410, 1)
motor(620, 2)
encoder(600, 2)
for y, s in [(180, "5V"), (220, "0V"), (270, "S1"), (310, "S2"), (338, "A1+A2")]:
    text(SX + 10, y, s)
for y, s in [(200, "B+"), (250, "B−")]:
    text(SX + 230, y, s, "pin", "end")
for x, s in [(SX + 150, "M1A"), (SX + 180, "M1B"), (SX + 205, "M2A"), (SX + 230, "M2B")]:
    a(f'<text x="{x}" y="358" class="pin" text-anchor="middle" style="font-size:9.5px">{s}</text>')

right = [(180, "+5V IN (fuse, eFuse)"), (220, "GND"), (270, "PC4 USART1_TX"), (310, "PA10 USART1_RX"), (338, "E-STOP LOOP (enable)"), (365, "+5V_ENC (B5819W)"), (390, "GND"),
         (430, "PA12 TIM4_CH2"), (480, "PB6 TIM4_CH1"), (505, "PA8 TIM4_ETR"),
         (620, "PB5 TIM3_CH2"), (670, "PB4 TIM3_CH1"), (695, "PD2 TIM3_ETR")]
for y, s in right:
    text(BX1 - 10, y, s, "bpin", "end")
# power leads
wire(f"M{SX + 280},200 H{SX + 240}", C["5v"], "thick")
wire(f"M{SX + 280},250 H{SX + 240}", C["gnd"], "thick")
wire(f"M{SX + 150},370 V430", C["pwr"], "thick")
wire(f"M{SX + 180},370 V430", C["pwr"], "thick")
wire(f"M{SX + 205},370 V405 H{SX + 360} V580 H{SX + 150} V620", C["pwr"], "thick")
wire(f"M{SX + 230},370 V395 H{SX + 375} V590 H{SX + 180} V620", C["pwr"], "thick")
# Sabertooth signals
wire(f"M{SX},180 H{BX1}", C["5v"], "thick")
wire(f"M{SX},220 H{BX1}", C["gnd"], "thick")
wire(f"M{BX1},270 H{SX}", C["sabre"], "flow")
wire(f"M{SX},310 H{BX1}", C["sabre"], "flow")
wire(f"M{BX1},338 H{SX}", C["estop"], "flow slow")
# encoder supply rails
RX5, RXG = BX1 + 80, BX1 + 100
wire(f"M{BX1},365 H{RX5} V645", C["5v"])
wire(f"M{SX},455 H{RX5}", C["5v"])
wire(f"M{SX},645 H{RX5}", C["5v"])
wire(f"M{BX1},390 H{RXG} V720", C["gnd"])
wire(f"M{SX},530 H{RXG}", C["gnd"])
wire(f"M{SX},720 H{RXG}", C["gnd"])
for y in (455, 645):
    junction(RX5, y, C["5v"])
for y in (530, 720):
    junction(RXG, y, C["gnd"])
for y in (430, 480, 505, 620, 670, 695):
    wire(f"M{SX},{y} H{BX1}", C["enc"], "flow fast")
for y, _ in right:
    term(BX1, y)
for y in (180, 220, 270, 310, 338, 430, 455, 480, 505, 530, 620, 645, 670, 695, 720):
    term(SX, y)

# ================================================================ bottom: sonars and ToF
SON_Y, TOF_Y = 1130, 1130
son_x = [470 + 132 * i for i in range(4)]        # box left edges, width 120
tof_x = [1020 + 132 * i for i in range(4)]       # box left edges, width 122
SON_PIN = {"5V": 14, "TRIG": 44, "ECHO": 76, "GND": 106}
TOF_PIN = {"3V3": 10, "GND": 30, "SCL": 50, "SDA": 70, "INT": 90, "XSH": 110}
for i, x in enumerate(son_x):
    a(f'<rect x="{x}" y="{SON_Y}" width="120" height="80" rx="6" fill="#fffbe6" stroke="#333" stroke-width="2"/>')
    for k, v in SON_PIN.items():
        text(x + v, SON_Y + 14, k, "spin", "middle")
    text(x + 60, SON_Y + 46, "HC-SR04", "sub", "middle")
    text(x + 60, SON_Y + 64, f"#{i + 1}", "title", "middle")
for i, x in enumerate(tof_x):
    a(f'<rect x="{x}" y="{TOF_Y}" width="122" height="80" rx="6" fill="#f3ecff" stroke="#333" stroke-width="2"/>')
    for k, v in TOF_PIN.items():
        text(x + v, TOF_Y + 14, k, "spin", "middle")
    text(x + 61, TOF_Y + 46, "VL53L4CD", "sub", "middle")
    text(x + 61, TOF_Y + 64, f"#{i + 1} {'front' if i < 2 else 'rear'}", "title", "middle")

# board bottom pins: (label, color, classes, direction "out"/"in"/"bi", targets [(x, y)])
st = lambda i, k: (son_x[i] + SON_PIN[k], SON_Y)
tt = lambda i, k: (tof_x[i] + TOF_PIN[k], TOF_Y)
bottom = [   # ordered by first target, so that the wires do not cross
    ("PB14 TRIG A", C["sonar"], "out", [st(0, "TRIG"), st(2, "TRIG")]),
    ("PC6 ECHO1", C["sonar"], "in", [st(0, "ECHO")]),
    ("PB15 TRIG B", C["sonar"], "out", [st(1, "TRIG"), st(3, "TRIG")]),
    ("PC7 ECHO2", C["sonar"], "in", [st(1, "ECHO")]),
    ("PB9 ECHO3", C["sonar"], "in", [st(2, "ECHO")]),
    ("PC9 ECHO4", C["sonar"], "in", [st(3, "ECHO")]),
    ("PA15 SCL1", C["i2c"], "out", [tt(0, "SCL"), tt(1, "SCL")]),
    ("PB7 SDA1", C["i2c"], "bi", [tt(0, "SDA"), tt(1, "SDA")]),
    ("PB11 INT1/2", C["ctl"], "in", [tt(0, "INT"), tt(1, "INT")]),
    ("PB0 XSHUT1", C["ctl"], "out", [tt(0, "XSH")]),
    ("PB1 XSHUT2", C["ctl"], "out", [tt(1, "XSH")]),
    ("PC8 SCL3", C["i2c"], "out", [tt(2, "SCL"), tt(3, "SCL")]),
    ("PC11 SDA3", C["i2c"], "bi", [tt(2, "SDA"), tt(3, "SDA")]),
    ("PA0 INT3/4", C["ctl"], "in", [tt(2, "INT"), tt(3, "INT")]),
    ("PB2 XSHUT3", C["ctl"], "out", [tt(2, "XSH")]),
    ("PC5 XSHUT4", C["ctl"], "out", [tt(3, "XSH")]),
]
for k, (lab, col, d, targets) in enumerate(bottom):
    bx = 650 + 19 * k
    by = 975 + 7.5 * (len(bottom) - 1 - k)   # left pins run deeper
    vtext(bx + 4, BY1 - 8, lab)
    cls = {"out": "flow", "in": "flow", "bi": "bidir"}[d]
    if col == C["sonar"] and d == "in":
        cls += " slow"
    if d == "in":   # sensor to board: draw from the first target up to the board
        tx, ty = targets[0]
        wire(f"M{tx},{ty} V{by} H{bx} V{BY1}", col, cls)
        for tx2, ty2 in targets[1:]:
            wire(f"M{tx2},{ty2} V{by} H{tx}", col, cls)
            junction(tx, by, col)
    else:
        tx, ty = targets[0]
        wire(f"M{bx},{BY1} V{by} H{tx} V{ty}", col, cls)
        for tx2, ty2 in targets[1:]:
            wire(f"M{tx},{by} H{tx2} V{ty2}", col, cls)
            junction(tx, by, col)
    term(bx, BY1)
    for tx, ty in targets:
        term(tx, ty)

# ================================================================ legend
a('<rect x="40" y="980" width="400" height="200" rx="6" fill="#fafafa" stroke="#bbb"/>')
text(55, 997, "Legend", "title")
leg = [
    (C["5v"], "thick", "5 V (Sabertooth BEC)"), (C["gnd"], "", "GND"),
    (C["pwr"], "thick", "Battery / motor power"), (C["uart"], "flow", "UART to Jetson (3.3 V)"),
    (C["sabre"], "flow", "Packet Serial (Sabertooth)"), (C["enc"], "flow fast", "Encoder A/B/X, 5 V"),
    (C["dbg"], "flow", "SWD / SWO debug"), (C["3v3"], "", "3V3 target sense"),
    (C["rc"], "flow slow", "RC PWM, 6 channels"), (C["estop"], "flow slow", "E-stop enable loop"),
    (C["sonar"], "flow", "Sonar trigger / echo"), (C["i2c"], "bidir", "ToF I2C (front, rear)"),
    (C["ctl"], "flow", "ToF XSHUT / INT"), (C["can"], "flow bidir", "CAN bus"),
]
for i, (col, cls, label) in enumerate(leg):
    cx = 55 + (i % 2) * 195
    cy = 1022 + (i // 2) * 24
    wire(f"M{cx},{cy} H{cx + 34}", col, cls)
    text(cx + 42, cy, label, "sub")

a('<text x="40" y="1250" class="sub" style="font-size:12px">5 V inputs (encoders, Sabertooth S2, RC, E-stop, sonar '
  'echoes) reach 5 V tolerant (FT) pins through series resistors, no level shifter. Sonar triggers fire in pairs '
  '(1/3, 2/4) from TIM15; echoes are timed by TIM8.</text>')
a('<text x="40" y="1270" class="sub" style="font-size:12px">The board and the encoders run from the Sabertooth 5 V BEC '
  '(encoders through a B5819W). The E-stop switch opens the 5 V enable to Sabertooth A1/A2. The Jetson can reflash the MCU over the same UART after BOOT + RESET.</text>')
a('</svg>')

dst = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "images", "wiring-diagram.svg")
with open(dst, "w") as f:
    f.write("\n".join(out) + "\n")
