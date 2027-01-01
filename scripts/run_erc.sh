#!/bin/bash
# KiCad 7 has no ERC on its command line: run it in the schematic editor on an invisible display (Xvfb), driven by xdotool.
#
# usage: ./run_erc.sh        prints the report; ends with RESULT: PASS only if the schematic has no message and the control run has some
# Works on copies of the project. The control copy has one net label renamed: if ERC finds nothing there, the run was not valid.
# The click positions are for KiCad 7.0.11 in a 1600 x 1000 window. If the run fails, its temporary folder stays, with a screenshot of each run.
# Xvfb and xdotool are downloaded with apt-get (no root, nothing installed) if the system does not have them; `import` is ImageMagick.
K="$(cd "$(dirname "$0")/../hardware/motor-sensor-control/kicad" && pwd)"
T=$(mktemp -d); cd "$T" || exit 1
LIB=""
if ! which Xvfb xdotool >/dev/null; then
    apt-get download xvfb xdotool libxdo3 >/dev/null 2>&1 || { echo "cannot download xvfb and xdotool"; exit 1; }
    for d in *.deb; do dpkg -x "$d" root; done
    LIB="$T/root/usr/lib/x86_64-linux-gnu"; PATH="$T/root/usr/bin:$PATH"
fi
N=97; while [ -e /tmp/.X$N-lock ]; do N=$((N + 1)); done
LD_LIBRARY_PATH=$LIB Xvfb :$N -screen 0 1600x1000x24 >/dev/null 2>&1 & XP=$!
trap 'kill $XP 2>/dev/null' EXIT
sleep 2
export DISPLAY=:$N KICAD_CONFIG_HOME="$T/cfg"; unset WAYLAND_DISPLAY
x() { LD_LIBRARY_PATH=$LIB xdotool "$@"; }

erc() {     # folder with the project copy; the report goes to <folder>/r.rpt
    local w c P
    eeschema "$1/motor_sensor_control.kicad_sch" >/dev/null 2>&1 & P=$!
    for _ in $(seq 40); do
        sleep 1
        w=$(x search --onlyvisible --name "Schematic Editor" 2>/dev/null | head -1)
        c=$(x search --onlyvisible --name "Configure" 2>/dev/null | head -1)
        [ -n "$c" ] && { x windowfocus "$c"; x key Return; }        # first start: global symbol library table
        [ -n "$w" ] && [ -z "$c" ] && break
    done
    sleep 3; x windowmove "$w" 0 0 windowsize "$w" 1600 1000; sleep 2
    x mousemove 1038 44 click 1; sleep 3            # ERC button
    x mousemove 1080 681 click 1; sleep 5           # Run ERC
    import -window root "$1/erc.png"
    x mousemove 1078 632 click 1; sleep 2           # Save
    x key ctrl+a; x type "$1/r.rpt"; x key Return; sleep 2
    kill $P; wait $P 2>/dev/null
}

for d in real control; do mkdir "$d"; cp -r "$K"/* "$d/"; done
python3 - control/can.kicad_sch <<'P'
import sys
t = open(sys.argv[1]).read(); j = t.rindex('_label "CAN_TX"')
open(sys.argv[1], "w").write(t[:j] + t[j:].replace('"CAN_TX"', '"ERC_CONTROL"', 1))
P
erc "$T/real"; erc "$T/control"
[ -s real/r.rpt ] || echo "no report: see $T"
cat real/r.rpt
count() { grep -c '^\[' "$1" 2>/dev/null; }
echo "messages: schematic $(count real/r.rpt), control copy $(count control/r.rpt) (must not be 0)"
if [ -s real/r.rpt ] && [ "$(count real/r.rpt)" = 0 ] && [ "$(count control/r.rpt)" -gt 0 ]; then cd /; rm -rf "$T"; echo "RESULT: PASS"; else echo "RESULT: FAIL"; exit 1; fi
