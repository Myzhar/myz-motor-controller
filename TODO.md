# TODO: Dual Motor Encoder Controller

STM32G473 board that reads two motor encoders, drives a Sabertooth 2x32 over serial and talks to a Jetson over UART, as the low-level layer of a ROS 2 `ros2_control` diff-drive base.

## System overview

```
                 UART (3.3 V, 921600 or 1 Mbaud)          Packet Serial (TTL, max 115200 baud)
 +-----------+   COBS + CRC16 frames    +------------------+   S1 (RX) / S2 (TX)   +-------------------+
 |  Jetson   | <----------------------> |  WeAct G473CEU6  | <-------------------> | Sabertooth 2x32   |
 |  ROS 2    |   setpoints / odometry   |  FreeRTOS fw     |   cmds / telemetry    | 2x E192 motors    |
 +-----------+                          +------------------+                       +-------------------+
                                           ^            ^
                                           | A, B, X    | A, B, X (5 V, FT pins via 330 ohm + 100 pF)
                                     AMT102-V #1   AMT102-V #2   (rear motor shafts)
```

### Hardware

| Item | Part | Notes |
|---|---|---|
| MCU board | WeAct STM32G473CEU6 Mini Core Board | 170 MHz, 512 KB flash, 128 KB RAM |
| Encoders | 2x CUI/Same Sky AMT102-V | On the rear motor shaft, 2048 PPR, 8192 counts/rev (x4). Supply 3.6 to 5.5 V (not 3.3 V), 6 mA, CMOS push-pull outputs, 7500 rpm max at 2048 PPR |
| Motors | Micromotors E192.12.18 or E192.12.25 | 12 V brushed, planetary 18:1 or 25:1 |
| Driver | Dimension Engineering Sabertooth 2x32 | Packet Serial (max 115200 baud), telemetry readback, 5 V BEC 4.85 to 5.15 V / 1 A max |
| Host | NVIDIA Jetson | 40-pin header UART, 3.3 V logic |
| Debugger | ST-LINK/V2 (original) | SWD + SWO |
| Carrier board | Motor IO Carrier v1.2, custom 2-layer 68 x 50 mm PCB ([hardware/carrier-v1.2](hardware/carrier-v1.2)) | WeAct module on female headers, JST-XH connectors, 330 ohm + 100 pF on every 5 V input, RC receiver input (4 ch, 74LVC125A buffer), E-stop, LOG UART, power LED, M3 corner holes. SMD assembled by JLCPCB, THT hand-soldered |
| RC radio | Eachine TX6 (2.4 GHz, 6 channels, pistol grip) and its PWM receiver (4 to 14 V) | Manual override: RC commands beat the Jetson setpoints. Receiver CH1-CH4 on carrier J10 |
| Level shifting | None | 5 V signals go to 5 V tolerant (FT) pins through the carrier's series resistors, see Phase 2. Sabertooth S2 outputs 3.5 V max and S1 accepts 3.3 V logic |

### Key numbers

| | E192.12.18 | E192.12.25 |
|---|---|---|
| Counts per output revolution (8192 x ratio, 18.33 or 25) | about 150,160 | 204,800 |
| Max encoder count rate (E192.12.18: 218 rpm no load at the output, about 4000 rpm at the encoder) | about 546 k counts/s | check the E192.12.25 no-load speed |

---

## Phase 0: Procurement and bench setup

- [x] Order WeAct STM32G473CEU6 Mini Core Board (delivery 31 Dec to 11 Jan)
- [x] Design the Motor IO Carrier v1.1 (KiCad 7, [hardware/carrier-v1.2](hardware/carrier-v1.2)): DRC clean, netlist and pin checks pass
- [x] Motor IO Carrier v1.2: RC receiver input J10 (4 PWM channels through a 74LVC125A), board 68 x 50 mm (right side reorganized); DRC clean, netlist and pin checks pass
- [x] MyzharBot Motor and Sensor Control v2.0 ([hardware/motor-sensor-control](hardware/motor-sensor-control)): merge the carrier and the ultrasonic bumper board on a bare STM32G474RET6; pin map verified, schematic generated and checked against the pin map
- [ ] v2.0: verify the LCSC numbers marked "verify" in `design.py`, then PCB layout, DRC, JLCPCB quote
- [ ] Open the project in the KiCad editor, run ERC and DRC there, review the 3D view
- [ ] Order at JLCPCB (quote checked on 2026-12-22: about EUR 14 for 5 boards assembled, plus shipping): upload `carrier_gerbers_jlcpcb.zip`, 1.6 mm FR-4, LeadFree HASL (the quote page defaults to OSP), Economic PCBA top side, `carrier_bom_jlcpcb.csv` + `carrier_cpl_jlcpcb.csv`. v1.2 has 34 SMD parts: all basic except U2 74LVC125A (C6057, extended part fee); re-check the quote with the v1.2 files
  - [ ] In the placement preview, check D1 (cathode toward C1) and D2 (power LED, anode "+" toward the PWR label, cathode toward R15) polarity
- [ ] Order the hand-soldered parts:
  - [ ] 2x 2x12 female headers, 2.54 mm, 8.5 mm high (module sockets)
  - [ ] JST-XH vertical headers: 2x B5B-XH-A (encoders), 1x B4B-XH-A (Sabertooth), 1x B3B-XH-A (Jetson), 1x B2B-XH-A (E-stop)
  - [ ] Pin headers 2.54 mm: 1x 1x6 (AUX), 3x 1x3 (DEBUG, JP1, LOG), 1x 3x4 (RC IN, e.g. Samtec TSW-104-07-G-T C6723878), 1 jumper shunt
  - [ ] 4 female-female servo leads for the RC receiver
  - [ ] JST-XH housings and crimped wires (or pre-crimped XH wires) for every cable
- [ ] Encoder-side mating connectors (AMT102 header, 2.54 mm): 2 x Molex 50-57-9405 housing + Molex 16-02-0086 terminals, or a ready-made AMT cable. Carrier J2/J3 use the AMT102 order (B, 5V, A, X, G), so the cable is wired straight through
- [ ] 3.3 V USB-UART adapter for the LOG header
- [ ] E-stop: normally-closed switch to GND (open or unplugged = STOP)
- [ ] Prepare a 12 V bench supply with current limit for the first motor tests
- [ ] Update ST-LINK/V2 firmware with STM32CubeProgrammer

## Phase 1: Toolchain and RTOS (decided: FreeRTOS)

### FreeRTOS vs Zephyr

| Topic | FreeRTOS (CubeMX + HAL/LL) | Zephyr |
|---|---|---|
| Setup | CubeMX generates clocks, pins, DMA and the RTOS (CMSIS-RTOS2) | West workspace, devicetree, Kconfig |
| Board support | Any STM32 via CubeMX | Needs a board definition or overlay for the G473 Mini board |
| Encoder | Timer encoder mode via HAL/LL, full control of index/ETR | STM32 QDEC driver via the sensor API, less low-level control |
| UART + DMA | HAL/LL with idle-line detection, well known | Async UART API with DMA |
| Debug | CubeIDE or VS Code + STM32 extension, SWV/ITM | VS Code + Cortex-Debug / west debug, RTT, SWO possible |
| micro-ROS | Supported (FreeRTOS transport) | Supported (Zephyr module) |
| Footprint / determinism | Smaller, very predictable | Larger, more abstraction |
| Portability to future boards | Tied to ST tooling | Change the board, keep the app |

Decision criteria (kept for reference):
- Do I need low-level timer features (index, ETR, input capture for M/T speed) that the Zephyr QDEC driver does not expose? If yes, FreeRTOS, or Zephyr with direct LL calls.
- Do I want the same firmware to run on other MCUs later? If yes, Zephyr.
- [x] **Decide RTOS**: FreeRTOS (2026-12-22, see the decision log)

Setup tasks:
- [ ] Create the VS Code project structure (`firmware/`, `ros2/`, `hardware/`, `docs/`)
- [ ] STM32CubeMX project for the G473CEU6: FreeRTOS middleware (CMSIS-RTOS2 interface), HAL/LL drivers, CMake toolchain output
- [ ] Toolchain: arm-none-eabi-gcc, CMake/Ninja, OpenOCD or STM32CubeProgrammer
- [ ] Debug config: Cortex-Debug with ST-LINK, SWO at 170 MHz core clock (or RTT)
- [ ] Add `.clang-format`, CI build (GitHub Actions) for the firmware

## Phase 2: Board bring-up

- [ ] Before plugging the module into the carrier, check with a multimeter that WeAct solder bridges SB3 (PA9-PB6), SB5 (PA10-PB4), SB6 (PB6-CC1) and SB7 (PB4-CC2) are **open**
- [ ] Wire the ST-LINK/V2 (table below): SWD from the module's own 4-pin header, NRST and SWO from carrier J8
- [ ] Clock tree: HSE crystal, PLL to 170 MHz
- [ ] Blink LED from an RTOS task, verify timing with the logic analyzer
- [ ] Debug output working: SWO/ITM with JP1 on 1-2 (SWO), or the J9 LOG UART (USART3) with JP1 on 2-3 (IDX2). USB CDC on the module's USB-C is also possible
- [ ] Reserve debug pins: PA13, PA14 (module SWD header), PB3 (SWO or encoder 2 index, JP1)
- [ ] WeAct on-board LED and KEY: PC6 (LED) and PC13 (KEY), not used by the carrier
- [ ] Keep every 5 V input on an FT pin (no level shifter). Rules from the datasheet (DS12712 Rev 5):
  - On the 48-pin package these pins are TT (3.6 V max) and must never see 5 V: PA0, PA1, PA3, PA4, PA5, PA6, PA7, PB0, PB1, PB2, PB10, PB11, PB12, PB13, PB14, PB15. On the carrier they are only used for 3.3 V signals (LOG, AUX)
  - FT inputs accept up to 5.5 V only while the MCU is powered (limit is min(VDD, VDDA) + 3.6 V, so 3.6 V when VDD = 0): the carrier powers the encoders and the MCU from the same +5V rail
  - Disable internal pull-up/pull-down on every 5 V input (required above VDD + 0.3 V)
  - PB4 and PB6 are FT_c (5.0 V operating limit, 5.5 V absolute max) and carry the encoder A channels. The encoders run from +5V after diode D1 (about 4.5 to 4.9 V), so their outputs stay below 5.0 V, behind 330 ohm. Measure the +5V rail at bring-up
  - PA9/PA10 (Jetson UART) are UCPD dead-battery pins: a high level on them enables a 5.1 kOhm pull-down on PB6/PB4. Disable it at boot (`HAL_PWREx_DisableUCPDDeadBattery()`)
  - AMT102-V outputs are CMOS push-pull (high at least VDD - 0.8 V, low at most 0.4 V, 2 mA): no pull-up needed, checked in the datasheet

### Pin map (Motor IO Carrier v1.2)

| Function | Peripheral | Pins | Carrier connector | 5 V? |
|---|---|---|---|---|
| Encoder 1 | TIM4 encoder mode (16-bit + software extension) | PB6 CH1 (A), PB7 CH2 (B), PA8 ETR (X, hardware index) | J2 ENC1 | Yes, FT (PB6 FT_c) |
| Encoder 2 | TIM3 encoder mode (16-bit + software extension) | PB4 CH1 (A), PB5 CH2 (B); X on PC11 (EXTI) or PB3 (TIM3_ETR), selected by JP1 | J3 ENC2 | Yes, FT (PB4 FT_c) |
| Sabertooth | USART2 | PA2 TX to S1 (100 ohm), PA15 RX from S2 (330 ohm + 100 pF) | J4 SABERTOOTH | S2 3.5 V max |
| Jetson link | USART1 | PA9 TX, PA10 RX (100 ohm each) | J5 JETSON | No, 3.3 V |
| E-stop | GPIO/EXTI | PC10, 10k pull-up, 330 ohm + 100 pF | J6 E-STOP | NC switch to GND |
| LOG / spare UART | USART3 | PB10 TX, PB11 RX (100 ohm each) | J9 LOG | No, 3.3 V only (TT) |
| AUX | GPIO | PB13, PB14 (3.3 V only), PC4, PB9 (FT) | J7 AUX | PC4/PB9 only |
| RC receiver | TIM2 capture (+ LPUART1_RX), TIM5 capture | PA3 RC1 (TIM2_CH4 or LPUART1_RX), PA1 RC2 (TIM2_CH2), PA0 RC3 (TIM2_CH1), PB2 RC4 (TIM5_CH1) | J10 RC IN (S + - per row) | Via U2 74LVC125A, 5 V tolerant |
| Debug | SWD + SWO | PA13, PA14 (module SWD header), NRST and PB3 SWO (J8) | J8 DEBUG | No |
| Power LED | | D2 + R15 on +5V | | |

Connector pinouts (pin 1 = square pad):
- J2/J3 ENC1/ENC2 (JST-XH 5): B, 5V, A, X, G (same order as the AMT102-V header)
- J4 SABERTOOTH (XH 4): 5V, 0V, S1, S2. J5 JETSON (XH 3): GND, TX (to Jetson pin 10), RX (from Jetson pin 8)
- J6 E-STOP (XH 2): IN, GND. J7 AUX (1x6): 3V3, GND, PB13, PB14, PC4, PB9
- J8 DEBUG (1x3): SWO, NRST, GND. J9 LOG (1x3): TX, RX, GND
- JP1 (1x3 + shunt): 1-2 **SWO** = encoder 2 index on PC11, SWO available; 2-3 **IDX2** = encoder 2 index on PB3 (TIM3_ETR), no SWO

### ST-LINK/V2 wiring

| ST-LINK/V2 CN3 pin | Signal | Connect to | Board signal |
|---|---|---|---|
| 1 | VAPP (target voltage sense) | WeAct SWD header pin 1 | 3.3V |
| 7 | SWDIO | WeAct SWD header pin 2 | PA13 |
| 9 | SWCLK | WeAct SWD header pin 3 | PA14 |
| 4 (or any even pin 6 to 20) | GND | WeAct SWD header pin 4 or J8 pin 3 | GND |
| 15 | NRST | Carrier J8 pin 2 | NRST |
| 13 | SWO | Carrier J8 pin 1 (JP1 on 1-2) | PB3 |
| 19 | VDD | not connected | |

The ST-LINK/V2 does not power the board: power it from the Sabertooth or the module's USB-C while flashing.

## Phase 3: Encoder subsystem

- [ ] Configure timers in encoder mode x4, input filter around fDTS/8 N=8 (about 380 ns)
- [ ] Software extension of both 16-bit counters to int64 (read at 1 kHz or faster: 16 bits wrap in about 120 ms at 546 k counts/s)
- [ ] Index pulse: encoder 1 on TIM4_ETR (hardware); encoder 2 on PC11 EXTI (JP1 SWO, latch the count in the ISR) or TIM3_ETR (JP1 IDX2). Check exactly 8192 counts per motor revolution, flag errors
- [ ] Velocity estimation: fixed-period delta at high speed, M/T method (input capture) at low speed
- [ ] Unit conversion: counts to wheel rad and rad/s (8192 x gear ratio per output rev). Gear ratio is a parameter (18 for E192.12.18, 25 for E192.12.25), stored in flash and settable from the Jetson
- [ ] Test by hand rotation, then with motors at known speed
- [ ] Verify the AMT102-V index works next to the motor magnets

## Phase 4: Sabertooth 2x32 driver

- [ ] DEScribe: DIP 1 and 2 OFF (Packet Serial), raise baud rate to 115200 (options 2400, 9600, 19200, 38400, 115200; default 9600), set Packet Serial address
- [ ] DEScribe: enable serial timeout (failsafe if the STM32 stops sending)
- [ ] DEScribe: leave S2 line sharing disabled (single driver, stronger idle)
- [ ] Wiring (J4): Sabertooth 5V/0V power the board and encoders through D1 (blocks USB backfeed); S1 from USART2 TX (PA2); S2 to USART2 RX (PA15). Levels need no conversion: S1 accepts 3, 3.3 or 5 V logic, S2 outputs 3.5 V max
- [ ] 5 V BEC budget (1 A max): WeAct board + 2 encoders (6 mA each) + power LED (about 2.5 mA) + anything on AUX
- [ ] Implement Packet Serial with CRC: set motor 1/2 speed (full resolution)
- [ ] Implement telemetry reads: battery voltage, motor currents, temperature
- [ ] Non-blocking design: TX by DMA, RX by circular DMA + idle line, response timeout
- [ ] Scheduling: commands at fixed rate (e.g. 100 Hz), telemetry interleaved at 10 to 20 Hz
- [ ] Measure command jitter with the logic analyzer
- [ ] Optional: evaluate commands on S1/S2 + telemetry on A1/A2 (User Mode) if jitter is a problem

## Phase 5: Jetson link protocol

- [ ] Wiring (J5): USART1 TX (PA9) to Jetson pin 10, RX (PA10) from Jetson pin 8, GND to pin 6; never connect the Jetson to 5 V signals
- [ ] Jetson: identify the `/dev/ttyTHS*` device, disable any serial console on it
- [ ] Framing: COBS + CRC16, sequence number, protocol version
- [ ] Messages Jetson to MCU: wheel velocity setpoints, enable/disable, config (PID gains, limits, gear ratio)
- [ ] Messages MCU to Jetson: encoder positions (int64), velocities, MCU timestamp, status flags at 100 to 200 Hz
- [ ] Messages MCU to Jetson: Sabertooth telemetry at lower rate
- [ ] Error counters: CRC errors, dropped frames, timeouts
- [ ] Python test tool on the Jetson (pyserial) to send setpoints and log feedback
- [ ] Choose baud rate (921600 or 1 Mbaud) and validate error rate over the real cable

## Phase 6: Control and safety

- [ ] FreeRTOS task layout and priorities: control loop (highest), Sabertooth comms, Jetson comms, telemetry/housekeeping; enable stack overflow checks and `configASSERT`
- [ ] Wheel velocity PID on the MCU at fixed rate (start at 200 Hz to 1 kHz), anti-windup, output limits. The Jetson only sends setpoints and gains
- [ ] Acceleration limits / ramps
- [ ] Watchdog: no setpoint from the Jetson within 100 ms, command zero to the Sabertooth
- [ ] Independent hardware watchdog (IWDG) on the MCU
- [ ] State machine: BOOT, IDLE, ENABLED, FAULT; explicit enable from the host
- [ ] Fault handling: encoder errors, Sabertooth not responding, overtemperature, low battery
- [ ] E-stop input (J6, PC10, open = STOP): EXTI forces zero commands and the FAULT state; also poll it in the control loop

## Phase 6b: RC override (Eachine TX6)

- [ ] Bind the TX6 receiver, check its PWM levels (3.3 V or VCC) and frame rate on the scope; both work through U2
- [ ] Assign the channels: CH1 steering wheel (row 1), CH2 throttle trigger (row 2), CH3 takeover switch (row 3), CH4 spare or RC kill switch (row 4); channel roles as parameters
- [ ] Pulse capture: TIM2 CH1/CH2/CH4 and TIM5 CH1 in input capture on both edges at 1 MHz; a channel is valid with pulses of 800 to 2200 us, the last one less than 100 ms old
- [ ] Optional: PPM or serial receiver (SBUS with RX inversion, iBUS) on row 1 through LPUART1_RX on PA3
- [ ] Arbitration: RC valid + takeover switch on = RC mode, Jetson setpoints ignored, arcade mix of steering and throttle to the two tracks
- [ ] RC link lost in RC mode = stop (no automatic fallback to the Jetson); takeover off + explicit enable from the Jetson gives control back
- [ ] Optional stick takeover (throttle out of the dead band takes control even with the switch off), off by default
- [ ] Report the control source (JETSON, RC, NONE) and the RC channel values to the Jetson; publish them in ROS 2
- [ ] Set the receiver failsafe to "no pulses" (or takeover on with zero throttle) and test it by switching the transmitter off

## Phase 7: ROS 2 integration

- [ ] Create a `ros2_control` hardware interface (C++) for the serial protocol
- [ ] Export joint state (position, velocity) and velocity command interfaces for both wheels
- [ ] Configure `diff_drive_controller` (wheel radius, separation, odometry, TF)
- [ ] Publish Sabertooth telemetry (battery, currents, temperature) as diagnostics
- [ ] URDF / xacro for the base
- [ ] Test teleop (`teleop_twist_keyboard`) and odometry accuracy
- [ ] Alternative evaluated: micro-ROS on the MCU (only if the protocol approach shows limits)

## Phase 8: Mechanical integration

- [ ] Mount the carrier with 4x M3 at the corners (holes at 4 mm from each edge, 60 x 42 mm pattern since v1.2); the 3D-printed cradle is no longer needed
- [ ] Import `hardware/carrier-v1.2/manufacturing/carrier_board.step` in Onshape for the robot frame (board, holes and pads; no component models)
- [ ] Cable routing: encoder cables away from motor leads, star ground at the power distribution
- [ ] Strain relief and locking connectors on all cables

## Phase 9: Testing and validation

- [ ] Bench test with motors unloaded: direction, sign convention, counts per revolution
- [ ] Step response and PID tuning on the ground, both wheels
- [ ] Long-run test (1 h): no lost frames, no encoder count errors, stable temperatures
- [ ] Failsafe tests: unplug the Jetson UART, kill the host node, reset the MCU, unplug the Sabertooth link
- [ ] Odometry test: straight line and in-place rotation, compare with ground truth

## Phase 10: Carrier rev B and full custom board (optional)

- [ ] Collect bring-up findings on the v1.2 carrier (fit, connector positions, noise on encoder lines)
- [ ] Optional: 74LVC14 Schmitt buffer (3.3 V supply, 5 V tolerant inputs) on the six encoder lines for hysteresis and protection
- [ ] Optional: full custom board with the G473/G474CEU6 on board (crystal, LDO from 5 V, SWD+SWO header, ESD), single-sided SMT for JLCPCB economic assembly

---

## Decision log

| Date | Decision | Reason |
|---|---|---|
| 2026-12-20 | MCU: STM32G473CEU6 (WeAct Mini Core Board) | Two 32-bit encoder timers, enough USARTs, FDCAN for the future; G474CEU6 boards not available |
| 2026-12-20 | Power stage: Sabertooth 2x32 over Packet Serial | Existing driver, telemetry readback, serial timeout failsafe |
| 2026-12-20 | Host link: UART to the Jetson, `ros2_control` on the host | Deterministic, light, standard controllers |
| 2026-12-20 | ~~Mounting: 3D-printed cradle (Onshape)~~ | Superseded on 2026-12-22 by the carrier board |
| 2026-12-20 | No level shifter: 5 V signals on FT pins, both encoders on 16-bit timers | Fewer parts; every 32-bit timer encoder option uses a TT pin or the SWO pin |
| 2026-12-22 | Custom carrier PCB instead of perfboard and cradle | SMD assembled by JLCPCB, locking connectors, M3 holes, repeatable |
| 2026-12-22 | Encoders on TIM4 (PB6/PB7, PA8 ETR) and TIM3 (PB4/PB5, index on PC11 or PB3 via JP1); Jetson on USART1 PA9/PA10 | Keeps the module's USB-C (PA11/PA12) free; PB4/PB6 FT_c stay under 5.0 V thanks to D1 |
| 2026-12-22 | Dedicated LOG UART (USART3, J9) for logs when SWO is off | Logs from reset and in fault handlers, independent of the USB stack |
| 2026-12-22 | Encoder connectors in the AMT102-V order (B, 5V, A, X, G) | Straight-through cables |
| 2026-12-22 | Motors: support both E192.12.18 and E192.12.25, gear ratio selectable by a parameter | Same firmware for either gearbox |
| 2026-12-22 | Vertical JST-XH connectors on the carrier | Confirmed; the v1.1 board already uses vertical B?B-XH-A headers |
| 2026-12-22 | Velocity PID on the MCU | Determinism: fixed-rate loop next to the encoders, Jetson sends setpoints only |
| 2026-12-22 | RTOS: FreeRTOS (STM32CubeMX, CMSIS-RTOS2, HAL/LL) | Decided by Walter; full HAL/LL access to the timers (ETR index, input capture), see Phase 1 |
| 2026-12-22 | RC receiver input with priority over the Jetson (carrier v1.2), for the Eachine TX6 | The Kangaroo x2 can't use RC and serial together (Dimension Engineering support, 2020); manual takeover at any time is a safety need |
| 2026-12-22 | RC signals through a 74LVC125A to PA3/PA1/PA0/PB2 | The free module pins are TT (3.6 V): the buffer accepts 3.3 V and 5 V receivers; TIM2/TIM5 are 32-bit and free; PA3 also has LPUART1_RX for PPM/SBUS/iBUS |
| 2026-12-22 | Motor speed for the encoder budget: about 4000 rpm at the encoder (218 rpm no load x 18.33) | Measured on MyzharBot (Dimension Engineering ticket, Feb 2024); with the Kangaroo this capped the AMT102-V at 150 PPR (100 PPR used) |
| 2026-12-22 | Carrier v1.2 reorganized to 68 x 50 mm | RC header in place of the logo, JP1 on the left edge, DEBUG and LOG rotated, smaller logo; holes now 60 x 42 mm |

## Open questions

- [ ] Is the AMT102-V index reliable next to the motor magnets?
- [ ] Packet Serial command and telemetry rate achievable at 115200 baud (the Sabertooth maximum)
- [ ] Logging: USB CDC as the main channel (or log frames to the Jetson), LOG UART for early boot and faults?
- [ ] Is a Schmitt buffer needed on the encoder lines (rev B), after measuring noise on the real robot?
