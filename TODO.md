# TODO: Dual Motor Encoder Controller

STM32G473 board that reads two motor encoders, drives a Sabertooth 2x32 over serial and talks to a Jetson over UART, as the low-level layer of a ROS 2 `ros2_control` diff-drive base.

## System overview

```
                 UART (3.3 V, 921600 or 1 Mbaud)          Packet Serial (TTL, max 115200 baud)
 +-----------+   COBS + CRC16 frames    +------------------+   S1 (RX) / S2 (TX)   +-------------------+
 |  Jetson   | <----------------------> |  WeAct G473CEU6  | <-------------------> | Sabertooth 2x32   |
 |  ROS 2    |   setpoints / odometry   |  RTOS firmware   |   cmds / telemetry    | 2x E192 motors    |
 +-----------+                          +------------------+                       +-------------------+
                                           ^            ^
                                           | A, B, X    | A, B, X (5 V, FT pins)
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
| Level shifting | None | 5 V encoder signals go straight to 5 V tolerant (FT) pins, see Phase 2. Sabertooth S2 outputs 3.5 V max and S1 accepts 3.3 V logic |

### Key numbers

| | E192.12.18 | E192.12.25 |
|---|---|---|
| Counts per output revolution (8192 x ratio) | 147,456 | 204,800 |
| Max encoder count rate (about 3000 rpm motor) | about 410 k counts/s | about 410 k counts/s |

---

## Phase 0: Procurement and bench setup

- [x] Order WeAct STM32G473CEU6 Mini Core Board (delivery 31 Dec to 11 Jan)
- [ ] Order the parts for the prototype carrier board
  - [ ] Perfboard (prototype board with 2.54 mm holes, about 7 x 9 cm): the carrier that holds the WeAct board, the connectors and the point-to-point wiring, mounted in the 3D-printed cradle
  - [ ] Female pin headers, 2.54 mm: two strips soldered on the perfboard so the WeAct board plugs in and can be removed (length to match its pin rows, see the measurement task below)
  - [ ] JST-XH connectors, 2.5 mm pitch, locking, one per external cable so nothing is soldered to the robot wiring. PCB headers on the perfboard, housings and crimped wires on the cables:
    - [ ] Encoder 1 and encoder 2: 2 x 5-pin. Use the encoder's own pin order (B, 5V, A, X, G) so the cable is wired straight through
    - [ ] Sabertooth: 1 x 4-pin (5 V, 0 V, S1, S2), also powers the board and the encoders
    - [ ] Jetson UART: 1 x 3-pin (TX, RX, GND)
    - [ ] ST-LINK: 1 x 6-pin (3V3 sense, SWDIO, SWCLK, SWO, NRST, GND), or Dupont jumpers for the bench only
    - [ ] Spare console UART: 1 x 3-pin (optional)
    - [ ] Spares, and either a crimp tool or pre-crimped XH wires
  - [ ] Encoder-side mating connectors (AMT102 header, 2.54 mm): 2 x Molex 50-57-9405 housing + Molex 16-02-0086 terminals, or a ready-made AMT cable
  - [ ] Note: XH pitch is 2.5 mm, perfboard is 2.54 mm. Headers up to 6 pins fit; check before buying longer ones
- [ ] Prepare a 12 V bench supply with current limit for the first motor tests
- [ ] Update ST-LINK/V2 firmware with STM32CubeProgrammer
- [ ] Measure the WeAct board (length, width, PCB thickness, pin rows position)
- [ ] Generate the 3D-printed cradle STEP for Onshape from the measurements and print a fit test

## Phase 1: Toolchain and RTOS decision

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

Decision criteria:
- [ ] Do I need low-level timer features (index, ETR, input capture for M/T speed) that the Zephyr QDEC driver does not expose? If yes, FreeRTOS, or Zephyr with direct LL calls.
- [ ] Do I want the same firmware to run on other MCUs later? If yes, Zephyr.
- [ ] Prototype both quickly: blink + UART echo + encoder count on each, compare effort
- [ ] **Decide RTOS** and record the reason in the decision log below

Setup tasks:
- [ ] Create the VS Code project structure (`firmware/`, `ros2/`, `hardware/`, `docs/`)
- [ ] Toolchain: arm-none-eabi-gcc, CMake/Ninja (or west), OpenOCD or STM32CubeProgrammer
- [ ] Debug config: Cortex-Debug with ST-LINK, SWO at 170 MHz core clock (or RTT)
- [ ] Add `.clang-format`, CI build (GitHub Actions) for the firmware

## Phase 2: Board bring-up

- [ ] Wire the ST-LINK/V2: pin 1 VAPP to 3V3, pin 7 SWDIO, pin 9 SWCLK, pin 13 SWO to PB3, pin 15 NRST, GND
- [ ] Clock tree: HSE crystal, PLL to 170 MHz
- [ ] Blink LED from an RTOS task, verify timing with the logic analyzer
- [ ] Debug output working (SWO/ITM or RTT)
- [ ] Reserve debug pins: PA13, PA14, PB3. USB is not available: PA11/PA12 are used by encoder 2
- [ ] Check which GPIO drives the WeAct on-board LED and KEY (PC6 / PC13 expected), keep them free of 5 V signals
- [ ] Keep every 5 V input on an FT pin (no level shifter). Rules from the datasheet (DS12712 Rev 5):
  - On the 48-pin package these pins are TT (3.6 V max) and must never see 5 V: PA0, PA1, PA3, PA4, PA5, PA6, PA7, PB0, PB1, PB2, PB10, PB11, PB12, PB13, PB14, PB15
  - FT inputs accept up to 5.5 V only while the MCU is powered (limit is min(VDD, VDDA) + 3.6 V, so 3.6 V when VDD = 0): power the encoders and the MCU from the same Sabertooth 5 V rail, never encoders on with the MCU off
  - Disable internal pull-up/pull-down on every 5 V input (required above VDD + 0.3 V)
  - Avoid FT_c pins PB4 and PB6 for 5 V signals (5 V absolute max, no margin)
  - PA9/PA10 are UCPD dead-battery pins: a high level on them enables a 5.1 kOhm pull-down on PB6/PB4. Make sure the generated init disables it (`HAL_PWREx_DisableUCPDDeadBattery()`)
  - AMT102-V outputs are CMOS push-pull (high at least VDD - 0.8 V = 4.2 V at 5 V, low at most 0.4 V, 2 mA): no pull-up needed, checked in the datasheet

### Pin map (starting point, verify in CubeMX)

All 5 V inputs are on FT pins. The 32-bit timers (TIM2, TIM5) only have TT pins or PB3 (SWO) for their encoder inputs, so both encoders use 16-bit timers with software extension.

| Function | Peripheral | Pins | 5 V? |
|---|---|---|---|
| Encoder 1 | TIM1 (16-bit + software extension) | PA8 CH1 (A), PA9 CH2 (B), PA10 CH3 capture (X) | Yes, all FT |
| Encoder 2 | TIM4 (16-bit + software extension) | PA11 CH1 (A), PA12 CH2 (B), PB9 CH4 capture (X) | Yes, all FT |
| Sabertooth | USART2 | PA2 TX to S1, PA15 RX from S2 | No: S2 outputs 3.5 V max, S1 accepts 3.3 V logic (manual) |
| Jetson link | USART3 | PB10 TX / PB11 RX | No, 3.3 V only (TT) |
| Spare / console | USART1 | PB6 TX / PB7 RX | No, 3.3 V only |
| Debug | SWD + SWO | PA13, PA14, PB3 | No |

Index: captured on a spare channel of the encoder timer (input capture of the counter in encoder mode), not on ETR.

## Phase 3: Encoder subsystem

- [ ] Configure timers in encoder mode x4, input filter around fDTS/8 N=8 (about 380 ns)
- [ ] Software extension of both 16-bit counters to int64 (read at 1 kHz or faster: 16 bits wrap in about 160 ms at 410 k counts/s)
- [ ] Index pulse: latch the counter by input capture (TIM1 CH3, TIM4 CH4), check exactly 8192 counts per motor revolution, flag errors
- [ ] Velocity estimation: fixed-period delta at high speed, M/T method (input capture) at low speed
- [ ] Unit conversion: counts to wheel rad and rad/s (8192 x gear ratio per output rev)
- [ ] Test by hand rotation, then with motors at known speed
- [ ] Verify the AMT102-V index works next to the motor magnets

## Phase 4: Sabertooth 2x32 driver

- [ ] DEScribe: DIP 1 and 2 OFF (Packet Serial), raise baud rate to 115200 (options 2400, 9600, 19200, 38400, 115200; default 9600), set Packet Serial address
- [ ] DEScribe: enable serial timeout (failsafe if the STM32 stops sending)
- [ ] DEScribe: leave S2 line sharing disabled (single driver, stronger idle)
- [ ] Wiring: Sabertooth 5V/0V power the board and encoders; S1 from USART2 TX; S2 to USART2 RX on PA15. Levels need no conversion: S1 accepts 3, 3.3 or 5 V logic, S2 outputs 3.5 V max
- [ ] 5 V BEC budget (1 A max): WeAct board + 2 encoders (6 mA each) + anything else on the rail
- [ ] Implement Packet Serial with CRC: set motor 1/2 speed (full resolution)
- [ ] Implement telemetry reads: battery voltage, motor currents, temperature
- [ ] Non-blocking design: TX by DMA, RX by circular DMA + idle line, response timeout
- [ ] Scheduling: commands at fixed rate (e.g. 100 Hz), telemetry interleaved at 10 to 20 Hz
- [ ] Measure command jitter with the logic analyzer
- [ ] Optional: evaluate commands on S1/S2 + telemetry on A1/A2 (User Mode) if jitter is a problem

## Phase 5: Jetson link protocol

- [ ] Wiring: USART1 TX to Jetson pin 10, RX to Jetson pin 8, GND to pin 6; never connect the Jetson to 5 V signals
- [ ] Jetson: identify the `/dev/ttyTHS*` device, disable any serial console on it
- [ ] Framing: COBS + CRC16, sequence number, protocol version
- [ ] Messages Jetson to MCU: wheel velocity setpoints, enable/disable, config (PID gains, limits)
- [ ] Messages MCU to Jetson: encoder positions (int64), velocities, MCU timestamp, status flags at 100 to 200 Hz
- [ ] Messages MCU to Jetson: Sabertooth telemetry at lower rate
- [ ] Error counters: CRC errors, dropped frames, timeouts
- [ ] Python test tool on the Jetson (pyserial) to send setpoints and log feedback
- [ ] Choose baud rate (921600 or 1 Mbaud) and validate error rate over the real cable

## Phase 6: Control and safety

- [ ] RTOS task layout and priorities: control loop (highest), Sabertooth comms, Jetson comms, telemetry/housekeeping
- [ ] Wheel velocity PID on the MCU at fixed rate (start at 200 Hz to 1 kHz), anti-windup, output limits
- [ ] Acceleration limits / ramps
- [ ] Watchdog: no setpoint from the Jetson within 100 ms, command zero to the Sabertooth
- [ ] Independent hardware watchdog (IWDG) on the MCU
- [ ] State machine: BOOT, IDLE, ENABLED, FAULT; explicit enable from the host
- [ ] Fault handling: encoder errors, Sabertooth not responding, overtemperature, low battery
- [ ] Optional: hardware e-stop input that forces zero commands

## Phase 7: ROS 2 integration

- [ ] Create a `ros2_control` hardware interface (C++) for the serial protocol
- [ ] Export joint state (position, velocity) and velocity command interfaces for both wheels
- [ ] Configure `diff_drive_controller` (wheel radius, separation, odometry, TF)
- [ ] Publish Sabertooth telemetry (battery, currents, temperature) as diagnostics
- [ ] URDF / xacro for the base
- [ ] Test teleop (`teleop_twist_keyboard`) and odometry accuracy
- [ ] Alternative evaluated: micro-ROS on the MCU (only if the protocol approach shows limits)

## Phase 8: Mechanical integration

- [ ] Final cradle in Onshape with M3 mounting points matching the robot frame
- [ ] Cable routing: encoder cables away from motor leads, star ground at the power distribution
- [ ] Strain relief and locking connectors on all cables

## Phase 9: Testing and validation

- [ ] Bench test with motors unloaded: direction, sign convention, counts per revolution
- [ ] Step response and PID tuning on the ground, both wheels
- [ ] Long-run test (1 h): no lost frames, no encoder count errors, stable temperatures
- [ ] Failsafe tests: unplug the Jetson UART, kill the host node, reset the MCU, unplug the Sabertooth link
- [ ] Odometry test: straight line and in-place rotation, compare with ground truth

## Phase 10: Version 2 custom PCB (optional)

- [ ] Freeze the pinout and connector list from the prototype
- [ ] KiCad design: G473/G474CEU6, crystal, LDO from 5 V, SWD+SWO header, JST-XH connectors, ESD, M3 holes
- [ ] Single-sided SMT for JLCPCB economic assembly, basic parts where possible
- [ ] Order 5 boards, bring-up, compare with the prototype
- [ ] Plan for a second revision

---

## Decision log

| Date | Decision | Reason |
|---|---|---|
| 2026-12-20 | MCU: STM32G473CEU6 (WeAct Mini Core Board) | Two 32-bit encoder timers, enough USARTs, FDCAN for the future; G474CEU6 boards not available |
| 2026-12-20 | Power stage: Sabertooth 2x32 over Packet Serial | Existing driver, telemetry readback, serial timeout failsafe |
| 2026-12-20 | Host link: UART to the Jetson, `ros2_control` on the host | Deterministic, light, standard controllers |
| 2026-12-20 | Mounting: 3D-printed cradle (Onshape) | Board has no mounting holes |
| 2026-12-20 | No level shifter: 5 V signals on FT pins, both encoders on 16-bit TIM1/TIM4 | Fewer parts; every 32-bit timer encoder option uses a TT pin or the SWO pin |
| TBD | RTOS: FreeRTOS or Zephyr | See Phase 1 |

## Open questions

- [ ] E192.12.18 or E192.12.25 on the final robot?
- [ ] Is the AMT102-V index reliable next to the motor magnets?
- [ ] Packet Serial command and telemetry rate achievable at 115200 baud (the Sabertooth maximum)
- [ ] Velocity PID on the MCU or on the Jetson (MCU recommended for determinism)
