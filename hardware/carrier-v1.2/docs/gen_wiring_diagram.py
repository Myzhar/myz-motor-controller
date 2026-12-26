#!/usr/bin/env python3
"""Generate the v1.2 wiring diagram (hardware/carrier-v1.2/docs/wiring-diagram.svg), the animated wiring diagram.

Usage: python3 hardware/carrier-v1.2/docs/gen_wiring_diagram.py [output.svg]
Without an argument it writes wiring-diagram.svg next to this script.
Edit the pin labels and wires below when the pin map changes, then rerun.
"""
import os
import sys

W, H = 1340, 1010
out = []
a = out.append

C = {
    "5v": "#d62728", "gnd": "#444444", "pwr": "#8c564b", "uart": "#1f77b4",
    "sabre": "#ff7f0e", "enc": "#2ca02c", "dbg": "#9467bd", "3v3": "#e377c2", "rc": "#17becf",
}

a(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
  'font-family="DejaVu Sans, Helvetica, Arial, sans-serif" role="img" '
  'aria-labelledby="t d">')
a('<title id="t">myz-motor-controller wiring diagram</title>')
a('<desc id="d">WeAct STM32G473CEU6 board wired to an NVIDIA Jetson (UART), an ST-LINK/V2 (SWD and SWO), '
  'a Sabertooth 2x32 (Packet Serial and 5 V power), two AMT102-V encoders and an RC receiver (4 PWM channels through a 74LVC125A buffer). Animated dashes show signal direction.</desc>')
a('''<style>
  .box { fill: #f7f7f7; stroke: #333; stroke-width: 2; }
  .board { fill: #1b3a6b; stroke: #0d1f3c; stroke-width: 2; }
  .title { font-size: 15px; font-weight: bold; fill: #222; }
  .sub { font-size: 11px; fill: #555; }
  .pin { font-family: "DejaVu Sans Mono", Consolas, monospace; font-size: 11.5px; fill: #222; }
  .bpin { font-family: "DejaVu Sans Mono", Consolas, monospace; font-size: 11.5px; fill: #ffffff; }
  .bsub { font-size: 11px; fill: #c9d6ee; }
  .w { fill: none; stroke-width: 2.5; stroke-linecap: round; }
  .thick { stroke-width: 4.5; }
  .flow { stroke-dasharray: 9 6; animation: flow 1.2s linear infinite; }
  .fast { animation-duration: 0.5s; }
  .bidir { animation: flow 0.9s linear infinite alternate; }
  @keyframes flow { from { stroke-dashoffset: 0; } to { stroke-dashoffset: -30; } }
  @media (prefers-reduced-motion: reduce) { .flow, .bidir { animation: none; } }
  .dot { stroke: none; }
</style>''')
a(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')
a('<text x="40" y="44" style="font-size:22px;font-weight:bold;fill:#222">myz-motor-controller: wiring</text>')
a('<text x="40" y="68" class="sub" style="font-size:13px">WeAct module on the Motor IO Carrier v1.2 (hardware/carrier-v1.2). Animated dashes show signal direction.</text>')


def wire(d, color, cls="", extra=""):
    a(f'<path d="{d}" class="w {cls}" stroke="{color}" {extra}/>')


def term(x, y, color="#333"):
    a(f'<circle cx="{x}" cy="{y}" r="3.5" fill="{color}" class="dot"/>')


def junction(x, y, color):
    a(f'<circle cx="{x}" cy="{y}" r="5" fill="{color}" class="dot"/>')


def text(x, y, s, cls="pin", anchor="start"):
    a(f'<text x="{x}" y="{y + 4}" class="{cls}" text-anchor="{anchor}">{s}</text>')


# ---------------------------------------------------------------- boxes
# Jetson
a('<rect x="40" y="120" width="260" height="170" rx="8" class="box"/>')
text(60, 138, "NVIDIA Jetson", "title")
text(60, 156, "40-pin header, 3.3 V logic", "sub")
# ST-LINK
a('<rect x="40" y="380" width="260" height="270" rx="8" class="box"/>')
text(60, 398, "ST-LINK/V2", "title")
text(60, 416, "20-pin JTAG/SWD connector", "sub")
text(60, 666, "3V3/SWDIO/SWCLK/GND: module SWD header; SWO, NRST: carrier J8", "sub")
# Board
a('<rect x="470" y="110" width="320" height="680" rx="10" class="board"/>')
a('<text x="630" y="134" class="title" text-anchor="middle" style="fill:#fff">WeAct STM32G473CEU6</text>')
text(630, 150, "Mini Core Board, 170 MHz", "bsub", "middle")
a('<rect x="595" y="340" width="70" height="70" rx="4" fill="#111" stroke="#666"/>')
a('<text x="630" y="372" text-anchor="middle" style="font-size:11px;fill:#ddd;font-weight:bold">STM32</text>')
a('<text x="630" y="387" text-anchor="middle" style="font-size:11px;fill:#ddd;font-weight:bold">G473</text>')
text(560, 665, "USB-C free (PA11/PA12):", "bsub", "middle")
text(560, 682, "power, DFU, CDC logs", "bsub", "middle")
# Sabertooth
a('<rect x="940" y="110" width="240" height="260" rx="8" class="box"/>')
text(1060, 132, "Sabertooth 2x32", "title", "middle")
text(1060, 150, "Packet Serial, 5 V BEC (1 A)", "sub", "middle")
# Battery
a('<rect x="1220" y="160" width="95" height="130" rx="6" class="box"/>')
a('<rect x="1252" y="152" width="30" height="8" fill="#333"/>')
text(1267, 215, "Battery", "title", "middle")
text(1267, 235, "12 V", "sub", "middle")


def motor(y, n):
    a(f'<rect x="1080" y="{y}" width="130" height="100" rx="10" fill="#cfd4da" stroke="#333" stroke-width="2"/>')
    a(f'<rect x="1210" y="{y + 15}" width="45" height="70" rx="4" fill="#aab2bb" stroke="#333" stroke-width="2"/>')
    a(f'<rect x="1255" y="{y + 44}" width="16" height="12" fill="#777" stroke="#333"/>')
    text(1145, y + 50, f"Motor {n}", "title", "middle")
    text(1145, y + 70, "E192 12 V", "sub", "middle")
    text(1232, y + 50, "gear", "sub", "middle")


def encoder(y, n):
    a(f'<rect x="940" y="{y}" width="110" height="140" rx="6" fill="#e8f5e9" stroke="#333" stroke-width="2"/>')
    for i, s in enumerate(["B", "5V", "A", "X", "G"]):
        text(950, y + 20 + 25 * i, s)
    text(1008, y + 62, "AMT102-V", "sub", "middle")
    text(1008, y + 80, f"#{n}", "title", "middle")


motor(430, 1)
encoder(410, 1)
motor(620, 2)
encoder(600, 2)

# ---------------------------------------------------------------- pins
jet = [(170, "10 · UART RXD"), (210, "8 · UART TXD"), (250, "6 · GND")]
for y, s in jet:
    text(290, y, s, "pin", "end")
stl = [(440, "1 · VAPP"), (480, "7 · SWDIO"), (520, "9 · SWCLK"), (560, "13 · SWO"),
       (600, "15 · NRST"), (630, "20 · GND")]
for y, s in stl:
    text(290, y, s, "pin", "end")
bl = [(170, "PA9 USART1_TX"), (210, "PA10 USART1_RX"), (250, "GND"), (440, "3V3"),
      (480, "PA13 SWDIO"), (520, "PA14 SWCLK"), (560, "PB3 SWO"), (600, "NRST"), (630, "GND")]
for y, s in bl:
    text(480, y, s, "bpin")
br = [(180, "5V"), (220, "GND"), (270, "PA2 USART2_TX"), (310, "PA15 USART2_RX"),
      (430, "PB7 TIM4_CH2"), (480, "PB6 TIM4_CH1"), (505, "PA8 TIM4_ETR"),
      (620, "PB5 TIM3_CH2"), (670, "PB4 TIM3_CH1"), (695, "PC11 or PB3 (JP1)")]
for y, s in br:
    text(780, y, s, "bpin", "end")
for y, s in [(180, "5V"), (220, "0V"), (270, "S1"), (310, "S2")]:
    text(950, y, s)
for y, s in [(200, "B+"), (250, "B−")]:
    text(1170, y, s, "pin", "end")
for x, s in [(1090, "M1A"), (1120, "M1B"), (1145, "M2A"), (1170, "M2B")]:
    a(f'<text x="{x}" y="358" class="pin" text-anchor="middle" style="font-size:9.5px">{s}</text>')

# ---------------------------------------------------------------- wires
# Power: battery and motor leads (static, thick)
wire("M1220,200 H1180", C["5v"], "thick")
wire("M1220,250 H1180", C["gnd"], "thick")
wire("M1090,370 V430", C["pwr"], "thick")
wire("M1120,370 V430", C["pwr"], "thick")
wire("M1145,370 V405 H1300 V580 H1090 V620", C["pwr"], "thick", 'stroke-linejoin="round"')
wire("M1170,370 V395 H1315 V590 H1120 V620", C["pwr"], "thick", 'stroke-linejoin="round"')

# 5 V rail from the Sabertooth BEC to the board and the encoders
wire("M940,180 H790", C["5v"])
wire("M870,180 V645", C["5v"])
wire("M940,455 H870", C["5v"])
wire("M940,645 H870", C["5v"])
for y in (180, 455, 645):
    junction(870, y, C["5v"])
# GND
wire("M940,220 H790", C["gnd"])
wire("M890,220 V720", C["gnd"])
wire("M940,530 H890", C["gnd"])
wire("M940,720 H890", C["gnd"])
for y in (220, 530, 720):
    junction(890, y, C["gnd"])

# Sabertooth Packet Serial (S1 = MCU TX, S2 = Sabertooth TX)
wire("M790,270 H940", C["sabre"], "flow")
wire("M940,310 H790", C["sabre"], "flow")

# Encoders to timers (5 V signals into FT pins)
for y in (430, 480, 505, 620, 670, 695):
    wire(f"M940,{y} H790", C["enc"], "flow fast")

# Jetson UART
wire("M470,170 H300", C["uart"], "flow")     # PA9 TX -> Jetson RXD
wire("M300,210 H470", C["uart"], "flow")     # Jetson TXD -> PA10 RX
wire("M300,250 H470", C["gnd"])

# ST-LINK
wire("M470,440 H300", C["3v3"])              # target voltage sense
wire("M300,480 H470", C["dbg"], "bidir")     # SWDIO
wire("M300,520 H470", C["dbg"], "flow")      # SWCLK
wire("M470,560 H300", C["dbg"], "flow")      # SWO
wire("M300,600 H470", C["dbg"], "flow")      # NRST
wire("M300,630 H470", C["gnd"])

# terminals
for x, ys in [(300, [170, 210, 250, 440, 480, 520, 560, 600, 630]),
              (470, [170, 210, 250, 440, 480, 520, 560, 600, 630]),
              (790, [180, 220, 270, 310, 430, 480, 505, 620, 670, 695]),
              (940, [180, 220, 270, 310, 430, 455, 480, 505, 530, 620, 645, 670, 695, 720])]:
    for y in ys:
        term(x, y)


# ---------------------------------------------------------------- RC receiver (v1.2)
a('<rect x="480" y="850" width="300" height="120" rx="8" class="box"/>')
text(630, 925, "RC receiver (Eachine TX6)", "title", "middle")
text(630, 945, "PWM, CH1-CH4 S + -, powered from +5V", "sub", "middle")
for i, s in enumerate(["CH1", "CH2", "CH3", "CH4"]):
    text(530 + 40 * i, 870, s, "pin", "middle")
text(690, 870, "+", "pin", "middle")
text(730, 870, "−", "pin", "middle")
a('<rect x="498" y="742" width="184" height="22" rx="4" fill="#0d1f3c" stroke="#c9d6ee"/>')
text(590, 750, "U2 74LVC125A (5 V tol.)", "bsub", "middle")
for i, s in enumerate(["PA3", "PA1", "PA0", "PB2"]):
    text(530 + 40 * i, 778, s, "bpin", "middle")
    wire(f"M{530 + 40 * i},852 V790", C["rc"], "flow")
    term(530 + 40 * i, 852)
    term(530 + 40 * i, 790)
wire("M870,645 V820 H690 V852", C["5v"])
wire("M890,720 V830 H730 V852", C["gnd"])
term(690, 852)
term(730, 852)
text(800, 905, "RC overrides the Jetson:", "sub")
text(800, 922, "takeover switch on CH3", "sub")

# ---------------------------------------------------------------- legend
a('<rect x="40" y="680" width="415" height="147" rx="6" fill="#fafafa" stroke="#bbb"/>')
text(55, 697, "Legend", "title")
leg = [
    (C["5v"], "", "5 V rail (Sabertooth BEC)"),
    (C["gnd"], "", "GND"),
    (C["pwr"], "thick", "Battery / motor power"),
    (C["uart"], "flow", "UART to Jetson (3.3 V)"),
    (C["sabre"], "flow", "Packet Serial (Sabertooth)"),
    (C["enc"], "flow fast", "Encoder A/B/X, 5 V"),
    (C["dbg"], "flow", "SWD / SWO debug"),
    (C["3v3"], "", "3V3 target sense"),
    (C["rc"], "flow", "RC PWM, via 74LVC125A"),
]
for i, (col, cls, label) in enumerate(leg):
    cx = 55 + (i % 2) * 205
    cy = 720 + (i // 2) * 22
    wire(f"M{cx},{cy} H{cx + 34}", col, cls)
    text(cx + 42, cy, label, "sub")

a('<text x="40" y="996" class="sub" style="font-size:12px">5 V inputs reach 5 V tolerant (FT) pins through 330 ohm + 100 pF, no level shifter; encoders and MCU share the 5 V rail (after diode D1). '
  'Sabertooth S1 accepts 3.3 V logic, S2 outputs 3.5 V max.</text>')
a('</svg>')

dst = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "wiring-diagram.svg")
with open(dst, "w") as f:
    f.write("\n".join(out) + "\n")
