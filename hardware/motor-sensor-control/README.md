# MyzharBot Motor and Sensor Control v2.0 (in design)

The MyzharBot Motor and Sensor Control merges two boards into one:

- the Motor IO Carrier v1.2 (WeAct STM32G473CEU6 module, 2x AMT102-V encoders, Sabertooth 2x32 Packet Serial, RC receiver, E-stop, Jetson UART);
- the ultrasonic bumper board redesign (4x HC-SR04 and 4x VL53L4CD ToF, replacing the STM32F303K8 board), as designed for the STM32G431CBT6.

The WeAct module goes away. The MCU sits directly on the board, without USB, with full debug (SWD, SWO, NRST). One firmware, one UART and one ROS 2 driver towards the Jetson, and a bumper or hole event stops the motors without the Jetson in the loop.

Status: pin map and schematic done, checked against the pin map, the datasheets, KiCad's ERC and JLCPCB's stock; PCB layout done (60 x 60 mm, 4 layers), checked against the schematic and with KiCad's design rule check. On 2027-01-01 the JST XH connectors were replaced with JST GH and PA, which have a latch, and the board was made smaller, placed and routed again; the encoder connectors are 2.54 mm pin headers, for the existing cables. Not built yet. The v1.2 carrier was a transition design and will not be built; it is archived in [../carrier-v1.2](../carrier-v1.2).

## Files

| File | Use |
|---|---|
| `kicad/motor_sensor_control.kicad_pro`, `.kicad_sch` | KiCad 7 project, schematic. The top sheet is the index |
| `kicad/<function>.kicad_sch` | One A4 sheet per function: MCU, MCU support, power, Sabertooth, Jetson, encoders, RC, sonars, ToF, CAN, LEDs |
| `motor_sensor_control_schematic.pdf` | Schematic, 12 A4 pages |
| `kicad/MyzharBot.kicad_sym`, `sym-lib-table` | Project symbol library (TPS26600, missing from KiCad 7) |
| `kicad/MyzharBot.pretty/`, `MyzharBot.3dshapes/`, `fp-lib-table` | Project footprint library: the JST PA headers, missing from KiCad 7. The 3D models are plain boxes of the right size |
| `kicad/motor_sensor_control.kicad_pcb` | The routed board |
| `manufacturing/` | Gerbers and drill files (zip), JLCPCB parts list and placement file (SMD parts), full parts list, STEP model |
| `scripts/pinmap.py` | MCU pin map, single source of truth for the pins |
| `scripts/design.py` | Parts and nets around the MCU, single source of truth for the netlist |
| `scripts/gen_footprints.py` | Draws the JST PA footprints from the JST drawing |
| `scripts/gen_sch.py` | Generates the KiCad schematic from `design.py` |
| `scripts/verify_pinmap.py` | Checks the pin map against ST's open pin data and the DS12712 tables |
| `scripts/check_netlist.py` | Exports the schematic netlist with kicad-cli and compares it with `design.py` |
| `scripts/run_erc.sh` | Runs KiCad's ERC and prints the report |
| `scripts/placement.json`, `gen_pcb.py` | Part positions, and the generator of the board before routing (outline, parts, silkscreen, ground vias) |
| `scripts/route.py`, `RouterStop.java` | `route.py -` imports the routed tracks, adds the ground plane, the pours and the stitching vias. It can also run Freerouting 2.1.0 (not used for the 60 x 60 mm board) |
| `scripts/close_gaps/` | The router of this board: starts from the unrouted board, or closes what another router leaves open |
| `scripts/check_pcb.py` | Checks the board: nets against the schematic, design rules, supply track widths, distance of the critical capacitors |
| `scripts/render_pcb.py`, `export_fab.py` | Board images, manufacturing files |

The scripts live in the repo's top-level [scripts](../../scripts) folder. Regenerate and check, from `scripts/`: `python3 gen_sch.py && python3 check_netlist.py && python3 verify_pinmap.py && ./run_erc.sh`.

## Board preview

60 x 60 mm, 4 layers, all the parts on the front, 17 test points on the back. The small parts of each connector sit together in straight rows, turned the same way. The layout is routed and passes KiCad's design rule check; no board has been built yet. The images come from `scripts/render_pcb.py`.

| Front | Back, rulers in inches (top) and millimetres (bottom) |
| --- | --- |
| ![Front of the v2.0 PCB](motor_sensor_control_front.png) | ![Back of the v2.0 PCB](motor_sensor_control_back.png) |

| Layer | Use |
| --- | --- |
| F.Cu | Parts, short links, signals; ground pour |
| In1.Cu | Ground plane, no tracks. Every surface-mount ground pad has its own via to it |
| In2.Cu | Signals and supplies, mostly top to bottom; ground pour |
| B.Cu | Signals and supplies, mostly left to right; test points; ground pour |

The links that the datasheets want short (crystal, decoupling capacitors, regulator capacitors, eFuse parts) are routed first and locked; `scripts/check_pcb.py` prints their lengths. At U7 the input parts (C36, D14) sit at the IN pins and the output clamp D1 at the OUT pins; its bulk capacitor C13 is about 7 mm further on.

The name of each part is printed inside it, between its pads, for hand assembly and for checks on a bare board; the part covers it once soldered. On the 0603 parts the text is 0.45 to 0.65 mm high, below the usual minimum for silkscreen, so it may print blurred.

M3 screws: heads of 6 mm at most, no washers, because the parts are close to the holes.

## Block diagram

```mermaid
flowchart LR
  PWR[Sabertooth 5 V BEC, J4] --> PROT[Fuse, eFuse with over-voltage cut-off, TVS]
  PROT --> LDO[3.3 V LDO LDL1117]
  PROT --> EXT[Fused sensor feeds<br/>5 V 0.5 A, 3.3 V 0.35 A]
  LDO --> MCU
  XTAL[8 MHz crystal] --> MCU
  DBG[SWD 1x6 2.54 mm<br/>SWDIO SWCLK SWO NRST] --- MCU
  subgraph MCU[STM32G474RET6, LQFP64]
  end
  ENC[2x AMT102-V<br/>TIM4, TIM3 encoder + index] --> MCU
  RC[RC receiver 6 ch<br/>TIM1, TIM5, EXTI] --> MCU
  ESTOP[E-stop switch, NC] -->|5 V enable loop| A12[Sabertooth A1/A2<br/>hardware stop]
  ESTOP -->|monitor| MCU
  MCU <-->|USART1| SAB[Sabertooth 2x32]
  MCU <-->|USART2| JET[Jetson AGX Orin]
  BTN[RESET and BOOT buttons] --> MCU
  MCU <-->|FDCAN2, TJA1051T/3| CAN[CAN bus, solder-on termination]
  MCU -->|TIM15 one-pulse, buffered to 5 V| TRIG[Triggers, pairs 1/3 and 2/4]
  TRIG --> US[4x HC-SR04]
  US -->|echo, TIM8 capture| MCU
  TOF[4x VL53L4CD<br/>I2C1 front, I2C3 rear<br/>XSHUT + INT each] <--> MCU
  MCU --> LED[1 blue heartbeat<br/>4 red sonar, 4 yellow ToF]
```

## MCU choice

512 KB of flash is mandatory, to leave room for firmware growth. These are the 512 KB STM32G4 parts in LQFP64 with the same pinout that JLCPCB lists (prices per unit, 2026-12-27; check them again before ordering):

| Part | RAM | LCSC | JLCPCB 1+ / 10+ | LCSC 1+ / 10+ | JLCPCB stock | Role |
|---|---|---|---|---|---|---|
| **STM32G474RET6** | 128 KB | C521608 | **$12.97 / $11.24** | $13.10 / $11.35 | 3,213 | **Chosen** |
| STM32G491RET6 | 112 KB | C3231005 | $13.39 / $12.83 | $13.47 / $12.91 | 238 | Fallback, only if the G474RET6 is out of stock; needs its own firmware build |
| STM32G473RET6 | 128 KB | C730120 | $24.10 / $23.10 | $24.40 / $23.39 | 109 | Second fallback |
| STM32G474RET3 | 128 KB | C1236669 | $24.65 / $23.86 | $24.89 / $24.10 | 6 | Same as the chosen part, rated to 125 °C |
| STM32G491RET3 | 112 KB | C5270293 | $8.71 / $8.50 | $8.64 / $8.44 | 0 | Out of stock |
| STM32G483RET6 | 128 KB | C730135 | $9.71 / $9.11 | $9.12 / $8.56 | 0 | Out of stock; G473 with AES |
| STM32G473RET3 | 128 KB | C5270351 | $12.75 / $10.90 | $12.85 / $10.98 | 0 | Out of stock |
| STM32G484RET6 | 128 KB | C730139 | $17.66 / $16.22 | $16.69 / $15.33 | 0 | Out of stock; G474 with AES |
| STM32G484RET3 | 128 KB | C5270385 | $18.14 / $17.55 | $17.50 / $16.93 | 0 | Out of stock |

The prices of the parts out of stock are the last listed ones, not an offer. The pin map uses only peripherals that all of these parts have, and ST's pin data gives the same pinout for all of them, so the board does not change. The G491 was also checked against its datasheet (DS13122: 5 V tolerant pins, 3 mA limit on PC13-PC15) and AN2606 (same bootloader UART pins). It lacks HRTIM, TIM5, I2C4, FDCAN3 and two ADCs: keep the firmware off those to preserve the fallback.

## Pin map

All 52 I/O are used. `scripts/pinmap.py` is the source of truth; `scripts/verify_pinmap.py` checks it against ST's open pin data and the DS12712 pin and alternate function tables (result: PASS).

### Motor side

| Function | Pins | Peripheral | 5 V tolerant |
|---|---|---|---|
| Encoder 1 A / B / index | PB6 / PA12 / PA8 | TIM4 CH1 / CH2 / ETR | yes |
| Encoder 2 A / B / index | PB4 / PB5 / PD2 | TIM3 CH1 / CH2 / ETR | yes |
| RC ch 1-4 | PC0 / PA9 / PC2 / PA11 | TIM1 CH1-CH4 | yes |
| RC ch 5 / 6 | PC12 / PC14 | TIM5 CH2 / EXTI14 (no timer on PC14) | yes |
| Sabertooth S1 / S2 | PC4 (TX) / PA10 (RX) | USART1 | RX yes |
| Jetson UART TX / RX | PA2 / PA3 | USART2 | no (3.3 V link) |
| CAN RX / TX | PB12 / PB13 | FDCAN2, to a TJA1051T/3 | n/a |
| E-stop loop monitor | PC10 | EXTI10, high = run, low = STOP | yes |

### Bumper side

| Function | Pins | Peripheral | 5 V tolerant |
|---|---|---|---|
| Sonar echo 1-4 | PC6 / PC7 / PB9 / PC9 | TIM8 CH1-CH4, one timer for all four | yes |
| Sonar trigger, pair 1/3 and pair 2/4 | PB14 / PB15 | TIM15 CH1 / CH2, one-pulse mode | n/a |
| ToF front I2C SCL / SDA | PA15 / PB7 | I2C1 | n/a |
| ToF rear I2C SCL / SDA | PC8 / PC11 | I2C3 | n/a |
| ToF XSHUT 1-4 | PB0 / PB1 / PB2 / PC5 | GPIO out | n/a |
| ToF INT (GPIO1), front pair / rear pair | PB11 / PA0 | EXTI11 / EXTI0, shared open-drain lines | n/a |

ToF 1-2 are the front pair on I2C1, ToF 3-4 the rear pair on I2C3.

### LEDs and system

| Function | Pins | Notes |
|---|---|---|
| Heartbeat, blue | PC13 | Open-drain, LED anode on 5 V (blue Vf is close to 3 V) |
| Sonar LEDs, red 1-4 | PA4 / PA5 / PA6 / PA7 | Active low from 3.3 V |
| ToF LEDs, yellow 1-4 | PC1 / PC3 / PA1 / PC15 | Active low from 3.3 V |
| SWDIO / SWCLK / SWO | PA13 / PA14 / PB3 | SWO is always available: JP1 from v1.2 goes away |
| BOOT0 | PB8 | 10k pull-down; BOOT button (SW2) to 3.3 V through 330 Ω |
| NRST | PG10 | RESET button (SW1) to GND, 100 nF, debug header |
| HSE crystal | PF0 / PF1 | 8 MHz, kept for sonar timing accuracy |
| CAN silent | PB10 | TJA1051T/3 S pin, 10k pull-down: low = normal, high = listen only |

### What changed from v1.2 and from the bumper design

- Encoder 2 moves from TIM2 to TIM3 (PB4, PB5, PD2), which frees PB3 for SWO.
- All 4 RC inputs land on 5 V tolerant pins, so the 74LVC125 buffer is no longer needed.
- The bumper design read the 4 echoes on 4 timers (TIM4, TIM2, TIM3, TIM15), because of the 48-pin package. Here TIM8 reads all 4: each channel has its own capture register and captures both edges, so overlapping pulses are timed independently.
- Triggers stay in pairs (sonars 1/3 and 2/4, the old firmware's alternating pairs), generated in hardware by TIM15 one-pulse mode.
- The AUX connector and the LOG UART are removed; SWO and the Jetson UART cover logging.
- CAN FD added on FDCAN2 (PB12/PB13), which moves the front ToF interrupt to PB11.
- RC channels 5 and 6 added (2027-01-01): the four ToF INT lines became two, one per pair, which frees PC12 and PA1; the ToF 3 LED moves from PC14 to PA1. PC12 and PC14 are FT pins (DS12712), so the two channels use the same input circuit as the others.

## Design rules and caveats

- **Sonar cycle**: the HC-SR04 datasheet asks for a measurement cycle over 60 ms. Fire the two pairs at least 60 ms apart (about 8 Hz per sonar), not 50 ms as the old firmware did.
- **Sonar timing**: TIM8 at 170 MHz with prescaler 169 gives a 1 µs tick. The 16-bit counter wraps every 65.5 ms, longer than the HC-SR04's 38 ms "no echo" pulse, so a 16-bit unsigned subtraction handles the wrap. This also removes the old firmware's 9.86 µs tick (1.4% range error).
- **Trigger buffers**: two SN74LV1T34 (LCSC C100024), powered at 5 V, drive the triggers at 5 V levels from 3.3 V inputs. The HC-SR04 often works with 3.3 V triggers, but nothing guarantees it.
- **Echo inputs**: 5 V echo straight into 5 V tolerant pins, through a 1k series resistor, with a 10k pull-down on the connector side so an unplugged sensor reads low. The bumper design's 4 echo buffers are not needed on these pins.
- **ToF interrupts**: VL53L4CD GPIO1 is an open-drain output; the two sensors of a pair share one line, each through 330 Ω, with two 10k pull-ups to 3.3 V in parallel. The firmware must keep the default active-low polarity, ask both sensors of the pair when the line goes low, and read the line again after clearing: if the other sensor still holds it low there is no new edge. A sensor that holds the line low forever takes the interrupt from its partner too: fall back to polling that pair. Each XSHUT has a 10k pull-up too, so it never floats. The I2C, INT and XSHUT pull-ups go to the fused sensor supply, and the firmware drives XSHUT open-drain: ST requires XSHUT to rise only when the sensor supply is on.
- **I2C**: 2.2k pull-ups to the sensor 3.3 V and 100 Ω series resistors on each bus, because the cables run near the motors; the firmware needs I2C bus recovery (timeout, then 9 clock pulses). The ToF connectors carry fused 3.3 V, so the sensor boards must accept a 3.3 V supply.
- **LEDs**: all sink current. PC13-PC15 must never source current (DS12712: they sit behind a 3 mA power switch), so the whole LED bank is active low. The two LEDs on PC13 and PC15 (blue, yellow 4) sink about 1.5 mA in total in the worst case (3.3k for the blue one, 2.2k for all four yellow ones); the red LEDs run at about 2 mA.
- **No SBUS / iBUS**: RC1 on PC0 can also be LPUART1_RX, so a serial receiver stays possible on RC1 as a firmware option.
- **UCPD dead battery**: a high level on PA9 or PA10 at reset enables the Type-C pull-downs on PB4 and PB6 (encoder A inputs). The firmware must call `HAL_PWREx_DisableUCPDDeadBattery()` first thing in `main()`. The encoders drive push-pull, so this only matters during boot.
- **Firmware update without a probe**: USART2 on PA2/PA3 is one of the system bootloader ports. Hold BOOT, press and release RESET, release BOOT: the ROM bootloader then waits on USART2 and the Jetson reflashes the MCU over the normal UART cable (stm32flash). A firmware command (planned, not implemented yet) can also jump to the ROM bootloader when the Jetson asks, so a working board can be updated without touching it; the buttons cover a broken firmware. This keeps the option bytes at their defaults (nSWBOOT0 = 1, BOOT0 taken from PB8). The ROM bootloader also listens on USART1 (PA9/PA10) and USART3 (PC10/PC11); the Sabertooth only answers requests and the RC PWM on PA9 is not a 0x7F sync byte, so a wrong port lock is unlikely, but the first bring-up should confirm it. In the bootloader PC10 is an output (USART3 TX, AN2606), so the E-stop monitor resistor (R10) must stay at 10k or more: it limits what PC10 can put on an open E-stop loop to about 0.6 V. PB13 (CAN TX) gets a pull-down there, so a 2.2k pull-up (R68) keeps the CAN bus recessive. Known risk: the ROM bootloader also enables USB on PA11/PA12 (RC4 and encoder 1 B here), and ST forum users report that activity on those pins can stop the UART bootloader from answering on G4 parts, with no official fix. If USART2 does not answer, unplug the RC receiver and encoder 1 while flashing, or flash over SWD.
- **Encoder supply**: J2 and J3 get the fused 5 V through a B5819W Schottky (as on v1.2). The diode is required: the AMT10 datasheet gives VDD - 0.8 V as the minimum output high level, so the outputs can swing up to VDD, and the Sabertooth 5 V can reach 5.15 V, above the 5.0 V limit of PB4 and PB6 (FT_c pins). It also blocks back-feed from the cables. Measure the encoder supply at bring-up.
- **CAN**: TJA1051T/3 transceiver, VCC from +5V and VIO from +3V3, so no level shifting; S pin on PB10 with a 10k pull-down (normal mode by default, silent mode from firmware). PESD2CAN ESD protection on CANH/CANL. The 120 Ω termination (R55, 1206, 0.25 W) is in series with R81, a 0603 pad left empty: solder a 0R, or bridge the pads, only on the boards at the two ends of the bus.
  - Any high-speed CAN bus: classic CAN 2.0 and CAN FD, data phase up to 5 Mbit/s, 12 V and 24 V systems. Not supported: low-speed fault-tolerant CAN (ISO 11898-3) and single-wire CAN. The port is not isolated, so equipment with its own supply may need an external isolator.
  - Pin 1 (V+) only joins J7 and J18, for nodes that share a supply through the cable. Nothing on this board uses it or feeds it. Maximum 30 V and 1 A (GH contact: 50 V, 1 A with 26 AWG), with a fuse at whatever feeds the bus. Leave the pin empty if the bus has no supply wire.
  - ODrive S1: the plug order is the same, but the GND pin of its CAN connector is not connected inside, so it needs a separate ground, and its pin 1 is a 12 V input.
- **Power**: the board runs from the Sabertooth 2x32 5 V BEC (4.85 to 5.15 V, 1 A max) on J4 pin 1, as v1.2 did. The input chain is a 1.1 A, 33 V resettable fuse, then a TPS26600 eFuse (U7), then +5V. The 3.3 V regulator is an LDL1117S33R in SOT-223: about 0.3 W is too hot for a SOT-23-5 part, and unlike the AMS1117 (which needs a tantalum output capacitor) its loop is designed for ceramic capacitors.
- **Over-voltage cut-off (U7)**: a fuse and a TVS alone do not protect the board if the BEC fails towards battery voltage. The CAN transceiver and the trigger buffers die at 7 V, a 5 V TVS clamps at about 9 V, and the fuse needs seconds to open. U7 disconnects +5V in about 6 µs instead, and reconnects when the input is back to normal.
  - Trip point: 5.95 V typical, 5.76 to 6.26 V with tolerances (R65 12k, R66 3k, 1%). It reconnects above 5.34 V in the worst case, over the 5.15 V maximum of the BEC, so normal operation never latches it off.
  - U7 also blocks reverse polarity (it replaces the P-FET), limits the current to 1 A with automatic retry (R67), and ramps the output in about 4 ms (C37).
  - D14 (SMAJ33CA) absorbs the cable spike when U7 opens. D1 (SMAJ5.0A) takes what passes in the first microseconds. D15 (4.3 V zener) keeps the OVP pin under its 5 V limit while the input sits at battery voltage.
  - Layout: RTN (net `EF_RTN`, with the exposed pad) is **not** GND. Joining them disables the reverse polarity protection. The exposed pad needs its own copper area for heat.
  - Limits: between about 5.5 V and the trip point the board stays on, and PB4 and PB6 can go above their limit through the encoder supply. The eFuse stands 60 V, but F1 is rated 33 V, and a Sabertooth on a full 8S pack reaches 33.6 V: fine for the robot's 12 V battery, to be reviewed for a higher one.

## Safety and protection

| Risk | Protection |
|---|---|
| MCU or firmware hangs | Hardware E-stop does not need the MCU. Firmware: independent watchdog, and the Sabertooth serial timeout stops the motors when commands stop |
| E-stop pressed, wire broken or unplugged | The 5 V enable loop to Sabertooth A1/A2 opens: both motors off. A 2.2k pull-down keeps the loop low when open; PC10 reports it |
| MCU in reset or in the bootloader | S1 pull-up keeps the Sabertooth line idle; trigger pull-downs keep the sonars quiet; a pull-up on CAN TX keeps the bus recessive; 10k between PC10 and the E-stop loop keeps the bootloader from re-enabling the motors |
| Jetson on, board off | 74LVC1G17 buffer with power-off protection in front of PA3. The AGX Orin header drives its UART through an SN74LVC4T245 buffer (carrier specification SP-10900-001) |
| Shorted sensor, RC, encoder or E-stop cable | Separate fuses on the external 5 V (0.5 A) and 3.3 V (0.35 A). A 3.3 V short leaves the MCU running. A hard 5 V short may still sag the 1 A Sabertooth supply and reset the MCU before the fuse opens, but it also opens the E-stop loop, so the motors stop either way |
| Reverse or faulty 5 V supply | TPS26600 eFuse: over-voltage cut-off at about 6 V, reverse polarity blocking, 1 A limit. The 1.1 A, 33 V fuse is the backup if the eFuse or the input TVS fails short. When +5V goes, the E-stop loop opens and the motors stop |
| Unplugged sonar, RC receiver or Jetson cable | Pull-downs or pull-ups give a defined idle level |
| ESD and noise on cables | Series resistors on every signal that leaves the board except the CAN pair (one per sonar trigger, so a shorted cable does not stop the other sonar of the pair), 100 pF on the 5 V inputs, PESD2CAN on CAN |

Sabertooth settings this relies on: DIP switch 6 OFF (emergency stops enabled: A1 enables M1 and A2 enables M2 while held at 5 V; they are active low with internal pull-downs) and a serial timeout set in DEScribe or with the Packet Serial Set command. The manual describes this under "Serial Mode DIP Switch Settings" (DIP 4 ON = packet serial, DIP 5 = address, DIP 6 = emergency stops), so it applies to Packet Serial; still test it on the bench before relying on it.

Firmware duties: disable the UCPD dead-battery pull-downs first; enable the watchdog and brown-out reset; stop on Jetson command timeout and on invalid or missing RC pulses; keep internal pull-ups off on the 5 V inputs; recover a stuck I2C bus. The bumper and hole stops go through the MCU and the Sabertooth serial link, so they are firmware safety functions, unlike the E-stop.

KiCad's ERC reports 0 errors and 0 warnings on all the sheets (2027-01-01, after the connector change). The KiCad 7 command line has no ERC, so `scripts/run_erc.sh` runs it in the schematic editor on an invisible display. Run it again after any schematic change. The schematic carries PWR_FLAG symbols on the nets fed through passive parts (`FLAG_NETS` in `design.py`).

## Connectors

| Ref | Function | Type | Pins |
|---|---|---|---|
| J2, J3 | Encoders | 2.54 mm 1x5 | B, 5V, A, X, GND (v1.2 pinout, AMT102-V order). Plain pin header for the existing encoder cables (Dupont): no latch and no key |
| J4 | Sabertooth | JST PA 6 | 5V (4.85 to 5.15 V, BEC, powers the board), 0V, S1, S2, A1, A2 |
| J5 | UART to the Jetson | JST GH 3 | GND, TX, RX (v1.2 pinout) |
| J6 | E-stop | JST PA 2 | +5V (fused), LOOP: NC switch in series with the Sabertooth enable |
| J7, J18 | CAN | JST GH 4 | V+ (passed through only), CANH, CANL, GND; in parallel, to daisy-chain the bus. Same order as ODrive and Pixhawk |
| R81 | CAN termination | 0603 pad, not fitted | Soldered = 120 Ω across CANH/CANL (only on the boards at the two ends of the bus) |
| J8 | SWD | 2.54 mm 1x6 | 3V3 (VTref), SWCLK, GND, SWDIO, NRST, SWO, for the ST-LINK/V2 |
| J9 | RC ch 1-6 | 2.54 mm 3x6 | S, +5V, GND per row |
| J10-J13 | Sonars 1-4 | JST GH 5 | not connected, GND, ECHO, TRIG, 5V: pins 2 to 5 are the HC-SR04 pins in reverse, for a cable with no crossed wires |
| J14-J17 | ToF 1-4 | JST GH 6 | 3V3, GND, SCL, SDA, INT, XSHUT: the order of the VL53L4CD module (VIN, GND, SCL, SDA, INT, LPn), for a straight-through cable |
| SW1 | RESET | SMD tactile switch, Omron B3U-1000P | NRST to GND |
| SW2 | BOOT | SMD tactile switch, Omron B3U-1000P | BOOT0 to 3.3 V through 330 Ω |
| TP1-TP17 | Test pads, on the back | | +5V, +3V3, GND, SAB_S1, SAB_S2, JET_TX, JET_RX, CAN_TX, CAN_RX, ESTOP, US_TRIG_A, US_TRIG_B, GND, US1_ECHO to US4_ECHO (in this order; signals on the MCU side; each name is printed beside its pad). The sonar echoes swing to 5 V |

All the JST headers are top entry and have a latch. PA (2.0 mm pitch, 3 A with 22 AWG) is used for the Sabertooth and the E-stop and is soldered by hand; GH (1.25 mm pitch, 1 A with 26 AWG) carries the signal cables and is placed by JLCPCB. No two functions share a JST plug: a CAN plug, which may have 24 V on pin 1, fits only J7 and J18. The sonars have 5 pins for 4 wires for this reason. A CAN plug forced into a sonar header would put its V+ (up to 24 V) on pin 1, which is open, or on pin 2, GND, never on the 5 V feed. Pin 1 is at the marked corner of each header.

The encoder headers J2 and J3 hold the plug by friction only, and it also goes in reversed: match the cable with the names printed beside the pins (pin 1, B, has the square pad), check it with a multimeter the first time, mark the plug, and fix the cable to the frame near the board. A loose encoder plug stops the feedback of that motor, so the firmware must detect an encoder that does not move while its motor is driven.

The silkscreen gives the input range beside J4 (5 V +/-3%, 4.85 to 5.15 V), and the back of the board adds the cut-off voltage and the limits of the CAN V+ pin.

The board runs from the Sabertooth BEC through J4. None of the v1.2 cables with XH plugs fits, and the E-stop wiring changes: the switch now sits between J6 pin 1 and pin 2, not to GND.

## Power budget (estimate)

| Load | Rail | Current |
|---|---|---|
| MCU at 170 MHz | 3.3 V | about 50 mA |
| 4x VL53L4CD while ranging | 3.3 V | about 80-100 mA |
| 9 LEDs at 1-2 mA | 3.3 V / 5 V | about 12 mA |
| 4x HC-SR04 | 5 V | about 60 mA |
| 2x AMT102-V | 5 V | about 12 mA |
| RC receiver | 5 V | about 30-50 mA |
| TJA1051T/3, bus dominant | 5 V | up to about 70 mA |

The 3.3 V rail needs about 200 mA, and the whole board about 400-450 mA from the Sabertooth BEC, within its 1 A. The LDL1117S33R (LCSC C435835, SOT-223) drops about 1.5 V at 200 mA, about 0.3 W, up to a 44 °C rise at the datasheet's 120 °C/W with the worst-case input and load (estimate; copper on the tab lowers it). The input chain leaves about 4.67 V on +5V and 4.58 V on the sensor feed in the worst case, just over the 4.5 V of the HC-SR04: measure it at bring-up.

## Cost estimate (5 boards, 2 of them assembled, JLCPCB, rough)

| Item | Estimate |
|---|---|
| PCB, 4 layers, 60 x 60 mm | about $8-15 |
| SMT setup, stencil, extended part fees (22 extended parts: the four GH connectors are new) | about $72-77 |
| Parts (MCU $13, eFuse $1.5, LDO, 3 buffers, CAN transceiver and ESD, 3 fuses, protection, crystal, passives, LEDs, connectors) | about $22-24 per board |
| Total, before shipping | about $124-142 |

For comparison, the two separate boards (never built) would have cost about $17-18 per bumper board plus the carrier assembly (Quote A, €40.14 for 5) and 5 WeAct modules. Sensors and cables are the same in both cases and are left out. All figures are estimates; a real JLCPCB quote follows the layout.

## Next steps

1. Review the layout, then get a real JLCPCB quote. Confirm the rotation of every part with a pin 1 or a polarity in JLCPCB's placement preview before ordering: U1 to U7, D1 to D15, and the SOT-23-5 parts (U3, U4, U6) above all, because their drawing changes with the part number.
2. Bench test of the over-voltage cut-off before connecting the Sabertooth: raise a bench supply on J4 slowly from 5 V and check that +5V disconnects between 5.76 and 6.26 V.
3. Firmware: test the features on the WeAct STM32G473CEU6 board before building v2.0, then move to the final pin map. See the root [TODO.md](../../TODO.md), Phase 1b.
