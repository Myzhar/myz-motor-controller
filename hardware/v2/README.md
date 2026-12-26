# Motor IO Carrier v2.0, design notes (draft)

v2.0 merges two boards into one:

- the Motor IO Carrier v1.2 (WeAct STM32G473CEU6 module, 2x AMT102-V encoders, Sabertooth 2x32 Packet Serial, RC receiver, E-stop, Jetson UART);
- the ultrasonic bumper board redesign (4x HC-SR04 and 4x VL53L4CD ToF, replacing the STM32F303K8 board), as designed for the STM32G431CBT6.

The WeAct module goes away. The MCU sits directly on the board, without USB, with full debug (SWD, SWO, NRST). One firmware, one UART and one ROS 2 driver towards the Jetson, and a bumper or hole event stops the motors without the Jetson in the loop.

Status: pin map done and checked; schematic and layout not started.

## Block diagram

```mermaid
flowchart LR
  PWR[5 V regulated in] --> PROT[Fuse, reverse P-FET, TVS]
  PROT --> LDO[3.3 V LDO AP2112K]
  LDO --> MCU
  XTAL[8 MHz crystal] --> MCU
  DBG[Cortex debug 2x5 1.27 mm<br/>SWDIO SWCLK SWO NRST] --- MCU
  subgraph MCU[STM32G474RET6, LQFP64]
  end
  ENC[2x AMT102-V<br/>TIM4, TIM3 encoder + index] --> MCU
  RC[RC receiver 4 ch<br/>TIM1 capture] --> MCU
  ESTOP[E-stop] --> MCU
  MCU <-->|USART1| SAB[Sabertooth 2x32]
  MCU <-->|USART2| JET[Jetson AGX Orin]
  BTN[RESET and BOOT buttons] --> MCU
  MCU <-->|USART3| LOG[LOG port]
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

51 of the 52 I/O are used; PC12 is left on a test pad. `pinmap_v2.py` is the source of truth; `verify_pinmap.py` checks it against ST's open pin data and the DS12712 pin and alternate function tables (result: PASS).

### Motor side

| Function | Pins | Peripheral | 5 V tolerant |
|---|---|---|---|
| Encoder 1 A / B / index | PB6 / PA12 / PA8 | TIM4 CH1 / CH2 / ETR | yes |
| Encoder 2 A / B / index | PB4 / PB5 / PD2 | TIM3 CH1 / CH2 / ETR | yes |
| RC ch 1-4 | PC0 / PA9 / PC2 / PA11 | TIM1 CH1-CH4 | yes |
| Sabertooth S1 / S2 | PC4 (TX) / PA10 (RX) | USART1 | RX yes |
| Jetson UART TX / RX | PA2 / PA3 | USART2 | no (3.3 V link) |
| LOG UART TX / RX | PB10 / PB11 | USART3 | no |
| E-stop | PC10 | EXTI10 | yes |

### Bumper side

| Function | Pins | Peripheral | 5 V tolerant |
|---|---|---|---|
| Sonar echo 1-4 | PC6 / PC7 / PB9 / PC9 | TIM8 CH1-CH4, one timer for all four | yes |
| Sonar trigger, pair 1/3 and pair 2/4 | PB14 / PB15 | TIM15 CH1 / CH2, one-pulse mode | n/a |
| ToF front I2C SCL / SDA | PA15 / PB7 | I2C1 | n/a |
| ToF rear I2C SCL / SDA | PC8 / PC11 | I2C3 | n/a |
| ToF XSHUT 1-4 | PB0 / PB1 / PB2 / PC5 | GPIO out | n/a |
| ToF INT 1-4 (GPIO1) | PB12 / PB13 / PA0 / PA1 | EXTI12 / 13 / 0 / 1 | n/a |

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
| Spare | PC12 | Test pad |

### What changed from v1.2 and from the bumper design

- Encoder 2 moves from TIM2 to TIM3 (PB4, PB5, PD2), which frees PB3 for SWO.
- All 4 RC inputs land on 5 V tolerant pins, so the 74LVC125 buffer is no longer needed.
- The bumper design read the 4 echoes on 4 timers (TIM4, TIM2, TIM3, TIM15), because of the 48-pin package. Here TIM8 reads all 4: each channel has its own capture register and captures both edges, so overlapping pulses are timed independently.
- Triggers stay in pairs (sonars 1/3 and 2/4, the old firmware's alternating pairs), generated in hardware by TIM15 one-pulse mode.
- The AUX connector is removed.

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
- **Input protection**: fuse, reverse-polarity P-FET and TVS on the 5 V input, as in the bumper design.

## Connectors (proposed)

| Ref | Function | Type | Pins |
|---|---|---|---|
| J1 | 5 V in | JST XH 2 | 5V, GND |
| J2, J3 | Encoders | JST XH 5 | same pinout as v1.2 |
| J4 | Sabertooth | JST XH 4 | same as v1.2 |
| J5 | Jetson | JST XH 3 | same as v1.2 |
| J6 | E-stop | JST XH 2 | same as v1.2 |
| J7 | LOG | JST XH 3 | same as v1.2 |
| J8-J11 | RC ch 1-4 | 2.54 mm 1x3 | same as v1.2 |
| J12-J15 | Sonars | JST XH 4 | 5V, TRIG, ECHO, GND |
| J16-J19 | ToF | JST XH 6 | 3V3, GND, SDA, SCL, XSHUT, INT (as in the bumper design) |
| J20 | Debug | 2x5 1.27 mm Cortex | VTref, SWDIO, SWCLK, SWO, NRST |

J5 keeps the v1.2 pinout, so the Jetson cable (C4 in the LCSC cart) fits v2.0 too.

| Ref | Function | Notes |
|---|---|---|
| SW1 | RESET | SMD tactile switch, NRST to GND |
| SW2 | BOOT | SMD tactile switch, BOOT0 to 3.3 V through 330 Ω |

## Power budget (estimate)

| Load | Rail | Current |
|---|---|---|
| MCU at 170 MHz | 3.3 V | about 50 mA |
| 4x VL53L4CD while ranging | 3.3 V | about 80-100 mA |
| 9 LEDs at about 2 mA | 3.3 V / 5 V | about 20 mA |
| 4x HC-SR04 | 5 V | about 60 mA |
| 2x AMT102-V | 5 V | about 12 mA |

The 3.3 V rail needs about 200 mA. The AP2112K-3.3 (LCSC C51118, 600 mA) chosen for the bumper design has enough margin.

## Cost estimate (5 boards, JLCPCB, rough)

| Item | Estimate |
|---|---|
| PCB, 2 layers, about 80 x 60 mm | about $5-10 |
| SMT setup, stencil, extended part fees | about $30-35 |
| Parts (MCU about $5 at 10+, LDO, 2 buffers, protection, crystal, passives, LEDs, connectors) | about $11-13 per board |
| Total, before shipping | about $90-110, about $18-22 per board |

For comparison, the two separate boards would cost about $17-18 per bumper board plus the carrier assembly (Quote A, €40.14 for 5) and 5 WeAct modules. Sensors and cables are the same in both cases and are left out. All figures are estimates from LCSC list prices; a real JLCPCB quote follows the schematic.

## Next steps

1. Schematic in KiCad from `pinmap_v2.py` (same generator approach as `hardware/carrier/generator`).
2. Layout, about 80 x 60 mm, connectors on the edges grouped by side (motor, bumper front, bumper rear).
3. Port the bumper firmware (paired triggers, 10 Hz cycle, tick fix, CRC in the protocol) to the G4 on the v1.2 WeAct board, so the firmware is ready before v2.0 boards arrive.
