# Datasheets and reference documents

PDFs in this folder, and links to the documents that could not be downloaded from the design workspace
(its network only reaches package registries and GitHub). Download the linked PDFs into this folder to
complete the set.

## In this folder

| File | Part | Checked for |
|---|---|---|
| [STM32G473-datasheet-DS12712.pdf](STM32G473-datasheet-DS12712.pdf) | STM32G473 (same LQFP64 pinout and I/O limits as the G474) | Pin types (FT, FT_c, TT), alternate functions, absolute maximum ratings, injection limits, power scheme (figure 17), PC13-PC15 note, UCPD dead battery |
| [Sabertooth2x32-user-manual.pdf](Sabertooth2x32-user-manual.pdf) | Sabertooth 2x32 | 5 V output 4.85-5.15 V, 1 A; S1 = RX, S2 = TX (3.5 V out); serial DIP switches 4-6; emergency stop on A1/A2; serial timeout |
| [Sabertooth-packet-serial-reference.pdf](Sabertooth-packet-serial-reference.pdf) | Packet Serial protocol | Set command (keep-alive, shutdown, timeout), replies |
| [Sabertooth2x32-quick-start.pdf](Sabertooth2x32-quick-start.pdf) | Sabertooth 2x32 | Wiring |
| [AMT10-encoder-datasheet.pdf](AMT10-encoder-datasheet.pdf) | AMT102-V | Supply 3.6-5.5 V, 6 mA, output high at least VDD - 0.8 V (so up to VDD), connector order B, 5V, A, X, G |

## To download

| Part | Document | Link | Checked for |
|---|---|---|---|
| STM32G474RET6 | DS12288 datasheet | https://www.st.com/resource/en/datasheet/stm32g474re.pdf | Pin table and alternate functions (cross-checked by `scripts/verify_pinmap.py` on a local copy) |
| STM32 system bootloader | AN2606, section "STM32G47xxx/48xxx devices" | https://www.st.com/resource/en/application_note/cd00167594-stm32-microcontroler-system-memory%20-Boot-mode-stmicroelectronics.pdf | Bootloader ports: USART1 PA9/PA10, USART2 PA2/PA3, USART3 PC10/PC11. The pin table of section 53 was NOT read: check it at bring-up |
| LDL1117S33R | DS12022 | https://www.st.com/resource/en/datasheet/ldl1117.pdf | Pins GND 1, VOUT 2, VIN 3, tab VOUT; ceramic output capacitor; 2.5-18 V input |
| TJA1051T/3 | NXP TJA1051 | https://mouser.com/datasheet/2/302/TJA1051-119511.pdf | Pins TXD 1, GND 2, VCC 3, RXD 4, VIO 5, CANL 6, CANH 7, S 8; VCC 4.5-5.5 V, VIO 2.8-5.5 V; TXD pull-up, S pull-down; 70 mA max dominant |
| SN74LV1T34DBVR | TI SCLS743 | https://www.ti.com/lit/pdf/SCLS743 | Pins NC 1, A 2, GND 3, Y 4, VCC 5; VIH 2.0 V at 5 V supply; 5 V tolerant input |
| SN74LVC1G17DBVR | TI SN74LVC1G17 | https://www.ti.com/lit/gpn/sn74lvc1g17 | Pinout as the LVC1G34 family (NC 1, A 2, GND 3, Y 4, VCC 5): confirm on this datasheet; power-off protection (Ioff) |
| VL53L4CD | ST DS13812 | https://cdn.sparkfun.com/assets/d/b/b/7/c/vl53l4cd.pdf | GPIO1 open drain; 10k pull-ups on XSHUT and GPIO1; XSHUT raised only with AVDD on; I2C pull-up table |
| Pololu VL53L4CD carrier | Product page | https://www.pololu.com/product/3692 | 2.6-5.5 V supply, 25 mA typical, 40 mA peak |
| HC-SR04 | Module datasheet | https://cdn.sparkfun.com/assets/a/8/9/c/a/HC-SR04-33_Datasheet.pdf | 5 V (4.5-5.5 V), 15 mA, trigger at least 10 us, measurement cycle over 60 ms |
| Jetson 40-pin header | NVIDIA application note on the 40-pin header level shifters | https://developer.nvidia.com/jetson-nano-developer-kit-40-pin-expansion-header-gpio-usage-considerations-applications-note | The header signals pass through TXB0108 level shifters: weak drive, no strong pull resistors |

## Not yet checked against a datasheet

AO3401A (P-FET), SMAJ5.0CA (TVS), PESD2CAN, B5819W, the three resettable fuses, the 8 MHz crystal, the tactile
switches and the LEDs: their exact LCSC parts are still marked "verify" in `scripts/design.py`. Pin orders used in
the schematic follow the KiCad library symbols and the usual SOT-23 pinouts; confirm them when the parts are chosen.
