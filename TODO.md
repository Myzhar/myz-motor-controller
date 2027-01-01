# TODO: MyzharBot Motor and Sensor Control

STM32G474 board that reads two motor encoders, drives a Sabertooth 2x32 over serial, reads the sonar and ToF bumper and talks to a Jetson over UART, as the low-level layer of a ROS 2 `ros2_control` diff-drive base.

The board is v2.0. The Motor IO Carrier v1.2 (WeAct module on a carrier) was a transition design and is not built: it is archived in [hardware/carrier-v1.2](hardware/carrier-v1.2).

## System overview

```
                UART (3.3 V, 921600 or 1 Mbaud)            Packet Serial (TTL, max 115200 baud)
 +-----------+  COBS + CRC16 frames   +----------------------+  S1 (RX) / S2 (TX)  +-------------------+
 |  Jetson   | <--------------------> |  Motor and Sensor    | <----------------> | Sabertooth 2x32   |
 |  ROS 2    |  setpoints / odometry  |  Control v2.0        |  cmds / telemetry  | 2x E192 motors    |
 +-----------+  bumper / status       |  STM32G474RET6       |                    +-------------------+
                                      |  FreeRTOS fw         | --- 5 V enable loop (A1/A2) through the E-stop switch
   RC receiver (4x PWM) ------------> |                      |
   CAN FD bus <---------------------> +----------------------+
                                        ^        ^        ^         ^
                                        | A,B,X  | A,B,X  | trig,   | I2C x2,
                                   AMT102-V #1  #2      echo x4    XSHUT, INT x4
                                   (rear motor shafts)  4x HC-SR04  4x VL53L4CD
```

### Hardware

| Item | Part | Notes |
|---|---|---|
| Board | MyzharBot Motor and Sensor Control v2.0 ([hardware/motor-sensor-control](hardware/motor-sensor-control)) | STM32G474RET6 (LQFP64, 170 MHz, 512 KB flash, 128 KB RAM) on the board, no USB, SWD + SWO header, RESET and BOOT buttons |
| Encoders | 2x CUI/Same Sky AMT102-V | On the rear motor shaft, 2048 PPR, 8192 counts/rev (x4). Supply 3.6 to 5.5 V, 6 mA, CMOS push-pull outputs, 7500 rpm max at 2048 PPR |
| Motors | Micromotors E192.12.18 or E192.12.25 | 12 V brushed, planetary 18.33:1 or 25:1; 218 or 160 rpm no load, 1.65 or 1.75 A at maximum torque (0.6 or 0.9 Nm), typical values, +/- 10 % ([datasheet](docs/datasheets/Micromotors-E192-gearmotor-datasheet.pdf)) |
| Driver | Dimension Engineering Sabertooth 2x32 | Packet Serial (max 115200 baud), telemetry readback, 5 V output 4.85 to 5.15 V / 1 A max (powers the board, about 400 to 450 mA estimated) |
| Battery | [ECO-WORTHY 12 V 30 Ah](https://it.eco-worthy.com/products/batteria-al-litio-ferro-fosfato-lifepo4-12v-30ah) LiFePO4 | 4 cells, 12.8 V nominal, 14.6 V charge cut-off, 10 V discharge cut-off, 30 A maximum discharge, 15 A recommended charge, 25 mohm, M5 terminals, 183 x 83 x 176 mm, 3.2 kg ([datasheet](docs/datasheets/ECO-WORTHY-battery-12V-30Ah-LiFePO4.pdf)) |
| Jetson supply | [Mini-Box DCDC-USB](https://www.mini-box.com/DCDC-USB), set to 12 V | 6 to 34 V in, 8 A at 12 V out, 10 A input fuse, fan needed above 40 W |
| Power panel | RUN / off / RECHARGE selector, POWER switch (motors, Sabertooth and this board), 40 A fuse on the RUN output, 15 A recharge fuse, XT60E-F charging port (female, with cap); voltmeter on the DCDC-USB output | Already on the robot; RUN fuse to be reduced and a battery fuse to be added, see Phase 8 |
| Host | NVIDIA Jetson AGX Orin | 40-pin header UART, 3.3 V logic through an SN74LVC4T245 buffer |
| Debugger | ST-LINK/V2 (original) | SWD + SWO |
| RC radio | Eachine TX6 (2.4 GHz, 6 channels, pistol grip) and its PWM receiver (4 to 14 V) | Manual override: RC commands beat the Jetson setpoints. All 6 channels on J9 |
| Sonars | 4x HC-SR04 | 5 V, trigger at least 10 us, measurement cycle over 60 ms |
| ToF sensors | 4x ST VL53L4CD (modules with a 6-pin header: VIN, GND, SCL, SDA, INT, LPn) | 1 to 1200 mm, up to 100 Hz, one default I2C address: XSHUT per sensor |
| Level shifting | None on the inputs | 5 V signals go to 5 V tolerant (FT) pins through series resistors. Sonar triggers go out through two SN74LV1T34 at 5 V |

### Key numbers

| | E192.12.18 | E192.12.25 |
|---|---|---|
| Counts per output revolution (8192 x ratio, 18.33 or 25) | about 150,160 | 204,800 |
| Max encoder count rate at 12 V (218 or 160 rpm no load at the output, about 4000 rpm at the encoder for both) | about 546 k counts/s | about 546 k counts/s |

---

## Phase 0: Board design and procurement

Done:

- [x] v2.0 pin map for the STM32G474RET6, checked against ST's open pin data and the datasheet (`scripts/verify_pinmap.py`)
- [x] v2.0 part and net list (`scripts/design.py`) and generated KiCad schematic, checked against the pin map (`scripts/check_netlist.py`)
- [x] Design review and datasheet double check: hardware E-stop, fused sensor feeds, LDL1117 regulator, reset-state pull resistors (see the design notes, "Safety and protection")
- [x] Animated wiring diagram for v2.0

Before layout:

- [x] Choose all the parts and check each against its datasheet and JLCPCB's parts library and stock (2026-12-27)
- [x] Download the datasheets listed in [docs/DATASHEETS.md](docs/DATASHEETS.md) into `docs/datasheets/` and `docs/manuals/` (2026-12-27)
- [x] Read AN2606, section "STM32G47xxx/48xxx devices": pin states of the ROM bootloader (2026-12-27, see [docs/DATASHEETS.md](docs/DATASHEETS.md))
- [x] Run ERC in the KiCad editor: 0 errors, 0 warnings (2026-12-27; run it again after any schematic change)

Layout and order:

- [x] First PCB layout, 2 layers, 90 x 90 mm (replaced by the 60 x 60 mm one below), connectors on the edges grouped by side (motor, bumper front, bumper rear), M3 corner holes (2026-12-27, placed and routed again on 2026-12-28)
- [x] Silkscreen: board name and revision, "CERN-OHL-P v2", repository URL, pin map, test point map, rulers
- [x] DRC: no error (2026-12-27); STEP export for Onshape
- [x] Layout, DRC, STEP and JLCPCB files repeated after the connector change below (2027-01-01)
- [x] New placement, 60 x 60 mm, approved by Walter (2027-01-01)
- [x] 60 x 60 mm board routed on 4 layers; DRC, images, STEP and JLCPCB files repeated (2027-01-01)
- [x] Parts moved closer to their pins, as their datasheets ask: eFuse U7 (C36, D14, D1, C13, R65 to R67, C37, D15), LDO (C14, C15), CAN transceiver (C34, C35), Jetson buffer (C20) (2027-01-01)
- [ ] 3D review of the STEP model (after the connector change)
- [x] JLCPCB files: Gerbers, BOM, CPL (`scripts/export_fab.py`)
- [ ] After the connector change: real JLCPCB quote for 5 boards, 2 of them assembled; confirm the part rotations in the placement preview; check the STM32G474RET6 stock at JLCPCB first
- [ ] Order the boards (needs explicit approval), after the firmware tests on the WeAct board (Phase 1b)
- [ ] Order the hand-soldered parts: JST PA headers (1x 6-pin Sabertooth, 1x 2-pin E-stop), pin headers (2x 1x5 encoders, 1x6 SWD, 3x6 RC). The JST GH headers are surface mount: JLCPCB places them on the 2 assembled boards, the other 3 need them by hand
- [ ] Cables: ready-made ones from AliExpress, no custom cables from LCSC (decided 2027-01-01). Needed: Sabertooth (PA, 6 wires: 5V, 0V, S1, S2, A1, A2), E-stop (PA, 2 wires, NC switch between the two pins), 4 sonars (GH 5, free wires at the sonar end, pin 1 not used: cut its wire), Jetson (GH 3), 4 ToF (GH 6), CAN (GH 4), RC. Before buying, check in the listing:
  - the real series: "PH 2.0" is not PA (same pitch, no latch, does not fit), and "1.25 mm" alone is often Molex PicoBlade (MX1.25), not GH. Look for "PA 2.0 with lock" (PAP-0nV-S) and "GH 1.25 with lock" (GHR-0nV-S)
  - wire size: 22 or 24 AWG and short for the Sabertooth supply, because the sensor feed has less than 0.1 V of margin in the worst case; 26 AWG for the GH cables
  - single-ended cables with free wires are the safest. On double-ended ones the pin order can be reversed ("same side" or "opposite side"), and wire colors follow no standard
- [ ] With real GH parts: try the 4-pin CAN plug in the 5-pin (sonar) and 6-pin (ToF) headers, it must not go in
- [ ] When the cables arrive: check every one with a multimeter, pin by pin from pin 1, before it touches the board
- [ ] Encoder cables: reuse the existing ones (Dupont plug, now on the Kangaroo). Check with a multimeter that the plug has all five wires in the J2/J3 order (B, 5V, A, X, G); move the contacts in the housing if not. Mark pin 1 on the plug: it also goes in reversed
- [ ] 4x VL53L4CD modules, 24 x 10 mm, header order VIN, GND, SCL, SDA, INT, LPn (or own satellite boards later), 4x HC-SR04
- [ ] E-stop: 16 mm panel mushroom button, 1NO1NC, 3 terminals (COM, NO, NC). Wire COM to J6 pin 1 (+5V) and NC to J6 pin 2 (LOOP); leave NO empty and insulated. Before buying, check in the listing:
  - latching ("self-locking"): it stays pressed until it is twisted or pulled. A momentary one closes the loop again when released
  - depth behind the panel, terminals included, and diameter of the mushroom head
  - contacts: the loop carries about 2.5 mA at 5 V, so gold-plated contacts are preferred
- [ ] When the button arrives: find COM and NC with a multimeter (closed when released, open when pressed), the terminals may not be marked
- [ ] Prepare a 12 V bench supply with current limit for the first motor tests. Braking sends energy back to the supply: the Sabertooth manual asks for a clamp resistor on P1 or P2 and DIP switch 3 ON. Set switch 3 OFF again for the battery
- [ ] Update ST-LINK/V2 firmware with STM32CubeProgrammer

### Connector change: JST GH and PA instead of XH (decided 2026-12-30, in the design since 2027-01-01)

XH holds by friction only; GH and PA have a latch, needed on a tracked robot. Exception: the encoder headers, see the table.

| Connector | Before | Now | Pinout |
|---|---|---|---|
| J4 Sabertooth | XH 6 | PA 6 | Unchanged |
| J6 E-stop | XH 2 | PA 2 | Unchanged |
| J2, J3 encoders | XH 5 | 2.54 mm 1x5 pin header | Unchanged. Takes the existing Dupont cables; no latch |
| J5 Jetson | XH 3 | GH 3 | Unchanged |
| J10 to J13 sonars | XH 4 | GH 5 | New: 1 not connected, 2 GND, 3 ECHO, 4 TRIG, 5 5V. It was 5V, TRIG, ECHO, GND |
| J14 to J17 ToF | XH 6 | GH 6 | New: 1 3V3 (VIN), 2 GND, 3 SCL, 4 SDA, 5 INT, 6 XSHUT (LPn): same order as the VL53L4CD module, straight-through cable. It was 3V3, GND, SDA, SCL, XSHUT, INT |
| J7, J18 CAN | XH 3 | GH 4 | New: 1 V+, 2 CAN_H, 3 CAN_L, 4 GND (same order as ODrive and Pixhawk) |
| J8 SWD, J9 RC | 2.54 mm headers | No change | Unchanged |
| JP1 CAN termination | 2.54 mm 1x2 header and jumper | R81, 0R 0603 pad, not fitted | In series with the 120 ohm resistor R55, which stays fitted |

No two functions share a JST plug. Above all, a CAN plug fits only J7 and J18: with 12 or 24 V on its pin 1, a sonar connector of the same type would put that voltage on the 5 V sensor feed (sonars, RC, encoders, E-stop loop). The sonars therefore use 5 pins for 4 wires. A CAN plug forced into a sonar header would put its V+ (up to 24 V) on pin 1, which is open, or on pin 2, GND, never on the 5 V feed.

| | JST XH (old) | JST GH | JST PA |
|---|---|---|---|
| Pitch | 2.5 mm | 1.25 mm | 2.0 mm |
| Current per contact | 3 A (22 AWG) | 1 A (26 AWG) | 3 A (22 AWG) |
| Wire | 22 to 30 AWG | 26 to 30 AWG | 22 to 28 AWG |
| Latch | No | Yes | Yes |
| Housing, contact | XHP-n, SXH-001T-P0.6 | GHR-0nV-S, SSHL-002T-P0.2 | PAP-0nV-S, SPHD-001T-P0.5 (22 to 26 AWG) or SPHD-002T-P0.5 (24 to 28 AWG) |
| Wire insulation diameter | | 0.76 to 1.0 mm | 1.0 to 1.5 mm (001T), 0.76 to 1.5 mm (002T) |

Headers (JLCPCB stock on 2027-01-01, check again before ordering):

| Header | Part | LCSC | Stock |
|---|---|---|---|
| GH 3, top entry | BM03B-GHS-TBT | C161691 | 19,425 |
| GH 4, top entry | BM04B-GHS-TBT | C161692 | 32,915 |
| GH 5, top entry | BM05B-GHS-TBT | C189891 | 43,522 |
| GH 6, top entry | BM06B-GHS-TBT | C189892 | 9,742 |
| PA 2 | B02B-PASK-1 | C398555 | 40,584 |
| PA 6 | B06B-PASK-1 | C160281 | 34,767 |

All top entry (decided 2027-01-01): the cables plug in from above, as with XH. GH has the same depth as XH (6.7 mm) and is shorter, so the layout changes less. GH has its latch towards the board edge, PA towards the inside.

Design:

- [x] The GH headers are in JLCPCB's assembly parts library (extended parts, in stock on 2027-01-01). Final confirmation with the quote
- [x] PA footprints drawn from the JST drawing (`scripts/gen_footprints.py`), with the hole for the boss
- [x] `scripts/design.py`: new footprints and part numbers; GH headers become SMD parts placed by JLCPCB; 4-pin CAN connectors
- [x] ToF pin order: swap SDA with SCL and XSHUT with INT in `scripts/design.py`, `PIN_NAMES` in `scripts/gen_pcb.py` and the wiring diagram. The MCU pins do not change
- [x] `scripts/gen_pcb.py`: pin names written across the row of pins, so they fit the 1.25 and 2.0 mm pitch
- [x] `scripts/placement.json`: new connector positions
- [x] Silkscreen: pin 1 and signal names on every connector, "V+" on CAN pin 1, input voltage range (5 V +/-3%, 4.85 to 5.15 V) beside J4; cut-off voltage and CAN V+ limits on the back
- [x] `scripts/check_pcb.py`: add the CAN V+ net to the supply width check
- [x] Placed and routed again; DRC, `check_pcb.py`, `check_netlist.py` and `verify_pinmap.py` pass; STEP and JLCPCB files exported
- [x] ERC after the schematic change: 0 errors, 0 warnings (`scripts/run_erc.sh`)
- [x] Design notes, root README, `docs/DATASHEETS.md`, wiring diagram and `CLAUDE.md` updated
- [ ] Update the project page on myzhar.tech
- [x] GH and PA contacts need their own crimping tools: buy finished cables (see the cable list above)
- [x] Encoder-side Molex contacts (16-02-0086): 22 to 24 AWG only, GH takes 26 AWG at most, so no wire fits both. Solved with pin headers for J2 and J3
- [x] CAN termination: replace JP1 with R81 in `scripts/design.py`, open by default; fit a 0R or bridge the pads with solder to enable it. Mark it as not fitted: it must stay out of the JLCPCB BOM and placement files of `scripts/export_fab.py`, and read "not fitted" in the full parts list
- [x] `scripts/gen_pcb.py`: the JP1 label and the front logo are placed from JP1, move both to R81. Silkscreen: "CAN TERM 120R" and "solder = on". `scripts/gen_wiring_diagram.py`: replace the JP1 text

ToF module, check on a real one before ordering the boards (the seller gives no schematic):

- [x] Supply: the seller rates VIN for 3.3 V or 5 V, so the 3.3 V of J14 to J17 is right; I2C address 0x29 (7-bit), the ST default
- [ ] Ranging at 100 Hz stays stable on the real feed (3.3 V minus the fuse and cable drop)
- [ ] LPn goes to the sensor's XSHUT pin. The name comes from the VL53L5CX (DS13754), where LPn only disables I2C; the VL53L4CD has XSHUT, a real shutdown. Test: change the I2C address, pull LPn low, release it. Back to 0x29 = XSHUT; still at the new address = LPn only, and the firmware cannot reset a stuck sensor
- [ ] An open-drain output with the board's 10k pull-up can drive LPn
- [ ] Read the sensor ID: it must be a VL53L4CD. Four VL53L5CX would take about 380 mA typical (520 mA maximum) while ranging, above the 0.35 A fuse of the 3.3 V sensor feed
- [ ] Pull-ups on the module: two modules share each bus with the board's 2.2k. If the total is too strong for the sensor or a level shifter, raise the board's value
- [ ] INT output: open-drain or driven, and its level with 3.3 V on VIN

CAN, ready for any high-speed CAN bus:

- [x] CAN FD and classic CAN 2.0 both supported by the FDCAN peripheral and the TJA1051T/3 (ISO 11898-2:2016, 12 V and 24 V systems)
- [x] Pin order checked on the [ODrive S1](https://docs.odriverobotics.com/v/latest/hardware/s1-datasheet.html) and [USB-CAN adapter](https://docs.odriverobotics.com/v/latest/hardware/usb-can-datasheet.html#pinout) drawings and in the Pixhawk standard (DS-009). Housing GHR-04V-S
- [x] Pin 1 (V+) only joins J7 and J18, for nodes that share a supply: 5, 12 or 24 V depending on the bus. It connects to nothing else on the board, which neither uses it nor feeds it
- [x] V+ rating to write in the design notes: 30 V and 1 A maximum (GH contact: 50 V, 1 A with 26 AWG), with a fuse at whatever feeds the bus
- [x] Limits to write in the design notes: 5 Mbit/s maximum in the CAN FD data phase; no low-speed fault-tolerant (ISO 11898-3) or single-wire CAN; no isolation, so equipment with its own supply needs an external isolator
- [ ] Other buses need an adapter cable; leave pin 1 empty if the bus has no supply wire
- [ ] ODrive S1: the GND pin of its CAN connector is not connected inside, so it needs a separate ground; its pin 1 is a 12 V input

## Phase 1: Toolchain and RTOS (decided: FreeRTOS)

### FreeRTOS vs Zephyr

| Topic | FreeRTOS (CubeMX + HAL/LL) | Zephyr |
|---|---|---|
| Setup | CubeMX generates clocks, pins, DMA and the RTOS (CMSIS-RTOS2) | West workspace, devicetree, Kconfig |
| Board support | Any STM32 via CubeMX | Needs a board definition for this board |
| Encoder | Timer encoder mode via HAL/LL, full control of index/ETR | STM32 QDEC driver via the sensor API, less low-level control |
| UART + DMA | HAL/LL with idle-line detection, well known | Async UART API with DMA |
| Debug | CubeIDE or VS Code + STM32 extension, SWV/ITM | VS Code + Cortex-Debug / west debug, RTT, SWO possible |
| micro-ROS | Supported (FreeRTOS transport) | Supported (Zephyr module) |
| Footprint / determinism | Smaller, very predictable | Larger, more abstraction |
| Portability to future boards | Tied to ST tooling | Change the board, keep the app |

- [x] **Decide RTOS**: FreeRTOS (2026-12-22, see the decision log)

Setup tasks:

- [ ] Create the project structure (`firmware/`, `ros2/` next to `hardware/`, `scripts/`, `docs/`)
- [ ] STM32CubeMX project for the STM32G474RETx with the pin map of `scripts/pinmap.py`: FreeRTOS middleware (CMSIS-RTOS2 interface), HAL/LL drivers, CMake toolchain output
- [ ] Toolchain: arm-none-eabi-gcc, CMake/Ninja, STM32CubeProgrammer
- [ ] Debug config: ST-LINK, SWO at 170 MHz core clock
- [ ] Add `.clang-format`, CI build (GitHub Actions) for the firmware

## Phase 1b: Firmware tests on the WeAct board (before building v2.0)

The WeAct STM32G473CEU6 module, wired by hand to the real sensors, the Sabertooth and the Jetson. Same core, flash and peripherals as the STM32G474 (which adds the HRTIM, not used here).

- [ ] Bench pin map for the 48-pin package, kept apart from the v2.0 one: PC0, PC1, PC2, PC3, PC5, PC7, PC8, PC9, PC12 and PD2 do not exist there, so RC 1, 3 and 5, sonar echoes 2 and 4, the encoder 2 index, ToF I2C3 SCL, ToF XSHUT 4 and two yellow LEDs must move
- [ ] Check that solder bridges SB3 (PA9-PB6), SB5 (PA10-PB4), SB6 (PB6-CC1) and SB7 (PB4-CC2) are open
- [ ] 5 V signals only on FT pins and through series resistors; encoders powered through a Schottky diode (PB4 and PB6 have a 5.0 V limit)
- [ ] PA11 and PA12 are wired to the module's USB-C: do not use USB while they carry RC 4 and encoder 1 B
- [ ] Encoders, index and speed estimate (Phase 3)
- [ ] Sabertooth Packet Serial, telemetry and serial timeout (Phase 4)
- [ ] Hardware E-stop: NC switch from the Sabertooth 5V to A1 and A2, DIP 6 OFF; the motors must stop in Packet Serial mode
- [ ] Jetson protocol and `ros2_control` interface (Phases 5 and 7)
- [ ] RC capture, arbitration and failsafe (Phase 6b)
- [ ] Sonars and ToF sensors, bumper stop (Phase 6c), with the ToF module checks of Phase 0
- [ ] CAN FD with an external transceiver (Phase 6d, optional)
- [ ] Review the v2.0 schematic with the results, before the new layout if possible and in any case before the order

Only on v2.0: the final pin map, all the functions connected together, the power protections, the E-stop loop on the board, the bootloader buttons.

## Phase 2: Board bring-up (v2.0)

- [ ] Before power: check for shorts on +5V, +3V3 and the two fused sensor feeds; check the regulator orientation
- [ ] Over-voltage cut-off, before connecting the Sabertooth: current-limited bench supply on J4 pins 1 and 2, raise it slowly from 5 V; +5V must disconnect between 5.76 and 6.26 V. Then lower it: +5V must come back before the input falls below 5.34 V
- [ ] Power from the Sabertooth 5 V (or a 5 V bench supply on J4 pins 1 and 2): measure +5V and +3V3 at the test points, and the feeds at the connectors, which have no test point: 5 V sensor feed on J10 pin 5 (at least 4.5 V with all the sensors running), encoder supply on J2 pin 2 (below 5.0 V, the limit of PB4 and PB6), 3.3 V feed on J14 pin 1
- [ ] CAN V+: with 12 V from a current-limited supply on J7 pin 1, J18 pin 1 reads 12 V and nothing reaches +5V or the 5 V sensor feed
- [ ] Wire the ST-LINK/V2 to J8 (table below) and connect
- [ ] Clock tree: 8 MHz HSE crystal, PLL to 170 MHz
- [ ] First line of `main()`: `HAL_PWREx_DisableUCPDDeadBattery()` (pull-downs on PB4 and PB6)
- [ ] Blink the heartbeat LED from an RTOS task (PC13, open-drain, active low); verify timing with the logic analyzer
- [ ] All LEDs: active low; PC13 to PC15 never source current
- [ ] SWO/ITM log output working
- [ ] Enable brown-out reset and the independent watchdog
- [ ] ROM bootloader: hold BOOT, press RESET, flash from the Jetson with `stm32flash` over USART2. Known risk: the bootloader also uses PA11/PA12 (RC4 and encoder 1 B); if it does not answer, unplug the RC receiver and encoder 1, or use SWD
- [ ] Keep internal pull-ups and pull-downs off on every 5 V input (encoders, RC, sonar echoes, Sabertooth S2, E-stop monitor)

### Pin map

The source of truth is [scripts/pinmap.py](scripts/pinmap.py); the tables are in the [README](README.md#pin-map) and in the [design notes](hardware/motor-sensor-control/README.md#pin-map).

### ST-LINK/V2 wiring (J8)

| ST-LINK/V2 CN3 pin | Signal | J8 pin | Board signal |
|---|---|---|---|
| 1 | VAPP (target voltage sense) | 1 | 3V3 |
| 9 | SWCLK | 2 | PA14 |
| 4 (or any even pin 6 to 20) | GND | 3 | GND |
| 7 | SWDIO | 4 | PA13 |
| 15 | NRST | 5 | NRST |
| 13 | SWO | 6 | PB3 |
| 19 | VDD | not connected | |

The ST-LINK/V2 does not power the board: power it from the Sabertooth while flashing.

## Phase 3: Encoder subsystem

- [ ] TIM4 (encoder 1) and TIM3 (encoder 2) in encoder mode x4, input filter around fDTS/8 N=8 (about 380 ns)
- [ ] Software extension of both 16-bit counters to int64 (read at 1 kHz or faster: 16 bits wrap in about 120 ms at 546 k counts/s)
- [ ] Index pulses on TIM4_ETR (PA8) and TIM3_ETR (PD2), both in hardware. Check exactly 8192 counts per motor revolution, flag errors
- [ ] Velocity estimation: fixed-period delta at high speed, M/T method at low speed
- [ ] Unit conversion: counts to wheel rad and rad/s (8192 x gear ratio per output rev). Gear ratio is a parameter (18.33 for E192.12.18, 25 for E192.12.25; both from the motor datasheet; 18 instead of 18.33 is a 1.8 % odometry error), stored in flash and settable from the Jetson
- [ ] Test by hand rotation, then with motors at known speed
- [ ] Verify the AMT102-V index works next to the motor magnets

## Phase 4: Sabertooth 2x32 driver

- [ ] DIP switches: 1, 2, 3 and 6 OFF, 4 and 5 ON (table in the README). With switch 6 ON the E-stop does not work: test the E-stop after any change
- [ ] DEScribe: battery type LiFePO4, 4 cells, minimum cell voltage 2.9 V (11.6 V); check that the Status LED blinks 4 times
- [ ] DEScribe: current limit 3 A per motor to start; raise it in steps if the robot cannot turn on the spot. The stall current is not in the datasheet (estimate: about 5 A per motor): measure it
- [ ] Braking on a full battery: watch the voltage in the telemetry; if it climbs towards 14.6 V, the charge cut-off of the battery, add a clamp resistor on P1 or P2
- [ ] POWER switch opened while the motors turn: the braking energy has no battery to go to. Test at low speed first and watch the Sabertooth supply voltage; if it rises too much, add the clamp resistor on P1 or P2, wired on the Sabertooth side of the switch
- [ ] DEScribe: raise the baud rate to 115200 (default 9600), set the serial timeout (failsafe if the MCU stops sending), leave S2 line sharing disabled
- [ ] Wiring (J4): 5V and 0V power the board; S1 from USART1 TX (PC4); S2 to USART1 RX (PA10); A1 and A2 from the E-stop loop
- [ ] **Bench test the hardware E-stop**: in Packet Serial mode, opening the J6 loop must stop both motors with the MCU held in reset. Tracks off the ground, serial timeout disabled for this test only: otherwise the timeout stops the motors and hides the result. Enable it again and check it after
- [ ] Measure the Sabertooth 5 V under the full board load (budget 1 A, estimate 400 to 450 mA)
- [ ] Implement Packet Serial with CRC: set motor 1/2 speed (full resolution), keep-alive
- [ ] Implement telemetry reads: battery voltage, motor currents, temperature
- [ ] Non-blocking design: TX by DMA, RX by circular DMA + idle line, response timeout
- [ ] Scheduling: commands at fixed rate (e.g. 100 Hz), telemetry interleaved at 10 to 20 Hz
- [ ] Measure command jitter with the logic analyzer

## Phase 5: Jetson link protocol

- [ ] Wiring (J5): USART2 TX (PA2) to Jetson pin 10, RX (PA3, behind the 74LVC1G17) from Jetson pin 8, GND to pin 6
- [ ] Jetson: identify the `/dev/ttyTHS*` device, disable any serial console on it
- [ ] Framing: COBS + CRC16, sequence number, protocol version
- [ ] Messages Jetson to MCU: wheel velocity setpoints, enable/disable, config (PID gains, limits, gear ratio, bumper thresholds)
- [ ] Messages MCU to Jetson: encoder positions (int64), velocities, MCU timestamp, status flags at 100 to 200 Hz
- [ ] Messages MCU to Jetson: sonar ranges, ToF ranges, bumper and hole flags, E-stop state, control source
- [ ] Messages MCU to Jetson: Sabertooth telemetry at lower rate
- [ ] Command "enter bootloader": jump to the ROM bootloader so the Jetson can reflash without the buttons
- [ ] Error counters: CRC errors, dropped frames, timeouts
- [ ] Python test tool on the Jetson (pyserial) to send setpoints and log feedback
- [ ] Choose baud rate (921600 or 1 Mbaud) and validate error rate over the real cable

## Phase 6: Control and safety

- [ ] FreeRTOS task layout and priorities: control loop (highest), Sabertooth comms, Jetson comms, bumper, telemetry/housekeeping; enable stack overflow checks and `configASSERT`
- [ ] Wheel velocity PID on the MCU at fixed rate (start at 200 Hz to 1 kHz), anti-windup, output limits. The Jetson only sends setpoints and gains
- [ ] Acceleration limits / ramps
- [ ] Watchdog: no setpoint from the Jetson within 100 ms, command zero to the Sabertooth
- [ ] State machine: BOOT, IDLE, ENABLED, FAULT; explicit enable from the host
- [ ] Fault handling: encoder errors (motor driven but no counts: the J2 and J3 plugs have no latch; stop, do not let the PID wind up), Sabertooth not responding, overtemperature, low battery, sensor supply lost
- [ ] E-stop monitor (PC10, low = STOP): EXTI forces zero commands and the FAULT state; also poll it in the control loop. The motors are already off through A1/A2: the firmware only has to follow
- [ ] Closing the E-stop again must not restart the motors: A1/A2 enable them at once, so the command must already be zero, and leaving FAULT needs an explicit enable. Test it

## Phase 6b: RC override (Eachine TX6)

- [ ] Bind the TX6 receiver, check its PWM levels and frame rate on the scope
- [ ] Assign the channels: CH1 steering wheel, CH2 throttle trigger, CH3 takeover switch, CH4 to CH6 spare or RC kill switch; channel roles as parameters
- [ ] Pulse capture: TIM1 CH1 to CH4 in input capture on both edges at 1 MHz; a channel is valid with pulses of 800 to 2200 us, the last one less than 100 ms old. CH5: TIM5 CH2 (PC12), same settings. CH6: PC14 has no timer, EXTI14 on both edges with a timestamp from a free-running timer
- [ ] Optional: serial receiver (SBUS with RX inversion, iBUS) on row 1 through LPUART1_RX on PC0
- [ ] Arbitration: RC valid + takeover switch on = RC mode, Jetson setpoints ignored, arcade mix of steering and throttle to the two tracks
- [ ] RC link lost in RC mode = stop (no automatic fallback to the Jetson); takeover off + explicit enable from the Jetson gives control back
- [ ] Optional stick takeover (throttle out of the dead band takes control even with the switch off), off by default
- [ ] Report the control source (JETSON, RC, NONE) and the RC channel values to the Jetson; publish them in ROS 2
- [ ] Set the receiver failsafe to "no pulses" (or takeover on with zero throttle) and test it by switching the transmitter off

## Phase 6c: Bumper (sonars and ToF)

- [ ] Sonar triggers: TIM15 one-pulse, 10 us or longer, pairs 1/3 and 2/4 alternating, at least 60 ms between pairs
- [ ] Sonar echoes: TIM8 CH1 to CH4, both edges, prescaler 169 (1 us tick), 16-bit unsigned subtraction for the wrap; timeout after 38 ms = no echo
- [ ] ToF start-up: all XSHUT low (open-drain outputs), release one sensor at a time and give it its own I2C address
- [ ] Remove the protective film from each ToF sensor: it changes the readings
- [ ] ToF ranging: continuous mode, data-ready interrupts on two shared lines (front PB11, rear PA0): active low, ask both sensors of the pair, read the line again after clearing, poll the pair if it stays low; "no return" counts as a hole
- [ ] I2C robustness: timeouts and bus recovery (9 clock pulses), sensor re-init after a fault
- [ ] Bumper policy on the MCU: obstacle or hole in the direction of travel stops or limits the motors without the Jetson; thresholds as parameters; an explicit override from the Jetson or the RC
- [ ] Red and yellow LEDs follow the sonar and ToF states
- [ ] Port the range conversion and the binary protocol ideas from the old UltrasonicBumperBoard firmware (STM32F303K8), with its tick error fixed and a CRC added
- [ ] Test with glass, mirrors, dark floors and sunlight; tune the thresholds

## Phase 6d: CAN FD (optional)

- [ ] FDCAN2 on PB12/PB13, PB10 low for normal mode; bit timing from the 170 MHz clock. Classic CAN or CAN FD selectable, with both bit rates as parameters (data phase up to 5 Mbit/s): one classic-only node forces the whole bus to classic frames
- [ ] Decide what goes on the bus (no user yet). Termination (R81) closed only on the two end nodes: with two nodes on the bus, this board is always one of them. Power off, the bus must read about 60 ohm between CAN_H and CAN_L

## Phase 7: ROS 2 integration

- [ ] Create a `ros2_control` hardware interface (C++) for the serial protocol
- [ ] Export joint state (position, velocity) and velocity command interfaces for both wheels
- [ ] Configure `diff_drive_controller` (wheel radius, separation, odometry, TF)
- [ ] Publish Sabertooth telemetry (battery, currents, temperature) as diagnostics, with a low battery warning at 12.0 V
- [ ] ROS 2 node for the DCDC-USB: port [ros_dcdc_usb](https://github.com/Myzhar/ros_dcdc_usb) (ROS 1, 2016), which already reads the input and output voltage. It is the backup of the Sabertooth telemetry, and the only battery reading with the POWER switch off
- [ ] Same node, to change in the port: after a failed read it keeps publishing the last voltage as valid and never reconnects. A lost link must be reported as "no reading", and the node must reconnect
- [ ] Same node: thresholds 12.0 V (warning) and 11.4 V (critical) instead of 13.0 V and 12.3 V; udev rule for USB 04d8:d003, so it runs without root
- [ ] Compare the DCDC-USB input voltage with a multimeter near 11.4 V and 12 V (one step is 0.156 V)
- [ ] Battery voltage source: Sabertooth telemetry first, DCDC-USB when it is missing or stale; warn if the two disagree by more than about 0.5 V, or if both are lost (no shutdown on a lost reading alone)
- [ ] Board off is a normal state (POWER switch): the driver reports it, reconnects by itself, sends no old command, and keeps the odometry continuous when the encoder counts restart from zero
- [ ] Clean Jetson shutdown when the battery stays below 11.4 V for several seconds; it must also work with the motors already stopped by the Sabertooth, and with the POWER switch off
- [ ] Publish the sonar and ToF ranges (`sensor_msgs/Range`) and the bumper, hole and E-stop states
- [ ] URDF / xacro for the base, with the sensor frames
- [ ] Test teleop (`teleop_twist_keyboard`) and odometry accuracy
- [ ] Alternative evaluated: micro-ROS on the MCU (only if the protocol approach shows limits)

## Phase 8: Mechanical integration

- [ ] Mount the board with 4x M3 at the corners, with free height above it for the plugs and the cable bend (about 20 to 25 mm, estimate: measure it with a real cable)
- [ ] Import the board STEP in Onshape for the robot frame
- [ ] ToF sensors at the corners, ahead of the tracks, looking down; sonars front and rear
- [ ] Cable routing: encoder, I2C and sonar cables away from motor leads, star ground at the power distribution
- [ ] Jetson supply: DCDC-USB in DUMB mode (ignition wire not used); measure its 12 V output before connecting the Jetson; fan on the converter, needed above 40 W
- [x] Main switch: the middle position of the RUN / RECHARGE selector disconnects everything
- [x] XT60 port: female XT60E-F with a protection cap (its contacts are live from the battery with the selector on RECHARGE)
- [x] Voltmeter on the DCDC-USB output
- [ ] Battery fuse: add 30 A next to the battery positive; today the wire to the selector and the selector have no fuse
- [ ] RUN fuse: replace the 40 A with 20 A. 40 A is above the 30 A battery limit; the estimated worst case is about 16 A (2 x 3 A motor limit, converter at 100 W and 90 % efficiency on 11.4 V). Check it again if the motor current limit is raised
- [ ] Check that the wires from the battery and the two panel switches (DC rating) carry more than the fuse in front of them (30 A for the battery wire and the selector, 20 A for the RUN wires and the POWER switch); if the selector is rated less than 30 A, use a smaller battery fuse, above the RUN fuse
- [x] USB cable from the DCDC-USB to the Jetson, to read the battery voltage
- [x] Battery limits confirmed on its datasheet: 30 A maximum discharge, 10 V cut-off
- [ ] Charger (ECO-WORTHY 12 V, 5 A or 10 A, on the XT60 port): lithium (LI) mode, not a lead-acid one; measure that it stops at 14.6 V; do not charge below 0 °C (the battery has no low temperature protection)
- [ ] Strain relief on all cables, fixed to the frame near the board: a pulled cable can tear the surface-mount GH connectors off, and the encoder plugs have no latch

## Phase 9: Testing and validation

- [ ] Bench test with motors unloaded: direction, sign convention, counts per revolution
- [ ] Step response and PID tuning on the ground, both wheels
- [ ] Long-run test (1 h): no lost frames, no encoder count errors, no I2C faults, stable temperatures (regulator included)
- [ ] Failsafe tests: unplug the Jetson UART, kill the host node, reset the MCU, unplug the Sabertooth link, open the E-stop, switch the transmitter off, unplug a sonar and a ToF sensor, short a sensor supply
- [ ] POWER switch test: turn it off and on with the Jetson running; the motors must stay stopped until a new command arrives, and the ROS 2 driver must reconnect
- [ ] Low battery test, motors unloaded, on a bench supply lowered slowly from 13 V (DIP switch 3 stays OFF): warning, motors stop, Jetson shuts down, in this order. Repeat with the POWER switch off: the Jetson must still shut down
- [ ] Odometry test: straight line and in-place rotation, compare with ground truth

---

## Decision log

| Date | Decision | Reason |
|---|---|---|
| 2026-12-20 | ~~MCU: STM32G473CEU6 (WeAct Mini Core Board)~~ | Superseded on 2026-12-26 by the STM32G474RET6 on the board |
| 2026-12-20 | Power stage: Sabertooth 2x32 over Packet Serial | Existing driver, telemetry readback, serial timeout failsafe |
| 2026-12-20 | Host link: UART to the Jetson, `ros2_control` on the host | Deterministic, light, standard controllers |
| 2026-12-20 | No level shifter: 5 V signals on FT pins, both encoders on 16-bit timers | Fewer parts |
| 2026-12-22 | ~~Custom carrier PCB for the WeAct module (v1.1, then v1.2)~~ | Superseded on 2026-12-26: v1.2 was a transition design and is not built |
| 2026-12-22 | Encoder connectors in the AMT102-V order (B, 5V, A, X, G) | Straight-through cables |
| 2026-12-22 | Motors: support both E192.12.18 and E192.12.25, gear ratio selectable by a parameter | Same firmware for either gearbox |
| 2026-12-22 | ~~Vertical JST-XH connectors~~ | Superseded on 2026-12-30: XH holds by friction, it has no latch |
| 2026-12-22 | Velocity PID on the MCU | Determinism: fixed-rate loop next to the encoders, Jetson sends setpoints only |
| 2026-12-22 | RTOS: FreeRTOS (STM32CubeMX, CMSIS-RTOS2, HAL/LL) | Decided by Walter; full HAL/LL access to the timers (ETR index, input capture), see Phase 1 |
| 2026-12-22 | RC receiver input with priority over the Jetson, for the Eachine TX6 | The Kangaroo x2 can't use RC and serial together (Dimension Engineering support, 2020); manual takeover at any time is a safety need |
| 2026-12-22 | Motor speed for the encoder budget: about 4000 rpm at the encoder (218 rpm no load x 18.33) | Measured on MyzharBot (Dimension Engineering ticket, Feb 2024); with the Kangaroo this capped the AMT102-V at 150 PPR (100 PPR used) |
| 2026-12-26 | One board, one MCU: merge the motor carrier and the ultrasonic bumper board (v2.0, "MyzharBot Motor and Sensor Control") | Bumper stops without the Jetson, one firmware, one UART and one ROS 2 driver, lower total cost |
| 2026-12-26 | MCU: STM32G474RET6, LQFP64, 512 KB flash, on the board; no USB | The 48-pin package lacks pins; flash headroom for firmware development; the G473RET6 costs far more on LCSC |
| 2026-12-26 | Go directly to v2.0, skip building v1.2 | Decided by Walter |
| 2026-12-26 | Test the firmware features on the WeAct STM32G473CEU6 board before building v2.0 | Decided by Walter; a schematic problem found on the bench costs a wire, not a new PCB |
| 2026-12-26 | Pins: encoders on TIM4/TIM3 (indexes on ETR), RC on TIM1, 4 sonar echoes on TIM8, paired triggers on TIM15, Sabertooth on USART1, Jetson on USART2 | Frees PB3 for SWO (no jumper), puts every 5 V input on an FT pin (no RC buffer), keeps the Jetson on a ROM bootloader port |
| 2026-12-26 | RESET and BOOT buttons instead of Jetson-driven NRST and BOOT0 | Decided by Walter; the 3-pin Jetson cable stays |
| 2026-12-26 | Board powered by the Sabertooth 5 V; main fuse 1.1 A rated 16 V or more | Enough for the 400 to 450 mA load; the fuse covers the fault where the 5 V fails towards battery voltage |
| 2026-12-26 | CAN FD with ~~jumper~~ termination added (jumper superseded on 2027-01-01); LOG UART and AUX connector removed | CAN for future nodes; SWO and the Jetson link cover logging |
| 2026-12-26 | Hardware E-stop: NC switch in a 5 V loop to Sabertooth A1/A2, MCU only monitors | A hung MCU must not prevent a stop; the Sabertooth manual provides it in serial mode with DIP 6 OFF |
| 2026-12-26 | Regulator LDL1117S33R (SOT-223) | The AP2112K runs too hot in SOT-23-5; the AMS1117 needs a tantalum output capacitor |
| 2026-12-26 | Fused 5 V and 3.3 V feeds for everything that leaves the board; ToF pull-ups on the fused 3.3 V | A shorted cable should not take the MCU down; XSHUT must not rise before the sensor supply |
| 2026-12-26 | Scripts in a top-level `scripts/` folder; the schematic is generated from `pinmap.py` and `design.py` | Single source of truth, checked automatically |
| 2026-12-27 | Over-voltage cut-off on the 5 V input: TPS26600 eFuse, trip at about 6 V; it replaces the reverse polarity P-FET | Fuse and TVS alone let about 9 V reach 7 V parts for seconds if the Sabertooth 5 V fails towards battery voltage |
| 2026-12-27 | E-stop monitor resistor 1k to 10k; pull-up on CAN TX | In the ROM bootloader PC10 is an output and PB13 has a pull-down (AN2606): neither may act on the E-stop loop or the CAN bus |
| 2026-12-28 | New part placement: one block per connector, in aligned rows; board routed again | The first placement looked random; rows are easier to inspect, solder and debug |
| 2026-12-28 | Low battery in steps: warning at 12.0 V, motors stop at 11.6 V, Jetson shutdown at 11.4 V | The Sabertooth stops only the motors and the Jetson converter, used without the ignition wire (DUMB mode), has no documented cut-off; the BMS would cut all power without warning |
| 2026-12-30 | JST GH for the signal connectors, JST PA for the Sabertooth and the E-stop (sonars moved to PA, then to GH 5-pin, on 2027-01-01) | Both latch. GH is the Pixhawk standard, and ODrive uses it for CAN; PA carries 3 A in 2.0 mm pitch, smaller than Molex Micro-Fit (3.0 mm). A ToF plug no longer fits the Sabertooth connector, nor a Jetson plug the CAN one |
| 2026-12-30 | CAN connectors with 4 pins: supply, CAN_H, CAN_L, GND ~~with a jumper to disable the 5 V~~ | Decided by Walter; same order as ODrive and Pixhawk. Jumper superseded on 2027-01-01 |
| 2027-01-01 | ~~Sonars on JST PA 4-pin instead of GH 4-pin~~ (superseded the same day by GH 5-pin) | A CAN plug must not fit a sonar connector: 12 or 24 V on its pin 1 would reach the 5 V sensor feed and the E-stop loop |
| 2027-01-01 | ToF connectors in the order of the VL53L4CD module: 3V3, GND, SCL, SDA, INT, XSHUT | Decided by Walter; straight-through cables |
| 2027-01-01 | Top entry for all the GH and PA headers | Decided by Walter; same cable direction as XH, smaller layout change, the rulers stay on the edges |
| 2027-01-01 | CAN termination enabled by an unfitted 0R pad (R81) instead of jumper JP1 | Decided by Walter; a jumper cap can fall off with the vibration of the tracks, and the setting rarely changes |
| 2027-01-01 | CAN pin 1 is V+, a pass-through between J7 and J18 only; no 5 V output, no JP2 | The board must connect to any CAN bus, whatever its supply voltage. After a diode the 5 V would be about 4.2 V in the worst case (estimate), too low for a 5 V transceiver |
| 2027-01-01 | Ready-made cables from AliExpress instead of custom cables from LCSC | Decided by Walter; cheaper, and GH and PA plugs exist already crimped |
| 2027-01-01 | E-stop switch: latching mushroom button on the panel, NC contact on J6; the POWER switch is the backup | Decided by Walter. It stops the motors with the battery connected, so the braking energy has somewhere to go, and the board stays on |
| 2027-01-01 | Encoder connectors J2, J3: 2.54 mm pin headers instead of JST GH 5-pin | Decided by Walter; the existing Dupont cables plug in with no splice. Accepted cost: no latch and no key |
| 2027-01-01 | Sonars on JST GH 5-pin, pin 1 open and pin 2 GND | Decided by Walter; placed by JLCPCB, latch, and no other function uses 5 pins. The pin order protects the 5 V feed even if a CAN plug is forced in |
| 2027-01-01 | Board 60 x 60 mm, 4 layers, instead of 90 x 90 mm, 2 layers | Decided by Walter; the GH connectors leave room. Small price difference; the rulers stay only on the back, inches on the top edge and mm on the bottom edge |
| 2027-01-01 | RC receiver with 6 channels, on PC12 (TIM5) and PC14 (EXTI) for the two new ones | Decided by Walter; the TX6 receiver has 6 independent channels |
| 2027-01-01 | ToF interrupts shared: one line for the front pair, one for the rear pair | Frees two pins and keeps the hardware interrupt on all four sensors, as ST recommends; GPIO1 is open-drain |
| 2027-01-01 | RESET and BOOT: Omron B3U-1000P instead of TS5215A | Smaller, they fit side by side above the MCU |
| 2027-01-01 | Test points for the four sonar echoes; all the test points on the back | Asked by Walter; the front has no room |

## Open questions

- [ ] Is the AMT102-V index reliable next to the motor magnets?
- [ ] Packet Serial command and telemetry rate achievable at 115200 baud (the Sabertooth maximum)
- [ ] Does the ROM bootloader answer on USART2 with the RC receiver and encoder 1 connected (PA11/PA12)?
- [ ] Is a resettable fuse enough on the external 5 V, or is a current-limited load switch needed (a hard short may sag the 1 A supply before the fuse opens)?
- [ ] Is a Schmitt buffer needed on the encoder lines, after measuring noise on the real robot?
- [ ] What goes on the CAN bus?
