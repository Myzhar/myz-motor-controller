# Motor IO Carrier v1.1

Carrier board for the **WeAct STM32G473CEU6 Mini Core Board**: 2x AMT102-V encoders, Sabertooth 2x32 (Packet Serial), Jetson UART, E-stop, AUX, ST-LINK extras.

- Board: 70 x 50 mm, 2 layers, 1.6 mm, 4x M3 NPTH holes (62 x 42 mm pattern, 4 mm from the edges)
- SMD parts: assembled by JLCPCB (all basic parts, top side only)
- Connectors and module sockets: through-hole, hand-soldered

## Files

| File | Use |
|---|---|
| `kicad/carrier.kicad_pro`, `.kicad_sch`, `.kicad_pcb` | KiCad 7 project (opens in KiCad 7, 8 or 9) |
| `carrier_schematic.pdf` | Schematic |
| `manufacturing/carrier_gerbers_jlcpcb.zip` | Gerbers + drill files: upload this to JLCPCB |
| `manufacturing/carrier_bom_jlcpcb.csv` | BOM for JLCPCB assembly (SMD only, LCSC part numbers) |
| `manufacturing/carrier_cpl_jlcpcb.csv` | Placement file for JLCPCB assembly |
| `manufacturing/carrier_bom_full.csv` | Full BOM including the hand-soldered parts |
| `manufacturing/carrier_board.step` | Board outline, holes and pads for Onshape (no component 3D models) |
| `generator/` | Python sources that generated everything (`design.py` is the single source of truth) |

## Pin map

| Function | MCU pin | Peripheral | Carrier |
|---|---|---|---|
| Encoder 1 A / B | PB6 / PB7 | TIM4_CH1 / CH2 (AF2) | J2 pins 3 / 4 |
| Encoder 1 index | PA8 | TIM4_ETR (AF10), hardware index | J2 pin 5 |
| Encoder 2 A / B | PB4 / PB5 | TIM3_CH1 / CH2 (AF2) | J3 pins 3 / 4 |
| Encoder 2 index | PC11 (EXTI11) or PB3 (TIM3_ETR, AF10) | JP1 selects | J3 pin 5 |
| Sabertooth S1 (TX) | PA2 | USART2_TX (AF7) | J4 pin 3 |
| Sabertooth S2 (RX) | PA15 | USART2_RX (AF7) | J4 pin 4 |
| Jetson TX / RX | PA9 / PA10 | USART1 (AF7) | J5 pins 2 / 3 |
| E-stop | PC10 | GPIO/EXTI, 10k pull-up | J6 pin 1 |
| LOG UART TX / RX | PB10 / PB11 | USART3_TX / RX (AF7), **3.3 V only**, 100 ohm series | J9 pins 1 / 2 |
| AUX | PB13 / PB14 (**3.3 V only**), PC4, PB9 (5 V tolerant) | | J7 |
| Debug | PB3 (SWO), NRST | | J8 (SWDIO/SWCLK on the module's own 4-pin header) |

All 5 V inputs (encoders, S2, E-stop) go to 5 V tolerant (FT) pins through 330 ohm + 100 pF.

Connector pinouts (pin 1 = square pad):
- J2/J3 ENC1/ENC2 (JST XH 5): 1 B, 2 +5V, 3 A, 4 X, 5 GND. Same order as the AMT102-V header, so the cable is wired straight through (pin 1 to pin 1)
- J4 SABERTOOTH (XH 4): 1 5V, 2 0V, 3 S1, 4 S2
- J5 JETSON (XH 3): 1 GND, 2 TX (to Jetson pin 10, RX), 3 RX (from Jetson pin 8, TX)
- J6 E-STOP (XH 2): 1 IN, 2 GND. Use a normally-closed switch to GND: open (or unplugged) = STOP
- J7 AUX (2.54 mm 1x6): 3V3, GND, PB13, PB14, PC4, PB9
- J9 LOG (2.54 mm 1x3): 1 TX (board out, to the adapter RX), 2 RX (board in, from the adapter TX), 3 GND. 3.3 V USB-UART adapter only; it is the log output when SWO is off (JP1 on 2-3), and a spare UART otherwise
- J8 DEBUG (2.54 mm 1x3): SWO, NRST, GND
- JP1 (2.54 mm 1x3 + shunt), silkscreen SWO / IDX2:
  - 1-2 **SWO** (default): encoder 2 index on PC11 (EXTI, latched in software), PB3 free for SWO trace
  - 2-3 **IDX2**: encoder 2 index on PB3 (TIM3_ETR, hardware index like encoder 1), no SWO: log through J9 LOG

## Programming and debugging with the ST-LINK/V2

SWDIO (PA13) and SWCLK (PA14) are not on the module's 2x12 rows: they are only on the WeAct module's 4-pin SWD header P3 (silkscreen "SWD"). NRST and SWO come from the carrier header J8 DEBUG. Wire the ST-LINK/V2 20-pin connector (CN3) like this:

| ST-LINK/V2 CN3 pin | ST-LINK signal | Connect to | Board signal | Needed for |
|---|---|---|---|---|
| 1 | VAPP (target voltage sense, input) | WeAct SWD header pin 1 | 3.3V | flashing |
| 7 | TMS_SWDIO | WeAct SWD header pin 2 | SWDIO (PA13) | flashing |
| 9 | TCK_SWCLK | WeAct SWD header pin 3 | SWCLK (PA14) | flashing |
| 4 (or any of 6, 8, 10, 12, 14, 16, 18, 20) | GND | WeAct SWD header pin 4 (or J8 pin 3) | GND | flashing |
| 15 | NRST | Carrier J8 pin 2 (RST) | NRST | connect under reset, recovery |
| 13 | TDO_SWO | Carrier J8 pin 1 (SWO) | PB3 (only with JP1 on 1-2 SWO) | SWO trace (optional) |
| 19 | VDD (3.3 V) | not connected | | |
| 2, 3, 5, 11, 17 | VAPP, TRST, TDI, NC | not connected | | |

- Power the board from the Sabertooth or the module's USB-C: VAPP only senses the target voltage, the ST-LINK/V2 does not power the board.
- Minimum for flashing: CN3 pins 1, 7, 9 and one GND. Add pin 15 so the probe can connect under reset if the firmware reconfigures PA13/PA14 or sleeps.
- With JP1 on 2-3 (IDX2), PB3 is the encoder 2 index: leave CN3 pin 13 unused and log through J9 LOG.

## Ordering at JLCPCB

1. Upload `carrier_gerbers_jlcpcb.zip`: 2 layers, 1.6 mm, any colour, HASL lead-free.
2. Enable PCB Assembly, **Economic**, top side.
3. Upload `carrier_bom_jlcpcb.csv` and `carrier_cpl_jlcpcb.csv`.
4. In the placement preview, check **D1 polarity** (cathode bar toward C1, the +5V side) and **D2 polarity** (power LED: anode "+" toward the PWR label, cathode toward R15). Rotate in the viewer if needed.
5. Accept JLCPCB adding edge rails / tooling holes if they ask.

## Hand-soldered parts

| Qty | Part |
|---|---|
| 2 | 2x12 female header, 2.54 mm, 8.5 mm high (module sockets) |
| 2 | JST B5B-XH-A (encoders) |
| 1 | JST B4B-XH-A (Sabertooth) |
| 1 | JST B3B-XH-A (Jetson) |
| 1 | JST B2B-XH-A (E-stop) |
| 1 | 1x6 pin header 2.54 mm (AUX) |
| 3 | 1x3 pin header 2.54 mm (DEBUG, JP1, LOG) |
| 1 | 2.54 mm jumper shunt |

## Before plugging the module in (important)

On the WeAct board, check with a multimeter that these solder bridges are **open** (no continuity):
- **SB3** (PA9 to PB6) and **SB5** (PA10 to PB4): if closed, the Jetson UART would be shorted to the encoder inputs
- **SB6** (PB6 to CC1) and **SB7** (PB4 to CC2): if closed, the encoder inputs would be tied to the USB-C CC lines

Also:
- Firmware: PB4 and PB6 are UCPD pins with dead-battery pull-downs (about 5.1k) active after reset. Disable them at boot (`HAL_PWREx_DisableUCPDDeadBattery()` in the STM32G4 HAL) before reading the encoders.
- D1 drops about 0.3 to 0.4 V: the encoders and the module see about 4.6 V from the Sabertooth 5 V output, inside the AMT102-V supply range. When the module is powered from its USB-C, the encoders are powered too and nothing flows back into the Sabertooth.
- The E-stop input reads high (STOP) when nothing is connected: plug the switch or a jumper wire to GND to run.
- LOG (USART3, PB10/PB11) and AUX PB13/PB14 are **not** 5 V tolerant: use a 3.3 V USB-UART adapter.

## Design checks done

- Module pin map from WeAct's STM32G474 Core Board V1.0 (QFN48) schematic and board outline (same PCB family as the G473CEU6 Mini, identical silkscreen); 36.28 x 28.14 mm, rows 25.4 mm apart, first column 6.97 mm from the USB edge
- 5 V tolerance and alternate functions from ST DS12288 (STM32G474, same pinout as the G473)
- Schematic netlist vs PCB: all connected pads match
- DRC: 0 errors, 0 unconnected pads (only "library not configured" warnings from the headless build)
- Tracks: 0.3 mm signals, 0.5 mm power, 0.2 mm clearance, 0.6/0.3 mm vias; GND pour both layers

## Changes in v1.1

- Added J9 LOG header (USART3 on PB10/PB11, 100 ohm series R13/R14) for logging when SWO is disabled
- AUX J7 pins 3/4 now PB13/PB14 (USART3 moved to LOG)
- MyzharBot logo on the front silkscreen
- Reference designators for all SMD parts on the front silkscreen
- Pin map table (MCU pin : function) on the back silkscreen, inside the module footprint
- Encoder connectors J2/J3 in the AMT102-V order (B, 5V, A, X, G) for straight-through cables
- Red power LED D2 (KT-0603R, C2286) with R15 1k (C21190) on +5V, labelled PWR: about 2.5 mA, on whenever the board is powered (Sabertooth or USB-C)

## Generator scripts

The board is generated by the Python scripts in `generator/` (KiCad 7 `pcbnew` API, Freerouting 1.9 for routing): `gen_sch.py`, `gen_pcb.py`, `route.py`, `export.py`, `verify.py`, with `design.py` as the single source of truth for parts, nets and placement. `route.py` and `verify.py` contain absolute paths to `freerouting.jar` and to the ST/WeAct reference files: adjust them before running. `make_logo.py` turns `myzharbot-logo.svg` into the silkscreen polygons in `logo_polys.json`.
