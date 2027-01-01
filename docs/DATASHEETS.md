# Datasheets and manuals

The PDFs of the project, with what each one was checked for. Updated on 2027-01-01.

## Datasheets (`datasheets/`)

| File | Part | Checked for |
|---|---|---|
| [STM32G473-datasheet-DS12712.pdf](datasheets/STM32G473-datasheet-DS12712.pdf) | STM32G473 (same LQFP64 pinout and I/O limits as the G474) | Pin types (FT, FT_c, TT), alternate functions, absolute maximum ratings, injection limits, power scheme (figure 17), PC13-PC15 note, UCPD dead battery |
| [AMT10-encoder-datasheet.pdf](datasheets/AMT10-encoder-datasheet.pdf) | AMT102-V | Supply 3.6-5.5 V, 6 mA, output high at least VDD - 0.8 V (so up to VDD), connector order B, 5V, A, X, G |
| [STM32G474-datasheet-DS12288.pdf](datasheets/STM32G474-datasheet-DS12288.pdf) | STM32G474RET6 (U1) | Pin types and alternate functions (`verify_pinmap.py` logic also passes on this PDF); 3 mA total on PC13-PC15; HSE maximum critical gm 1.5 mA/V; supply decoupling |
| [LDL1117-datasheet-DS12022.pdf](datasheets/LDL1117-datasheet-DS12022.pdf) | LDL1117S33R (U2) | Pins GND 1, VOUT 2, VIN 3, tab VOUT; input at least 1 uF, output 4.7 uF ceramic; 20 V absolute maximum input; 120 C/W junction to ambient |
| [TJA1051-datasheet.pdf](datasheets/TJA1051-datasheet.pdf) | TJA1051T/3 (U5) | Pinout; VCC 4.5-5.5 V, VIO 2.8-5.5 V; 7 V absolute maximum; TXD pull-up to VIO; TXD dominant time-out 0.3-5 ms |
| [SN74LV1T34-datasheet.pdf](datasheets/SN74LV1T34-datasheet.pdf) | SN74LV1T34DBVR (U3, U4) | Pins NC 1, A 2, GND 3, Y 4, VCC 5; VIH 2.0 V at 5 V supply; 7 V absolute maximum |
| [SN74LVC1G17-datasheet.pdf](datasheets/SN74LVC1G17-datasheet.pdf) | SN74LVC1G17 (U6; the BOM part is the automotive SN74LVC1G17QDBVRQ1, whose own datasheet, SCES663, also lists Ioff) | Pins NC 1, A 2, GND 3, Y 4, VCC 5 (now confirmed); power-off protection (Ioff) |
| [VL53L4CD-datasheet-DS13812.pdf](datasheets/VL53L4CD-datasheet-DS13812.pdf) | VL53L4CD | GPIO1 open drain; 10k pull-ups on XSHUT and GPIO1; XSHUT raised only with AVDD on; I2C pull-up table; I/O absolute maximum 3.6 V |
| [Pololu-VL53L4CD-carrier-schematic.pdf](datasheets/Pololu-VL53L4CD-carrier-schematic.pdf) | Pololu VL53L4CD carrier (3692) | On-board pull-ups on I2C, XSHUT and GPIO1 |
| [HC-SR04-datasheet.pdf](datasheets/HC-SR04-datasheet.pdf) | HC-SR04 (the file covers the 3.3-5 V "HC-SR04-33" version) | 15 mA, trigger at least 10 us, measurement cycle over 60 ms. The 4.5 V minimum of the classic version is not in this file |
| [Jetson-AGX-Orin-devkit-carrier-SP-10900-001.pdf](datasheets/Jetson-AGX-Orin-devkit-carrier-SP-10900-001.pdf) | Jetson AGX Orin developer kit, 40-pin header (v1.0) | UART1 TX on pin 8, RX on pin 10, through an SN74LVC4T245 buffer (not a TXB0108) |
| [TPS26600-eFuse-datasheet.pdf](datasheets/TPS26600-eFuse-datasheet.pdf) | TPS26600PWPR (U7) | OVP threshold 1.17-1.225 V rising, 1.085-1.125 V falling; OVP pin 5 V maximum; current limit 12 / R (kohm); IN 62 V maximum; SHDN has an internal pull-up; RTN must not be joined to GND |
| [SMAJ33CA-TVS-Brightking-C309884.pdf](datasheets/SMAJ33CA-TVS-Brightking-C309884.pdf) | SMAJ33CA (D14) | Breakdown at least 36.7 V, clamp 53.3 V |
| [Zener-BZT52C4V3-C19077399.pdf](datasheets/Zener-BZT52C4V3-C19077399.pdf) | BZT52C4V3 (D15) | 4.09-4.52 V; leakage 3 uA at 1 V, which moves the trip point by 0.04 V at most |
| [PESD2CAN-datasheet.pdf](datasheets/PESD2CAN-datasheet.pdf) | PESD2CAN (D4) | Lines on 1 and 2, common on 3; 24 V standoff |
| [SMAJ5.0A-TVS-Brightking-C78401.pdf](datasheets/SMAJ5.0A-TVS-Brightking-C78401.pdf) | SMAJ5.0A (D1) | Unidirectional; breakdown at least 6.4 V, clamp 9.2 V at 43.5 A |
| [B5819W-Schottky-C8598.pdf](datasheets/B5819W-Schottky-C8598.pdf) | B5819W (D3) | 40 V, 1 A |
| [Fuse-F1-SMD1812B110TF-33-C269134.pdf](datasheets/Fuse-F1-SMD1812B110TF-33-C269134.pdf) | F1 | 1.1 A hold, 33 V, 0.06-0.20 ohm, 0.73 A hold at 60 C |
| [Fuse-F2-nSMD050-33V-C70077.pdf](datasheets/Fuse-F2-nSMD050-33V-C70077.pdf) | F2 | 0.5 A hold, 33 V, 0.15-0.70 ohm |
| [Fuse-F3-nSMD035-24V-C70073.pdf](datasheets/Fuse-F3-nSMD035-24V-C70073.pdf) | F3 | 0.35 A hold, 24 V, 0.25-1.3 ohm |
| [Crystal-X32258MOB4SI-8MHz-C2682775.pdf](datasheets/Crystal-X32258MOB4SI-8MHz-C2682775.pdf) | Y1 | 8 MHz, 12 pF load, ESR 150 ohm maximum, C0 3 pF maximum |
| [Button-TS5215A-C388295.pdf](datasheets/Button-TS5215A-C388295.pdf) | No longer used: SW1 and SW2 are Omron B3U-1000P (C231329) since 2027-01-01, datasheet to download | Land pattern and terminal pairs match the TL3342 footprint |
| [Ferrite-GZ1608D601TF-C1002.pdf](datasheets/Ferrite-GZ1608D601TF-C1002.pdf) | FB1 | 600 ohm at 100 MHz, 0603 |
| [LED-red-KT-0603R-C2286.pdf](datasheets/LED-red-KT-0603R-C2286.pdf) | Sonar LEDs | Forward voltage 1.8-2.4 V at 20 mA |
| [LED-yellow-XL-1608UYC-06-C965802.pdf](datasheets/LED-yellow-XL-1608UYC-06-C965802.pdf) | ToF LEDs | Forward voltage 1.8-2.4 V at 20 mA |
| [LED-blue-XL-1608UBC-04-C965807.pdf](datasheets/LED-blue-XL-1608UBC-04-C965807.pdf) | Heartbeat LED | Forward voltage 2.7-3.4 V at 20 mA |
| [LED-green-XL-1608UGC-04-C965804.pdf](datasheets/LED-green-XL-1608UGC-04-C965804.pdf) | Power LED | Forward voltage 2.6-3.4 V at 20 mA |
| [JST-GH-connector-eGH.pdf](datasheets/JST-GH-connector-eGH.pdf) | J5, J7, J10-J18 | 50 V, 1 A with 26 AWG; 26 to 30 AWG; land pattern and pin 1 side match KiCad's BMxxB-GHS-TBT footprints |
| [JST-PA-connector-ePA.pdf](datasheets/JST-PA-connector-ePA.pdf) | J4, J6 | 250 V, 3 A with 22 AWG; holes 0.7 mm on a 2.0 mm pitch, boss hole 1.1 mm at 1.5 and 1.7 mm from pin 1, body 5.3 mm deep and 7.7 mm high: source of `scripts/gen_footprints.py` |
| [Micromotors-E192-gearmotor-datasheet.pdf](datasheets/Micromotors-E192-gearmotor-datasheet.pdf) | Robot motors, E192.12.18 and E192.12.25 | Ratios 18.33 and 25; no load 218 and 160 rpm; at maximum torque (60 and 90 Ncm) 1.65 and 1.75 A; typical values, +/- 10 %. No stall current |
| [ECO-WORTHY-battery-12V-30Ah-LiFePO4.pdf](datasheets/ECO-WORTHY-battery-12V-30Ah-LiFePO4.pdf) | Robot battery (in Italian) | 12.8 V, 30 Ah; charge cut-off 14.6 V, discharge cut-off 10 V; 30 A maximum discharge, 15 A recommended charge; 25 mohm; BMS, no low temperature charge protection |

## Manuals and application notes (`manuals/`)

| File | Part | Checked for |
|---|---|---|
| [Sabertooth2x32-user-manual.pdf](manuals/Sabertooth2x32-user-manual.pdf) | Sabertooth 2x32 | 5 V output 4.85-5.15 V, 1 A; S1 = RX, S2 = TX (3.5 V out); serial DIP switches 4-6; emergency stop on A1/A2; serial timeout |
| [Sabertooth-packet-serial-reference.pdf](manuals/Sabertooth-packet-serial-reference.pdf) | Packet Serial protocol | Set command (keep-alive, shutdown, timeout), replies |
| [Sabertooth2x32-quick-start.pdf](manuals/Sabertooth2x32-quick-start.pdf) | Sabertooth 2x32 | Wiring |
| [AN2606-STM32-system-bootloader.pdf](manuals/AN2606-STM32-system-bootloader.pdf) | STM32 ROM bootloader, Rev 71 | Table 118 (STM32G47xxx/48xxx). UART ports: USART1 PA9/PA10, USART2 PA2/PA3, USART3 PC10/PC11, 8 data bits, even parity. The TX pins, PC10 included, are listed as push-pull outputs; SPI2 puts a pull-down on PB13 (CAN TX here) |
| [AN2867-STM32-oscillator-design-guide.pdf](manuals/AN2867-STM32-oscillator-design-guide.pdf) | STM32 oscillator design | Crystal gain margin and load capacitors |
| [AN5093-STM32G4-hardware-guide.pdf](manuals/AN5093-STM32G4-hardware-guide.pdf) | STM32G4 hardware design | Supply, VREF+ and stray capacitance (2 to 7 pF) |

## Not included

The generic resistors and ceramic capacitors: their values and ratings come from JLCPCB's part data.
