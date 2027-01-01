# myz-motor-controller: project notes for Claude Code

Handoff from the design session of 2026-12-26. Read this first, then `hardware/motor-sensor-control/README.md`.

## What this is

Walter Lucetti's (Myzhar) personal project for the MyzharBot tracked robot: a board that replaces the Kangaroo x2.
The main design is the **MyzharBot Motor and Sensor Control v2.0**: one board with a bare STM32G474RET6 that

- reads 2x CUI AMT102-V encoders and drives a Sabertooth 2x32 over Packet Serial, with telemetry;
- talks to a Jetson AGX Orin over UART;
- takes an RC receiver (Eachine TX6, 6 PWM channels) with priority over the Jetson;
- reads the bumper: 4x HC-SR04 sonars and 4x VL53L4CD ToF sensors (hole detection);
- has CAN FD, a hardware E-stop, 9 status LEDs.

It merges two earlier designs: the Motor IO Carrier v1.2 (WeAct STM32G473CEU6 module on a carrier) and the
ultrasonic bumper board redesign. **v1.2 was a transition design and will not be built**: the owner goes directly to v2.0. The WeAct module alone, without the carrier, is the firmware test bench.

Status: v2.0 pin map and schematic are done and checked. The PCB is 60 x 60 mm on 4 layers, routed and checked (2027-01-01). **Firmware is not written.**

## Working rules (the owner's, apply them every time)

- Do not commit or push without explicit permission, each time.
- Never add a Claude/Anthropic co-author line or any similar attribution.
- Branch first when on `main`. Before changing anything, check that the branch has not changed externally.
- Purchases and orders (JLCPCB, LCSC) need explicit permission.
- Be critical in reviews: verify against datasheets, do not jump to conclusions, and say plainly what was not checked.
- Summaries focus on what changed and why. No time estimates.
- The owner prefers English, technical answers, and "," or ";" instead of em dashes.
- CAD: the owner uses Onshape; deliver STEP, not OpenSCAD.

## Repo layout

| Path | Content |
|---|---|
| `hardware/motor-sensor-control/` | v2.0: design notes (README), KiCad 7 project (schematic and PCB), schematic PDF, board images, `manufacturing/` |
| `scripts/` | v2.0 scripts (see below) |
| `hardware/carrier-v1.2/` | Archived v1.2 carrier, complete (KiCad, Gerbers, BOM/CPL, STEP, its own generator and wiring diagram). Not built; kept as a reference (its PCB generator is the model for the v2.0 layout) |
| `docs/` | `datasheets/` (part datasheets), `manuals/` (Sabertooth manuals, ST application notes), `DATASHEETS.md` (index of both: what is there, what to download, what each was checked for), `images/` (`wiring-diagram.svg`, animated, v2.0; `power-diagram.svg`, animated, robot power) |
| `README.md`, `TODO.md` | Root docs, updated to v2.0: hardware, pin map, roadmap by phase, decision log, open questions |

Branch: `main` holds v2.0 (merged from `hardware-v2-design`). Branch from `main` for new work.

## Scripts: the design is generated, never edit the KiCad schematic by hand

| Script | Role |
|---|---|
| `scripts/pinmap.py` | MCU pin map, single source of truth for the pins |
| `scripts/design.py` | Parts and nets around the MCU, single source of truth for the netlist |
| `scripts/gen_footprints.py` | Draws the JST PA footprints (`kicad/MyzharBot.pretty/`), which KiCad 7 does not have |
| `scripts/gen_sch.py` | Generates `hardware/motor-sensor-control/kicad/motor_sensor_control.kicad_sch` and one A4 sheet per function next to it (nets connect by label: global between sheets, local inside one; `group(title, sheet)` in `design.py` picks the sheet) |
| `scripts/verify_pinmap.py` | Checks the pin map against ST's open pin data (`pins64.json`) and the DS12712 tables in `docs/datasheets/` (needs `pdfplumber`) |
| `scripts/run_erc.sh` | Runs KiCad's ERC without a visible window and prints the report |
| `scripts/check_netlist.py` | Exports the netlist with `kicad-cli` and compares it with `design.py` |
| `scripts/placement.json`, `gen_pcb.py` | Part positions; generates the unrouted board in `scripts/build/` (outline, parts, silkscreen, ground vias, locked short tracks of the decoupling capacitors) |
| `scripts/route.py`, `RouterStop.java` | `route.py -` imports `build/board.ses`, then ground plane, pours, stitching vias, clean-up. With a jar it runs Freerouting 2.1.0 first; that path was not run on the 4-layer board |
| `scripts/close_gaps/` | The router used for this board, from the unrouted board to no open connection (usage in its README); needs several seeds |
| `scripts/check_pcb.py` | Board against schematic, DRC, supply widths, capacitor distances. Must print `RESULT: PASS` |
| `scripts/render_pcb.py`, `export_fab.py` | Board images; Gerbers, BOM, CPL, STEP |
| `scripts/gen_wiring_diagram.py` | Generates `docs/images/wiring-diagram.svg`; its pin labels are hand-kept, update them with `pinmap.py` |
| `scripts/gen_power_diagram.py` | Generates `docs/images/power-diagram.svg`, the animated power distribution of the robot (one cycle through the switch positions); hand-kept, update it when the power wiring changes |

After any change, from `scripts/`:

```
python3 gen_sch.py && python3 check_netlist.py && python3 verify_pinmap.py && ./run_erc.sh && python3 gen_wiring_diagram.py
kicad-cli sch export pdf -o ../hardware/motor-sensor-control/motor_sensor_control_schematic.pdf \
  ../hardware/motor-sensor-control/kicad/motor_sensor_control.kicad_sch
```

All the checks must print `RESULT: PASS`. Then update `hardware/motor-sensor-control/README.md` to match.
**ERC: run it yourself after any schematic change, with `./run_erc.sh`; never ask the owner to do it.** KiCad 7's command line has no ERC, so the script drives the schematic editor on an invisible display (Xvfb, xdotool), on copies of the project, and checks itself on a copy with a deliberate fault. It must print `RESULT: PASS`.
`verify_pinmap.py` needs `pdfplumber`. References are stable: give a part added later an explicit free number (`ref=`).

## Decisions taken (and why)

- **MCU**: STM32G474RET6, LQFP64, 512 KB flash (the owner wants flash headroom). Fallback only if it is out of stock: G491RET6 (512 KB flash, 112 KB RAM, same pins; keep the firmware off HRTIM, TIM5, I2C4 and FDCAN3). 512 KB is mandatory (owner's decision): do not propose 256 KB parts. Price table in the v2.0 README. All 52 I/O are used.
- **No USB**. Full debug on a 2.54 mm 1x6 header (3V3, SWCLK, GND, SWDIO, NRST, SWO) for an ST-LINK/V2.
- **RESET and BOOT buttons** on the board; the Jetson does not drive NRST or BOOT0 (owner's choice). ROM bootloader on USART2 (the Jetson port): hold BOOT, press RESET.
- **Power**: from the Sabertooth 5 V output (4.85-5.15 V, 1 A) on J4 pin 1; no separate supply connector. Estimated load 400-450 mA.
- **Main fuse 1.1 A** (owner's reasoning, accepted): it must be rated 16 V or more, because its job is the fault where the Sabertooth 5 V fails towards battery voltage.
- **Over-voltage cut-off**: TPS26600 eFuse (U7) after the fuse, trip at 5.95 V typical (5.76 to 6.26 V), 1 A limit, reverse polarity blocking (it replaced the P-FET Q1). Its RTN net (`EF_RTN`, exposed pad included) must never be joined to GND.
- **E-stop monitor resistor (R10) stays at 10k or more**: PC10 is an output in the ROM bootloader and could re-enable the motors through 1k.
- **3.3 V regulator**: LDL1117S33R, SOT-223. Not the AP2112K (too hot in SOT-23-5), not the AMS1117 (needs a tantalum output capacitor).
- **Hardware E-stop**: NC switch in a 5 V loop to Sabertooth A1/A2 (DIP switch 6 OFF enables its emergency stops); PC10 only monitors. Sabertooth connector J4 has 6 pins.
- **Pins**: encoders on TIM4 and TIM3 (frees PB3 for SWO), RC 1 to 4 on TIM1, RC 5 on PC12 (TIM5), RC 6 on PC14 (EXTI, no timer), the 4 sonar echoes on one timer (TIM8), triggers in pairs 1/3 and 2/4 from TIM15 one-pulse through SN74LV1T34 buffers, Sabertooth on USART1, Jetson on USART2, ToF on I2C1 (front) and I2C3 (rear) with XSHUT per sensor and one shared INT line per pair (front PB11, rear PA0), CAN FD on FDCAN2 (PB12/PB13) with a TJA1051T/3.
- **Connectors**: JST headers with a latch, all top entry. PA (2.0 mm, hand soldered) for Sabertooth 6, E-stop 2; GH (1.25 mm, placed by JLCPCB) for Jetson 3, CAN 4, sonars 5, ToF 6. The encoders (J2, J3) are the exception: 2.54 mm 1x5 pin headers, hand soldered, because the owner reuses the existing Dupont cables (decided 2027-01-01); no latch, no key. No two functions share a JST plug, so a CAN plug with 24 V on pin 1 fits only the CAN connectors. Sonar pin order: not connected, GND, ECHO, TRIG, 5V; keep it, so a CAN plug forced in meets an open pin or GND with its V+, never 5 V. ToF pin order is the sensor module's: 3V3, GND, SCL, SDA, INT, XSHUT.
- **CAN connectors**: V+, CANH, CANL, GND (ODrive and Pixhawk order). V+ (`CAN_V+`) only joins J7 to J18, 30 V and 1 A maximum: never connect it to anything else on the board. Termination: 120 ohm (R55) in series with R81, a 0R pad that is **not fitted** (`fitted=False` in `design.py`).
- **Removed**: LOG UART, AUX connector, the 74LVC125 RC buffer and jumper JP1 of v1.2.
- **Board**: 60 x 60 mm, 4 layers (F signals, In1 whole ground plane, In2 signals, B signals), parts on the front only, MCU at the centre, two rulers on the back (inches on the top edge, mm on the bottom edge). Pads that must be close to each other are listed in `CRITICAL` (`placement_info.py`): routed first and locked. Connector names are "Jx NAME", with the sensor's LED beside the name. 17 test points, on the back. Part references are inside the parts, sized by `gen_pcb.py` to the space between the pads. Moving a part means routing again; a label change does not. Pin names run across the row of pins; the input voltage range is printed beside J4, the electrical limits on the back. **Placement**: each connector has its own block of parts, in straight rows and columns on a 1.5 mm pitch, all turned the same way; keep it so. BOOT and RESET are a pair centred above the MCU, with the heartbeat LED (D5, "HB") above them. The sensor LEDs and their resistors do not move.
- **LEDs**: 1 blue heartbeat (PC13, open-drain from 5 V), 4 red (sonars), 4 yellow (ToF). All sink current; PC13-PC15 together stay under 3 mA.
- **Encoder supply diode (B5819W)**: required, not optional. The AMT102-V outputs can swing up to their supply, and the Sabertooth 5 V can reach 5.15 V, above the 5.0 V limit of PB4 and PB6.
- **Protection**: fused external 5 V and 3.3 V feeds, 74LVC1G17 in front of the Jetson RX pin, pull-up on Sabertooth S1, pull-downs on the trigger buffers, series resistors on every signal that leaves the board.

Full rationale and the risk table: `hardware/motor-sensor-control/README.md`, section "Safety and protection".

## Open items, in order

1. **JLCPCB quote** (5 boards, 2 assembled). Confirm the part rotations in JLCPCB's placement preview: they come from generic tables, not from JLCPCB's footprints. Ordering needs permission.
2. **Firmware** (not started): test the features on the WeAct STM32G473CEU6 board **before building v2.0** (`TODO.md`, Phase 1b), then move to the final pin map. Order the v2.0 boards only after those tests.

## Known risks and bench tests

- **E-stop on A1/A2**: taken from the Sabertooth manual's serial mode DIP switch section; test it in Packet Serial mode before relying on it.
- **ROM bootloader and USB pins**: the bootloader also uses PA11/PA12, here RC4 and encoder 1 B. ST forum users report UART bootloader failures on G4 parts when those pins are active; no confirmed root cause. If USART2 does not answer: unplug the RC receiver and encoder 1, or flash over SWD.
- **5 V sensor fuse**: a hard short may sag the 1 A supply and reset the MCU before the fuse opens. The motors stop anyway, because the E-stop loop loses its 5 V.
- **HC-SR04 supply**: needs 4.5 V; pick low-resistance fuses.

## Firmware rules already fixed by the hardware

- Call `HAL_PWREx_DisableUCPDDeadBattery()` first in `main()` (pull-downs on PB4 and PB6).
- Set the Sabertooth serial timeout; enable the independent watchdog and brown-out reset.
- Stop on Jetson command timeout and on invalid or missing RC pulses.
- Drive the ToF XSHUT pins open-drain; no internal pull-ups on the 5 V inputs; recover a stuck I2C bus.
- Sonars: fire the two pairs at least 60 ms apart; TIM8 prescaler 169 gives a 1 us tick.
- LEDs are active low. CAN S pin (PB10): low = normal, high = silent.
- Planned: a command that jumps to the ROM bootloader, so the Jetson can reflash without the buttons.

## Outside the repo

- **JLCPCB**: project "Motor IO Carrier" and two saved quotes (full assembly, SMD only) are for **v1.2**, which will not be built. Nothing was ordered.
- **Cables**: the owner buys ready-made GH and PA cables on AliExpress (decided 2027-01-01); do not propose custom LCSC cables. The five custom cables in the LCSC cart are for **v1.2** and will not be ordered. What to check in a listing is in `TODO.md`, Phase 0.
- **myzhar.tech**: the project page (`_projects/myzharbot/myzharbot-motor-control.md` in Myzhar/myzhar.github.io) is updated to v2.0 by PR #177. Its v2.0 links point to `main`.
