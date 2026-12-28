#!/usr/bin/env python3
"""Generate docs/images/power-diagram.svg, the animated power distribution of the MyzharBot robot.

The drawing cycles through the positions of the two switches (PHASES). Three layers per wire: thin grey line = no
voltage, full line = live, moving marks = current. Without animation it shows RUN with the POWER switch ON.

Usage: python3 scripts/gen_power_diagram.py [output.svg]
Every wire carries a text label and its own line style: do not rely on color alone.
"""
import os
import sys

W, H = 1420, 960
BAT, V12, V5, CHG = "#8a4b08", "#0072b2", "#444444", "#7a7a7a"
out = []
a = out.append

# One cycle, in percent: RUN with POWER on, RUN with POWER off, OFF, RECHARGE, OFF
CYCLE = 24                                     # seconds
RUN, POW, CHARGE = [(0, 50)], [(0, 30)], [(62, 90)]
OFF = [(50, 62), (90, 100)]
RUN_NOPOW = [(30, 50)]
PSW_ON, PSW_OFF = [(0, 30), (95, 100)], [(30, 95)]    # position of the POWER switch lever


def steps(name, spans, prop, on, off):
    """CSS class: `on` inside the spans, `off` outside, with quick changes."""
    def val(p):
        return on if any(s <= p < e or (e == 100 and p == 100) for s, e in spans) else off
    edges = sorted({p for s in spans for p in s if 0 < p < 100})
    k = [f"0% {{ {prop}: {val(0)}; }}"]
    for p in edges:
        k += [f"{p}% {{ {prop}: {val(p - 1)}; }}", f"{p + 0.8}% {{ {prop}: {val(p)}; }}"]
    k.append(f"100% {{ {prop}: {val(100)}; }}")
    return (f"  .{name} {{ {prop}: {val(0)}; animation: {name} {CYCLE}s linear infinite; }}\n"
            f"  @keyframes {name} {{ {' '.join(k)} }}\n")


STATES = {"run": RUN, "pow": POW, "nopow": RUN_NOPOW, "off": OFF, "charge": CHARGE, "pon": PSW_ON, "poff": PSW_OFF}

a(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
  'font-family="DejaVu Sans, Helvetica, Arial, sans-serif" role="img" aria-labelledby="t d">')
a('<title id="t">MyzharBot power diagram</title>')
a('<desc id="d">The battery feeds the RUN / OFF / RECHARGE selector. In RUN it feeds, through the 40 A fuse, the Jetson '
  'converter, and through the POWER switch the Sabertooth, which powers the motors and the control board. In RECHARGE '
  'the battery is connected only to the XT60 charging port, through the recharge fuse.</desc>')
a('''<style>
  .box { fill: #f7f7f7; stroke: #333; stroke-width: 2; }
  .panel { fill: #fff8dc; stroke: #333; stroke-width: 2; }
  .title { font-size: 15px; font-weight: bold; fill: #222; }
  .sub { font-size: 12px; fill: #444; }
  .lab { font-size: 12px; font-weight: bold; fill: #222; }
  .state { font-size: 18px; font-weight: bold; fill: #222; }
  .w { fill: none; stroke-linejoin: round; }
  .dead { stroke: #c4c4c4; stroke-width: 1.5; }
  .bat { stroke-width: 6; }
  .mark { stroke-width: 3; stroke: #ffffff; stroke-dasharray: 9 15; }
  .v12 { stroke-width: 4; stroke-dasharray: 16 5; }
  .v5 { stroke-width: 3; stroke-dasharray: 7 5; }
  .chg { stroke-width: 5; stroke-dasharray: 2 5; }
  .usb { fill: none; stroke: #222; stroke-width: 2; stroke-dasharray: 10 4 2 4; }
  .lever { stroke: #222; stroke-width: 5; stroke-linecap: round; }
  .f-mark { animation: f-mark 0.8s linear infinite; }
  .f-v12 { animation: f-v12 0.7s linear infinite; }
  .f-v5 { animation: f-v5 0.5s linear infinite; }
  .r-mark { animation: f-mark 0.8s linear infinite reverse; }
  .r-chg { animation: f-chg 0.4s linear infinite reverse; }
  @keyframes f-mark { to { stroke-dashoffset: -24; } }
  @keyframes f-v12 { to { stroke-dashoffset: -21; } }
  @keyframes f-v5 { to { stroke-dashoffset: -12; } }
  @keyframes f-chg { to { stroke-dashoffset: -7; } }
  .spin { animation: spin 1.5s linear infinite; transform-box: fill-box; transform-origin: center; }
  @keyframes spin { to { transform: rotate(360deg); } }
''')
for n, s in STATES.items():
    a(steps("s-" + n, s, "opacity", 1, 0))
a(steps("d-run", RUN, "opacity", 1, 0.3) + steps("d-pow", POW, "opacity", 1, 0.3)
  + steps("d-charge", CHARGE, "opacity", 1, 0.3))
# Levers: the selector goes RUN, OFF, RECHARGE, OFF, RUN; the POWER switch opens and closes
UP, DOWN = "rotate(-23.2deg)", "rotate(23.2deg)"
a(f'''  .selector {{ transform-origin: 360px 330px; transform: {UP}; animation: selector {CYCLE}s linear infinite; }}
  @keyframes selector {{ 0%, 50% {{ transform: {UP}; }} 51%, 62% {{ transform: rotate(0deg); }}
    63%, 90% {{ transform: {DOWN}; }} 91%, 99% {{ transform: rotate(0deg); }} 100% {{ transform: {UP}; }} }}
  .psw {{ transform-origin: 790px 170px; animation: psw {CYCLE}s linear infinite; }}
  @keyframes psw {{ 0%, 30% {{ transform: rotate(0deg); }} 31%, 95% {{ transform: rotate(-22deg); }}
    96%, 100% {{ transform: rotate(0deg); }} }}
  @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} }}
</style>''')
a(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')


def text(x, y, s, cls="sub", anchor="start"):
    a(f'<text x="{x}" y="{y}" class="{cls}" text-anchor="{anchor}">{s}</text>')


def box(x0, y0, x1, y1, title, lines=(), cls="box"):
    a(f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" rx="8" class="{cls}"/>')
    text((x0 + x1) / 2, y0 + 23, title, "title", "middle")
    for i, s in enumerate(lines):
        text((x0 + x1) / 2, y0 + 43 + 17 * i, s, "sub", "middle")


STYLE = {BAT: "bat", V12: "v12", V5: "v5", CHG: "chg"}


def group(cls):
    a(f'<g class="{cls}">')


def end():
    a('</g>')


def wire(d, color, live="", flow="", back=""):
    """live, flow, back: states with voltage, with current, with current against the path direction."""
    st = STYLE[color]
    a(f'<path d="{d}" class="w dead"/>')
    if color == BAT:
        a(f'<g class="{live}"><path d="{d}" class="w bat" stroke="{color}"/></g>')
        for cls, mark in ((flow, "f-mark"), (back, "r-mark")):
            if cls:
                a(f'<g class="{cls}"><path d="{d}" class="w mark {mark}"/></g>')
    else:
        way = "r" if back else "f"
        a(f'<g class="{live}"><path d="{d}" class="w {st} {way}-{st}" stroke="{color}"/></g>')


def arrow(x, y, color, way="r"):
    p = {"r": f"{x},{y} {x - 13},{y - 8} {x - 13},{y + 8}", "l": f"{x},{y} {x + 13},{y - 8} {x + 13},{y + 8}",
         "d": f"{x},{y} {x - 8},{y - 13} {x + 8},{y - 13}"}[way]
    a(f'<polygon points="{p}" fill="{color}"/>')


def dot(x, y, r=6, fill="#222"):
    a(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="#222" stroke-width="2"/>')


def fuse(x, y, name, value, sub=""):
    a(f'<rect x="{x}" y="{y - 14}" width="80" height="28" rx="4" class="panel"/>')
    a(f'<path d="M{x},{y} H{x + 80}" stroke="#222" stroke-width="1.5"/>')
    text(x + 40, y - 40, name, "lab", "middle")
    text(x + 40, y - 23, value, "lab", "middle")
    if sub:
        text(x + 40, y + 33, sub, "sub", "middle")


text(40, 44, "MyzharBot: power diagram", "title")
out[-1] = out[-1].replace('class="title"', 'style="font-size:22px;font-weight:bold;fill:#222"')
text(40, 68, "Positive wires only: every negative returns to the battery negative. On the power panel: selector, "
     "POWER switch, two fuses, XT60 charging port.")
for cls, s in (("s-pow", "RUN, POWER switch ON"), ("s-nopow", "RUN, POWER switch OFF: only the Jetson is on"),
               ("s-off", "OFF: everything is disconnected"), ("s-charge", "RECHARGE: only the battery and the charger")):
    group(cls)
    text(40, 130, s, "state")
    end()

# ---- battery, selector
wire("M250,330 H332", BAT, "", "s-run", "s-charge")
box(40, 265, 250, 395, "Battery", ["ECO-WORTHY LiFePO4", "12.8 V, 30 Ah, 4 cells", "30 A maximum, with BMS", "10 V to 14.6 V"])
for cls, s in (("s-run", "supplying"), ("s-off", "idle"), ("s-charge", "charging")):
    group(cls)
    text(145, 383, s, "lab", "middle")
    end()
text(262, 318, "+", "title")
text(290, 358, "no fuse", "lab", "middle")
a('<rect x="330" y="225" width="195" height="210" rx="8" class="panel"/>')
text(427, 213, "SELECTOR", "title", "middle")
wire("M328,330 H360", BAT, "", "s-run", "s-charge")
for y, s in ((270, "RUN"), (330, "OFF"), (390, "RECHARGE")):
    dot(500, y, 6, "#fff")
    text(486, y + (-14 if y == 270 else 24 if y == 390 else -10), s, "lab", "end")
a('<path d="M360,330 H501" class="lever selector"/>')
dot(360, 330)

# ---- RUN branch
wire("M506,270 H700", BAT, "s-run", "s-run")
fuse(575, 270, "RUN FUSE", "40 A", "20 A planned")
wire("M700,270 V170 H748", BAT, "s-run", "s-pow")
wire("M700,270 V480 H748", BAT, "s-run", "s-run")
dot(700, 270)
text(712, 262, "Battery power", "lab")
group("s-run")
arrow(760, 170, BAT)
arrow(760, 480, BAT)
end()
a('<rect x="760" y="105" width="130" height="110" rx="8" class="panel"/>')
text(825, 128, "POWER switch", "title", "middle")
wire("M760,170 H790", BAT, "s-run", "s-pow")
wire("M860,170 H948", BAT, "s-pow", "s-pow")
dot(860, 170, 5, "#fff")
a('<path d="M790,170 H860" class="lever psw"/>')
dot(790, 170, 5)
for cls, s in (("s-pon", "ON"), ("s-poff", "OFF")):
    group(cls)
    text(825, 203, s, "lab", "middle")
    end()
wire("M1170,140 H1238", BAT, "s-pow", "s-pow")
wire("M1170,200 H1238", BAT, "s-pow", "s-pow")
wire("M1065,235 V288", V5, "s-pow", "s-pow")
wire("M1170,345 H1238", V5, "s-pow", "s-pow")
group("d-pow")
arrow(960, 170, BAT)
box(960, 105, 1170, 235, "Sabertooth 2x32", ["motor driver", "limit 3 A per motor (planned)", "stops at 11.6 V (planned)", "E-stop opens A1/A2"])
for y, n in ((140, "Motor 1"), (200, "Motor 2")):
    arrow(1250, y, BAT)
    a(f'<rect x="1250" y="{y - 24}" width="130" height="48" rx="8" class="box"/>')
    text(1332, y + 5, n, "title", "middle")
    a(f'<circle cx="1276" cy="{y}" r="13" fill="#fff" stroke="#222" stroke-width="2"/>')
    a(f'<g class="s-pow"><path d="M1263,{y} H1289 M1276,{y - 13} V{y + 13}" stroke="#222" stroke-width="2" class="spin"/></g>')
arrow(1065, 300, V5, "d")
box(960, 300, 1170, 390, "Control board v2.0", ["Motor and Sensor Control", "3.3 V made on the board"])
arrow(1250, 345, V5)
box(1250, 300, 1380, 390, "Sensors", ["encoders, sonars,", "ToF, RC receiver"])
end()
text(1078, 272, "5 V, 1 A max", "lab")

# ---- Jetson branch
wire("M940,480 H1168", V12, "s-run", "s-run")
wire("M1010,480 V543", V12, "s-run", "s-run")
dot(1010, 480)
text(1060, 466, "12 V, 8 A max", "lab", "middle")
group("d-run")
a('<path d="M940,440 H1168" class="usb"/>')
arrow(1180, 440, "#222")
text(1060, 431, "USB data: battery voltage", "lab", "middle")
box(760, 430, 940, 530, "DCDC-USB", ["Jetson converter", "10 A input fuse", "fan above 40 W"])
arrow(1180, 480, V12)
arrow(1010, 555, V12, "d")
box(945, 555, 1075, 598, "Voltmeter")
box(1180, 430, 1380, 530, "Jetson AGX Orin", ["stays on with the", "POWER switch off"])
end()

# ---- RECHARGE branch
wire("M506,390 H545 V670 H760", CHG, "s-charge", "", "s-charge")
wire("M840,670 H895", CHG, "s-charge", "", "s-charge")
wire("M1015,670 H1090", CHG, "s-charge", "", "s-charge")
fuse(760, 670, "RECHARGE FUSE", "15 A")
group("d-charge")
arrow(853, 670, CHG, "l")
arrow(1028, 670, CHG, "l")
box(895, 635, 1015, 705, "XT60E-F", ["charging port,", "female, with cap"], "panel")
box(1090, 615, 1380, 725, "Charger (external)", ["ECO-WORTHY 12 V, 5 A or 10 A", "lithium (LI) mode: 14.6 V", "plugged in only to recharge"])
end()
group("s-charge")
text(558, 580, "Charging current,", "lab")
text(558, 597, "towards the battery", "lab")
end()

# ---- legend
text(40, 485, "Lines", "title")
for i, (c, s) in enumerate(((BAT, "thick solid: battery power"), (V12, "long dashes: regulated 12 V"),
                            (V5, "short dashes: 5 V from the Sabertooth"), (CHG, "dots: recharge path"))):
    y = 512 + 26 * i
    a(f'<path d="M40,{y} H120" class="w {STYLE[c]}" stroke="{c}"/>')
    text(135, y + 4, s)

a('<path d="M40,616 H120" class="w dead"/>')
text(135, 620, "thin line: no voltage")
a('<path d="M40,642 H120" class="usb"/>')
text(135, 646, "dash and dot: USB data, no power")
text(40, 672, "Moving marks: current flows")

# ---- table of states
cols = (40, 210, 380, 760, 960, 1380)
rows = (("Selector", "POWER switch", "Sabertooth, motors, board, sensors", "Jetson", "XT60 port"),
        ("RUN", "ON", "ON", "ON", "Disconnected"),
        ("RUN", "OFF", "OFF", "ON", "Disconnected"),
        ("OFF (middle)", "any", "OFF", "OFF", "Disconnected"),
        ("RECHARGE", "any", "OFF", "OFF", "Connected to the battery"))
for r, row in enumerate(rows):
    y = 765 + 32 * r
    a(f'<rect x="40" y="{y}" width="1340" height="32" fill="{"#e6e6e6" if r == 0 else "#ffffff"}" stroke="#999"/>')
    if r:
        cls = ("s-pow", "s-nopow", "s-off", "s-charge")[r - 1]
        a(f'<g class="{cls}"><rect x="41" y="{y + 1}" width="1338" height="30" fill="#fff1b8" stroke="#222" '
          f'stroke-width="3"/><polygon points="16,{y + 8} 32,{y + 16} 16,{y + 24}" fill="#222"/></g>')
    for c, s in enumerate(row):
        text(cols[c] + 12, y + 21, s, "lab" if r == 0 or s in ("ON", "RUN", "RECHARGE") else "sub")
a('</svg>')

dst = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "docs", "images", "power-diagram.svg")
with open(dst, "w") as f:
    f.write("\n".join(out) + "\n")
