# myz-motor-controller: project notes for Claude Code

Handoff from the design session of 2026-12-26. Read this first, then `hardware/motor-sensor-control/README.md`.

## What this is

Walter Lucetti's (Myzhar) personal project for the MyzharBot tracked robot: a board that replaces the Kangaroo x2.
The main design is the **MyzharBot Motor and Sensor Control v2.0**: one board with a bare STM32G474RET6 that

- reads 2x CUI AMT102-V encoders and drives a Sabertooth 2x32 over Packet Serial, with telemetry;
- talks to a Jetson AGX Orin over UART;
- takes an RC receiver (Eachine TX6, 4 PWM channels) with priority over the Jetson;
- reads the bumper: 4x HC-SR04 sonars and 4x VL53L4CD ToF sensors (hole detection);
- has CAN FD, a hardware E-stop, 9 status LEDs.

It merges two earlier designs: the Motor IO Carrier v1.2 (WeAct STM32G473CEU6 module on a carrier) and the
ultrasonic bumper board redesign. **v1.2 was a transition design and will not be built**: the owner goes directly to v2.0. The WeAct module alone, without the carrier, is the firmware test bench.

Status: v2.0 pin map and schematic are done and checked. **PCB layout is not started. Firmware is not written.**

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
| `hardware/motor-sensor-control/` | v2.0: design notes (README), KiCad 7 project (schematic only), schematic PDF |
| `scripts/` | v2.0 scripts (see below) |
| `hardware/carrier-v1.2/` | Archived v1.2 carrier, complete (KiCad, Gerbers, BOM/CPL, STEP, its own generator and wiring diagram). Not built; kept as a reference (its PCB generator is the model for the v2.0 layout) |
| `docs/` | Datasheets, `DATASHEETS.md` (index: what is there, what to download, what each was checked for), `wiring-diagram.svg` (animated, v2.0) |
| `README.md`, `TODO.md` | Root docs, updated to v2.0: hardware, pin map, roadmap by phase, decision log, open questions |

Branch: all v2.0 work is on `hardware-v2-design` (pushed). `main` still holds v1.2 as the main design. No pull request is open.

## Scripts: the design is generated, never edit the KiCad schematic by hand

| Script | Role |
|---|---|
| `scripts/pinmap.py` | MCU pin map, single source of truth for the pins |
| `scripts/design.py` | Parts and nets around the MCU, single source of truth for the netlist |
| `scripts/gen_sch.py` | Generates `hardware/motor-sensor-control/kicad/motor_sensor_control.kicad_sch` (nets connect by label, one block per function) |
| `scripts/verify_pinmap.py` | Checks the pin map against ST's open pin data (`pins64.json`) and the DS12712 tables in `docs/` (needs `pdfplumber`) |
| `scripts/check_netlist.py` | Exports the netlist with `kicad-cli` and compares it with `design.py` |
| `scripts/gen_wiring_diagram.py` | Generates `docs/wiring-diagram.svg`; its pin labels are hand-kept, update them with `pinmap.py` |

After any change, from `scripts/`:

```
python3 gen_sch.py && python3 check_netlist.py && python3 verify_pinmap.py && python3 gen_wiring_diagram.py
kicad-cli sch export pdf -o ../hardware/motor-sensor-control/motor_sensor_control_schematic.pdf \
  ../hardware/motor-sensor-control/kicad/motor_sensor_control.kicad_sch
```

Both checks must print `RESULT: PASS`. Then update `hardware/motor-sensor-control/README.md` to match.
KiCad 7's command line has no ERC: it has never been run on this schematic.

## Decisions taken (and why)

- **MCU**: STM32G474RET6, LQFP64, 512 KB flash (the owner wants flash headroom). G473RET6 is the same but far more expensive on LCSC; G473RCT6 (256 KB) is the pin-compatible fallback. All 52 I/O are used.
- **No USB**. Full debug on a 2.54 mm 1x6 header (3V3, SWCLK, GND, SWDIO, NRST, SWO) for an ST-LINK/V2.
- **RESET and BOOT buttons** on the board; the Jetson does not drive NRST or BOOT0 (owner's choice). ROM bootloader on USART2 (the Jetson port): hold BOOT, press RESET.
- **Power**: from the Sabertooth 5 V output (4.85-5.15 V, 1 A) on J4 pin 1; no separate supply connector. Estimated load 400-450 mA.
- **Main fuse 1.1 A** (owner's reasoning, accepted): it must be rated 16 V or more, because its job is the fault where the Sabertooth 5 V fails towards battery voltage.
- **3.3 V regulator**: LDL1117S33R, SOT-223. Not the AP2112K (too hot in SOT-23-5), not the AMS1117 (needs a tantalum output capacitor).
- **Hardware E-stop**: NC switch in a 5 V loop to Sabertooth A1/A2 (DIP switch 6 OFF enables its emergency stops); PC10 only monitors. Sabertooth connector J4 has 6 pins.
- **Pins**: encoders on TIM4 and TIM3 (frees PB3 for SWO), RC on TIM1, the 4 sonar echoes on one timer (TIM8), triggers in pairs 1/3 and 2/4 from TIM15 one-pulse through SN74LV1T34 buffers, Sabertooth on USART1, Jetson on USART2, ToF on I2C1 (front) and I2C3 (rear) with XSHUT and INT per sensor, CAN FD on FDCAN2 (PB12/PB13) with a TJA1051T/3 and a jumper for the 120 ohm termination.
- **Removed**: LOG UART, AUX connector, the 74LVC125 RC buffer and jumper JP1 of v1.2.
- **LEDs**: 1 blue heartbeat (PC13, open-drain from 5 V), 4 red (sonars), 4 yellow (ToF). All sink current; PC13-PC15 together stay under 3 mA.
- **Encoder supply diode (B5819W)**: required, not optional. The AMT102-V outputs can swing up to their supply, and the Sabertooth 5 V can reach 5.15 V, above the 5.0 V limit of PB4 and PB6.
- **Protection**: fused external 5 V and 3.3 V feeds, 74LVC1G17 in front of the Jetson RX pin, pull-up on Sabertooth S1, pull-downs on the trigger buffers, series resistors on every signal that leaves the board.

Full rationale and the risk table: `hardware/motor-sensor-control/README.md`, section "Safety and protection".

## Open items, in order

1. **Choose the parts marked "verify" in `scripts/design.py`** and check each against its datasheet and JLCPCB's parts library: P-FET, TVS, CAN ESD diode, the three resettable fuses, crystal (and its load capacitors), tactile switches, LEDs, 74LVC1G17 (confirm its pinout on its own datasheet), TJA1051T/3 and several resistor and capacitor LCSC numbers.
2. **Download the datasheets** listed in `docs/DATASHEETS.md` into `docs/` (the design session could not reach the manufacturer sites).
3. **Read AN2606, section "STM32G47xxx/48xxx devices"**: the bootloader pin table was not read.
4. **Run ERC** in the KiCad GUI.
5. **PCB layout** (about 80 x 60 mm, 2 layers, connectors grouped by side), DRC, manufacturing files, JLCPCB quote. The v1.2 generator (`hardware/carrier-v1.2/generator/gen_pcb.py`, `route.py`, `export.py`) is the model. The RC header footprint `Carrier:RC_Header_3x04_P2.54mm` comes from v1.2.
6. **Firmware** (not started): test the features on the WeAct STM32G473CEU6 board **before building v2.0** (`TODO.md`, Phase 1b), then move to the final pin map. Order the v2.0 boards only after those tests.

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
- **LCSC cart**: five custom cables saved for **v1.2**. For v2.0 the Sabertooth cable must become 6-wire, and the E-stop cable now connects the switch between the two J6 pins. Encoder, Jetson and RC cables still fit. Nothing was ordered.
- **myzhar.tech**: the project page (`_projects/myzharbot/myzharbot-motor-control.md` in Myzhar/myzhar.github.io) is updated to v2.0 by PR #177. Its v2.0 links point to the `hardware-v2-design` branch: update them if the branch is merged and deleted.
