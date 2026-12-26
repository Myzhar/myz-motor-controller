# MyzharBot Motor and Sensor Control v2.0 (in design)

The MyzharBot Motor and Sensor Control merges two boards into one:

- the Motor IO Carrier v1.2 (WeAct STM32G473CEU6 module, 2x AMT102-V encoders, Sabertooth 2x32 Packet Serial, RC receiver, E-stop, Jetson UART);
- the ultrasonic bumper board redesign (4x HC-SR04 and 4x VL53L4CD ToF, replacing the STM32F303K8 board), as designed for the STM32G431CBT6.

The WeAct module goes away. The MCU sits directly on the board, without USB, with full debug (SWD, SWO, NRST). One firmware, one UART and one ROS 2 driver towards the Jetson, and a bumper or hole event stops the motors without the Jetson in the loop.

Status: pin map and schematic done and checked against the pin map; PCB layout not started. The v1.2 carrier is kept in [../carrier-v1.2](../carrier-v1.2) for firmware bring-up on the WeAct module.

## Files

| File | Use |
|---|---|
| `kicad/motor_sensor_control.kicad_pro`, `.kicad_sch` | KiCad 7 project (schematic; the PCB comes next) |
| `motor_sensor_control_schematic.pdf` | Schematic |
| `generator/pinmap.py` | MCU pin map, single source of truth for the pins |
| `generator/design.py` | Parts and nets around the MCU, single source of truth for the netlist |
| `generator/gen_sch.py` | Generates the KiCad schematic from `design.py` |
| `generator/verify_pinmap.py` | Checks the pin map against ST's open pin data and the DS12712 tables |
| `generator/check_netlist.py` | Exports the schematic netlist with kicad-cli and compares it with `design.py` |

Regenerate and check, from `generator/`: `python3 gen_sch.py && python3 check_netlist.py && python3 verify_pinmap.py`.

## Block diagram

```mermaid
flowchart LR
  PWR[Sabertooth 5 V BEC, J4] --> PROT[Fuse, reverse P-FET, TVS]
  PROT --> LDO[3.3 V LDO AP2112K]
  LDO --> MCU
  XTAL[8 MHz crystal] --> MCU
  DBG[SWD 1x6 2.54 mm<br/>SWDIO SWCLK SWO NRST] --- MCU
  subgraph MCU[STM32G474RET6, LQFP64]
  end
  ENC[2x AMT102-V<br/>TIM4, TIM3 encoder + index] --> MCU
  RC[RC receiver 4 ch<br/>TIM1 capture] --> MCU
  ESTOP[E-stop] --> MCU
  MCU <-->|USART1| SAB[Sabertooth 2x32]
  MCU <-->|USART2| JET[Jetson AGX Orin]
  BTN[RESET and BOOT buttons] --> MCU
  MCU <-->|FDCAN2, TJA1051T/3| CAN[CAN bus, jumper termination]
  MCU -->|TIM15 one-pulse, buffered to 5 V| TRIG[Triggers, pairs 1/3 and 2/4]
  TRIG --> US[4x HC-SR04]
  US -->|echo, TIM8 capture| MCU
  TOF[4x VL53L4CD<br/>I2C1 front, I2C3 rear<br/>XSHUT + INT each] <--> MCU
  MCU --> LED[1 blue heartbeat<br/>4 red sonar, 4 yellow ToF]
```

## MCU choice

| Part | Flash / RAM | LCSC | Notes |
|---|---|---|---|
| STM32G474RET6 (chosen) | 512 KB / 128 KB | C521608 | About $4.8-5.6 at 10+ on LCSC; stock is small, check it at JLCPCB before ordering |
| STM32G473RET6 | 512 KB / 128 KB | C730120 | Same flash, but about $20 on LCSC at the time of writing |
| STM32G473RCT6 | 256 KB / 128 KB | C529361 | Cheapest fallback if flash ever proves oversized |

512 KB of flash leaves room for firmware growth during development. All three parts share the LQFP64 pinout and the pin map uses no HRTIM pin, so they are drop-in replacements. RAM is 128 KB on all of them.

## Pin map

51 of the 52 I/O are used; PB10 is left on a test pad. `generator/pinmap.py` is the source of truth; `generator/verify_pinmap.py` checks it against ST's open pin data and the DS12712 pin and alternate function tables (result: PASS).

### Motor side

| Function | Pins | Peripheral | 5 V tolerant |
|---|---|---|---|
| Encoder 1 A / B / index | PB6 / PA12 / PA8 | TIM4 CH1 / CH2 / ETR | yes |
| Encoder 2 A / B / index | PB4 / PB5 / PD2 | TIM3 CH1 / CH2 / ETR | yes |
| RC ch 1-4 | PC0 / PA9 / PC2 / PA11 | TIM1 CH1-CH4 | yes |
| Sabertooth S1 / S2 | PC4 (TX) / PA10 (RX) | USART1 | RX yes |
| Jetson UART TX / RX | PA2 / PA3 | USART2 | no (3.3 V link) |
| CAN RX / TX | PB12 / PB13 | FDCAN2, to a TJA1051T/3 | n/a |
| E-stop | PC10 | EXTI10 | yes |

### Bumper side

| Function | Pins | Peripheral | 5 V tolerant |
|---|---|---|---|
| Sonar echo 1-4 | PC6 / PC7 / PB9 / PC9 | TIM8 CH1-CH4, one timer for all four | yes |
| Sonar trigger, pair 1/3 and pair 2/4 | PB14 / PB15 | TIM15 CH1 / CH2, one-pulse mode | n/a |
| ToF front I2C SCL / SDA | PA15 / PB7 | I2C1 | n/a |
| ToF rear I2C SCL / SDA | PC8 / PC11 | I2C3 | n/a |
| ToF XSHUT 1-4 | PB0 / PB1 / PB2 / PC5 | GPIO out | n/a |
| ToF INT 1-4 (GPIO1) | PB11 / PC12 / PA0 / PA1 | EXTI11 / 12 / 0 / 1 | n/a |

ToF 1-2 are the front pair on I2C1, ToF 3-4 the rear pair on I2C3.

### LEDs and system

| Function | Pins | Notes |
|---|---|---|
| Heartbeat, blue | PC13 | Open-drain, LED anode on 5 V (blue Vf is close to 3 V) |
| Sonar LEDs, red 1-4 | PA4 / PA5 / PA6 / PA7 | Active low from 3.3 V |
| ToF LEDs, yellow 1-4 | PC1 / PC3 / PC14 / PC15 | Active low from 3.3 V |
| SWDIO / SWCLK / SWO | PA13 / PA14 / PB3 | SWO is always available: JP1 from v1.2 goes away |
| BOOT0 | PB8 | 10k pull-down; BOOT button (SW2) to 3.3 V through 330 Ω |
| NRST | PG10 | RESET button (SW1) to GND, 100 nF, debug header |
| HSE crystal | PF0 / PF1 | 8 MHz, kept for sonar timing accuracy |
| Spare | PB10 | Test pad |

### What changed from v1.2 and from the bumper design

- Encoder 2 moves from TIM2 to TIM3 (PB4, PB5, PD2), which frees PB3 for SWO.
- All 4 RC inputs land on 5 V tolerant pins, so the 74LVC125 buffer is no longer needed.
- The bumper design read the 4 echoes on 4 timers (TIM4, TIM2, TIM3, TIM15), because of the 48-pin package. Here TIM8 reads all 4: each channel has its own capture register and captures both edges, so overlapping pulses are timed independently.
- Triggers stay in pairs (sonars 1/3 and 2/4, the old firmware's alternating pairs), generated in hardware by TIM15 one-pulse mode.
- The AUX connector and the LOG UART are removed; SWO and the Jetson UART cover logging.
- CAN FD added on FDCAN2 (PB12/PB13), which moves ToF INT 1 and 2 to PB11 and PC12.

## Design rules and caveats

- **Sonar timing**: TIM8 at 170 MHz with prescaler 169 gives a 1 µs tick. The 16-bit counter wraps every 65.5 ms, longer than the HC-SR04's 38 ms "no echo" pulse, so a 16-bit unsigned subtraction handles the wrap. This also removes the old firmware's 9.86 µs tick (1.4% range error).
- **Trigger buffers**: two SN74LV1T34 (LCSC C100024), powered at 5 V, drive the triggers at 5 V levels from 3.3 V inputs. The HC-SR04 often works with 3.3 V triggers, but nothing guarantees it.
- **Echo inputs**: 5 V echo straight into 5 V tolerant pins, through a 1k series resistor, with a 10k pull-down on the connector side so an unplugged sensor reads low. The bumper design's 4 echo buffers are not needed on these pins.
- **ToF interrupts**: VL53L4CD GPIO1 is an open-drain output; 10k pull-up to 3.3 V on each INT line, as ST recommends. One line per sensor, so no wired-OR decoding is needed. XSHUT gets a 10k pull-up too.
- **I2C**: 2.2k pull-ups to 3.3 V on each bus; the ToF connectors carry 3.3 V, so the sensor boards must accept a 3.3 V supply.
- **LEDs**: all sink current. PC13-PC15 must never source current (DS12712: they sit behind a 3 mA power switch), so the whole LED bank is active low.
- **No SBUS / iBUS**: RC1 on PC0 can also be LPUART1_RX, so a serial receiver stays possible on RC1 as a firmware option.
- **UCPD dead battery**: a high level on PA9 or PA10 at reset enables the Type-C pull-downs on PB4 and PB6 (encoder A inputs). The firmware must call `HAL_PWREx_DisableUCPDDeadBattery()` first thing in `main()`. The encoders drive push-pull, so this only matters during boot.
- **Firmware update without a probe**: USART2 on PA2/PA3 is one of the system bootloader ports. Hold BOOT, press and release RESET, release BOOT: the ROM bootloader then waits on USART2 and the Jetson reflashes the MCU over the normal UART cable (stm32flash). A firmware command (planned, not implemented yet) can also jump to the ROM bootloader when the Jetson asks, so a working board can be updated without touching it; the buttons cover a broken firmware. This keeps the option bytes at their defaults (nSWBOOT0 = 1, BOOT0 taken from PB8). The ROM bootloader also listens on USART1 (PA9/PA10) and USART3 (PC10/PC11); the Sabertooth only answers requests and the RC PWM on PA9 is not a 0x7F sync byte, so a wrong port lock is unlikely, but the first bring-up should confirm it.
- **Encoder supply**: J2 and J3 get +5V through a B5819W Schottky (as on v1.2), about 4.6 V, so the encoder A outputs on PB4 and PB6 (FT_c pins, 5.0 V limit) stay under 5.0 V.
- **CAN**: TJA1051T/3 transceiver, VCC from +5V and VIO from +3V3, so no level shifting; S pin tied low (normal mode). PESD2CAN ESD protection on CANH/CANL. The 120 Ω termination is in series with JP1.
- **Power**: the board runs from the Sabertooth 2x32 5 V BEC (4.85 to 5.15 V, 1 A max) on J4 pin 1, as v1.2 did. A fuse, a reverse-polarity P-FET and a TVS protect the input.

## Connectors

| Ref | Function | Type | Pins |
|---|---|---|---|
| J2, J3 | Encoders | JST XH 5 | B, 5V, A, X, GND (v1.2 pinout, AMT102-V order) |
| J4 | Sabertooth | JST XH 4 | 5V (BEC, powers the board), 0V, S1, S2 (v1.2 pinout) |
| J5 | Jetson | JST XH 3 | GND, TX, RX (v1.2 pinout) |
| J6 | E-stop | JST XH 2 | IN, GND (v1.2 pinout) |
| J7, J18 | CAN | JST XH 3 | CANH, CANL, GND; in parallel, to daisy-chain the bus |
| JP1 | CAN termination | 2.54 mm 1x2 + jumper | Fitted = 120 Ω across CANH/CANL (only on the boards at the two ends of the bus) |
| J8 | SWD | 2.54 mm 1x6 | 3V3 (VTref), SWCLK, GND, SWDIO, NRST, SWO, for the ST-LINK/V2 |
| J9 | RC ch 1-4 | 2.54 mm 3x4 | S, +5V, GND per row (v1.2 pinout) |
| J10-J13 | Sonars 1-4 | JST XH 4 | 5V, TRIG, ECHO, GND |
| J14-J17 | ToF 1-4 | JST XH 6 | 3V3, GND, SDA, SCL, XSHUT, INT |
| SW1 | RESET | SMD tactile switch | NRST to GND |
| SW2 | BOOT | SMD tactile switch | BOOT0 to 3.3 V through 330 Ω |
| TP1 | Spare PB10 | Test pad | |

The board runs from the Sabertooth BEC through J4, as v1.2, so the v1.2 Sabertooth cable fits unchanged.

## Power budget (estimate)

| Load | Rail | Current |
|---|---|---|
| MCU at 170 MHz | 3.3 V | about 50 mA |
| 4x VL53L4CD while ranging | 3.3 V | about 80-100 mA |
| 9 LEDs at about 2 mA | 3.3 V / 5 V | about 20 mA |
| 4x HC-SR04 | 5 V | about 60 mA |
| 2x AMT102-V | 5 V | about 12 mA |
| RC receiver | 5 V | about 30-50 mA |
| TJA1051T/3, bus dominant | 5 V | up to about 70 mA |

The 3.3 V rail needs about 200 mA, and the whole board about 400-450 mA from the Sabertooth BEC, within its 1 A. The AP2112K-3.3 (LCSC C51118, 600 mA) chosen for the bumper design has enough margin.

## Cost estimate (5 boards, JLCPCB, rough)

| Item | Estimate |
|---|---|
| PCB, 2 layers, about 80 x 60 mm | about $5-10 |
| SMT setup, stencil, extended part fees | about $35-45 |
| Parts (MCU about $5 at 10+, LDO, 2 buffers, CAN transceiver and ESD, protection, crystal, passives, LEDs, connectors) | about $12-14 per board |
| Total, before shipping | about $100-120, about $20-24 per board |

For comparison, the two separate boards would cost about $17-18 per bumper board plus the carrier assembly (Quote A, €40.14 for 5) and 5 WeAct modules. Sensors and cables are the same in both cases and are left out. All figures are estimates from LCSC list prices; a real JLCPCB quote follows the schematic.

## Next steps

1. Check the LCSC numbers marked "verify" in `design.py` against JLCPCB's parts library.
2. Layout, about 80 x 60 mm, connectors on the edges grouped by side (motor, bumper front, bumper rear).
3. Port the bumper firmware (paired triggers, 10 Hz cycle, tick fix, CRC in the protocol) to the G4 on the v1.2 WeAct board, so the firmware is ready before v2.0 boards arrive.
