"""The brain board's manual quality checks (cadkit PCB_QUALITY.md M-rules) signed with evidence.

Reviewed 2026-11-29 against the 2026-11-27 netlist (agent/bronner-brain de3e9eaf1, the fold) and the
routed fold20_a_s1 board. Only rules that HOLD are here; the findings on the others are in
docs/brain-board-manual-review.md and stay OPEN until the board changes or the decision is recorded.
brain_board._merged_quality merges this into quality["manual"]."""

MANUAL = {
    # digital group
    "M8": (
        'U1: BOOT0 R7 10k down (CM5 GPIO19 via R233 1k raises it), NRST R6 10k up + C54, PDR_ON to VDD. U17: '
        'S = DATA_SEL R92 100k down (J1 at rest), OE# = FLASH_MODE (U39 push-pull, same +3V3D). U38: S = '
        'FLASH_MODE, OE# GND. U46: S = FLASH_MODE, OE# GND (low = the panel leg to U17, high = the flash leg to U38). '
        'U209/U210/U213: OE GND, S from U214 push-pull; U214 A/B = SEL_PED/SEL_LEV, '
        'R228/R229 4k7 down (0.28 V against a 50k CM5 pull-up, under LVC VIL 0.8 V) = Y0, every switch on '
        'CAN. U39 A = FLASH_SNS, R45/R46 + C49 (3.0 V at 5 V VBUS, D28 holds 0.3 V when ID is low). U40/U41 A'
        ' = FLASH_MODE; their OD outputs each have a pull (R252, R261, R224, R88 down; R236/R237 100k up; R47'
        ' 10k up; RELAY via R5). U35: PORT open = DRP (ZHCSDT2A p.3), CURRENT_MODE GND, ID R42 10k up. U37: '
        "RESET#/PGANG float on internal pull-ups (WCH pin table: 'recommend fully floating when not "
        "resetting'). U36 TPS259470A: EN/UVLO R64/R65 + Q20, OVLO GND (Table 6-1 'do not leave floating'). "
        'U202 STB R203 10k down (IIL max 20 uA = 0.2 V < 0.3 VIO); TXD internal pull-up through U1 reset. '
        'U203 Rs R204 10k. U15 EN R88 down (optical off through reset), U206/U211 EN 100k up, U212 EN = IN. '
        'U16 A0/A1 GND = 0x40. U13/U14 STUSB4500 (2026-12-04): RESET (6), ADDR0 (12), ADDR1 (13) to ground = no pin reset, address 0x28 '
        '(DS12499 table 1, 4.1); CC1DB / CC2DB on CC1 / CC2 = dead-battery Rd (2.2.2); VBUS_EN_SNK is on at attach '
        'from the factory NVM (POWER_ONLY_ABOVE_5V = 0, table 16), '
        'so each port switch closes at attach, at 5 V, with no firmware. U34 '
        'ISO7710F: low on open input + R37 down.'
    ),
    # power group
    "M14": (
        "Isat as the maker defines it. L1, L202 FXL0630-4R7-M: Isat 7.5 A (cjiang 'Isat MAX', ~30 % drop, "
        'sheet p.14 + p.27 note 4; 9.0 typ), Irms 5.5 A (20 C rise). L1 (U5, 1 MHz): dI = 5 x (1 - 5/20) / '
        '(4.7 uH x 1 MHz) = 0.80 A (1.00 A at L -20 %); peak at the 4 A rating 4.4-4.5 A against 7.5 A, and '
        "over U5's HS limit ISC 4.8/5.5/6.2 A (ZHCSKF5C p.6) -- TI's 'ideally' rule (p.21) met. L202 (U205, "
        '400 kHz, buck mode 6.5-21 V in by EN UVLO): output held at 3.69-4.00 A by R313; dI at 21 V = 5.19 x '
        '(1 - 5.19/21) / (4.7 uH x 400 kHz) = 2.08 A (2.6 A at L -20 %); peak 4.0 + 1.3 = 5.3 A vs 7.5 A. '
        "Boost mode only in flash (PC <= 1.5 A in). It does not clear U205's ILIM_AVG 7-9 A / peak 13 A "
        '(C19272254 p.7): a hard short is held by the ISP/ISN loop at 4 A and the alloy-powder core saturates'
        ' softly. L204 APS1513M100F (Bourns SRP1513CA-100M clone): Isat 30 A at 30 % drop (brain.py L4, '
        "Bourns p.1); input capped 6.5 A + dI 2.4 A / 2 = 7.7 A; above U220's cycle limit 86 mV / 4 mR = 21.5"
        ' A max (C77241 p.9). FL1/FL2 are common-mode (DC cancels), 8 A rated to 85 C vs the 5 A contract (TDK ACM90V-701, C87510 p.1; 7 A at 105 C, 5 A at 125 C).'
    ),
    # analog group
    "M22": (
        'Four single TLV9061 on +5V_A, all used: U7/U8/U9 followers, U11 unity inverter about VMID (R17/R18 '
        '100k, C40 10 uF). Input range (SBOS839I p.15): V- -0.1 to V+ +0.1; the input-pair transition is V+ '
        '-1.2 to -1.0 V (p.24), 3.8-4.0 V here. Signals: DAC at OUT_BUF_IN/RING_BUF_IN 1.86 Vpp (R13+R14 into'
        " R15 || R16 || RAB), 1.57-3.43 V, below it; U11's inputs sit at VMID always. The pickup (U8) is "
        'unity gain: peaks above ~1.1 V cross the transition (CMRR 103 -> 87 dB typ) -- accepted, the ADC '
        'clips at 1.5 V peak (0.6 VCC Vpp) anyway. Output swing 20 mV from the rails at 10 k; the jack loads '
        'are >= 10 k through 220 R, a TS-shorted ring is 220 R AC (6.8 mA). GBW 10 MHz, 55 deg at G=+1, SR '
        '6.5 V/us vs 0.19 V/us needed. Capacitive loads: U7/U9 drive the cable and C1/C41 through R9/R20 220 '
        'R. U8 drives C24 into the PCM1808 with no series R, by decision: its input is 60 k with an on-chip '
        "1.3 MHz anti-alias filter (SLES177A p.4, p.19), not a bare sampling cap, and TI's Fig 26 drives "
        "VINL/VINR through the 1 uF alone; C38's far side is R15 || 9.1 k or open (relay energised). U11 "
        "drives R27 + U12 + U9's input (pF)."
    ),
    # M18 -- bronner after the fixes 1328cef67 / 061497bb4 (2026-11-29)
    "M18": (
        'Domains that can be up while another is down: +3V3D (VSTBY, always) vs the CM5 (off in minimal '
        'mode), vs +5V_OPT (the optical board), vs the isolated audio side, vs the unplugged PD ports. CM5 '
        '(datasheet 4.2.1 p.23: no external voltage on any pin while off), every J201/J202 net traced in the '
        'netlist: GPIO25 / GPIO9 reach NRST / SWDIO through BSS138-7-F pass gates Q230 / Q231 -- netlist pin '
        '1 CM5_3V3 (G), pin 2 CM5_MCU_RST / CM5_SWDIO (S, the CM5 side, R330 / R331 10k to CM5_3V3), pin 3 '
        "the _G net (D, the MCU side), against DS30144's SOT23 1 G 2 S 3 D: the body diode conducts CM5 -> "
        'MCU only, and with CM5_3V3 at 0 V the gate is off, so +3V3D reaches no pin. GPIO19 / GPIO8 meet R7 '
        "and PA14's pull-down (0 V); PWR_BUT / nRPIBOOT are 2N7002 drains (Q214, Q217); the hub U37 is "
        'powered through U45 (ON = CM5_3V3); R227 (LED_nACT) is on CM5_3V3; the UI ribbon is CM5_3V3 via '
        "U212; SEL_PED / SEL_LEV 4k7 down; PA9 TX, PA10's pull and the OTG_FS D+ pull-up are held off while "
        'CM5_ON is low (FIRMWARE_NOTES). Optical (TLV320ADC3140 inputs to IOVDD + 0.3 V, C882863 7.1): no '
        "I2C2 pull-ups on this board (J4 contract: the optical board's own IOVDD), U16 on I2C1; SAI / "
        'OPT_EMIT / PF0-PF1 analog until OPT_VBUS_EN and OPT_FAULT_N (FIRMWARE_NOTES). PD ports: each STUSB4500 '
        'has VSYS on +3V3D, so with its socket empty the chip is still powered and its SDA / SCL (6 V absolute, '
        'DS12499 table 20) idle high on the 10k pull-ups; the rev 8 sheet warns the pins pull low only with '
        'neither VDD nor VSYS present, which cannot happen while +3V3D is up. '
        'Audio: crosses only ISO7741 / ISO7740 / ISO7710 and K1; each isolator side is powered by, and '
        'wired only to, its own domain (side 1 +3V3D with U1, side 2 the audio rail with U2 / U3 / U10). '
        'TS3USB221/221A Ioff +-2 uA at VCC = 0 (SCDS220 p.5, SCDS277 p.5); LVC06A / 2G06 / 1G17 '
        'partial-power-down Ioff (SCAS596N p.1; U39 Nexperia 74LVC1G17 Rev. 16 p.1 and p.5-6 Table 7: IOFF '
        '+-2 uA at VCC = 0, input 0 to 5.5 V at any VCC, p.5 Table 6).'
    ),
    # digital group
    "M26": (
        'UART: CM5 GPIO12 = UART4_TX (RP-008180-DS-8 Table 1 p.6; J201.31, Table 4) -> CM5_TX -> R230 -> '
        'MCU_RX -> U1.121 PA10 USART1_RX; U1.120 PA9 USART1_TX -> MCU_TX -> R231 -> CM5_RX -> J201.28 GPIO13 '
        'UART4_RX (DS12110 Table 9 LQFP176 rows). CAN: U1.128 PH13 FDCAN1_TX -> U202.1 TXD; U202.4 RXD -> '
        'U1.129 PH14 FDCAN1_RX; U1.93 PB13 FDCAN2_TX -> U203.1 D; U203.4 R -> U1.92 PB12 FDCAN2_RX (SLLSFS8 '
        'p.3, SLOS346 pin table). SWD: GPIO8 -> R315 -> PA14 SWCLK, GPIO9 <-> R316 <-> PA13 SWDIO. SPI (pot, '
        'through U33 ISO7740 INB/C/D -> OUTB/C/D): PE11 POT_CS -> U10.7 CS, PE12 POT_SCK -> U10.9 CLK, PE14 '
        'POT_SDI -> U10.8 SDI. I2S: PF6 SAI4_SD_B -> U33 INA -> OUTA -> U3.14 DIN; U2.9 DOUT -> U32.11 IND '
        '(side-2 input) -> U32.6 OUTD -> PB2 SAI4_SD_A; PF7/PF8/PF9 MCLK/SCK/FS_B -> U32 INA-INC -> U2/U3 '
        'SCKI/SCK, BCK, LRCK. Optical lanes: SAI_SD1-5 are converter outputs into PE6 SAI1_SD_A, PE3 '
        'SAI1_SD_B, PA0 SAI2_SD_B, PI6 SAI2_SD_A, PD1 SAI3_SD_A; SAI_SCK PE5 / SAI_FS PE4 out. I2C pins: '
        "PB6/PB7 I2C1 SCL/SDA, PH7/PH8 I2C3 SCL/SDA, PF1/PF0 I2C2 SCL/SDA, each to the slave's like-named "
        'pin.'
    ),
    # digital group
    "M28": (
        "Read against the maker's sheet for the LCSC code in fab.py, pad by pad against the netlist: "
        'STM32H743IIT6 C89597 (again since 2026-12-09: restocked, 1,281 at the fab; the STM32H753IIT6 C146558 that stood in for a night is pin for pin the same, H753 datasheet Fig 7 p.52 = DS12110 Fig 9 p.59, KiCad 10 symbols equal on 176 pins and 1,141 alternate functions) (DS12110 Rev 10 Fig 9 p.59 + Table 9 LQFP176 column: 6 VBAT, '
        '14/22/48/61/71/90/102/113/126/135/148/158 VSS, 15/23/36/49/62/72/82/91/ 103/127/136/149/159/172 VDD,'
        ' 29/30 PH0/PH1, 31 NRST, 37 VSSA, 38 VREF+, 39 VDDA, 81/125 VCAP, 114 VDD33USB, 120-123 PA9-PA12, '
        '124 PA13, 137 PA14, 128/129 PH13/14, 166 BOOT0, 171 PDR_ON). TS3USB221RSER C130085 (SCDS220I p.3) '
        'and TS3USB221ARSER C128396 (SCDS277 p.3): 1 1D+ 2 1D- 3 2D+ 4 2D- 5 GND 6 OE 7 D- 8 D+ 9 S 10 VCC; '
        "U17/U38/U209/U213 straight, U210 both pairs on the '-'/'+' swap consistently (LEV_H = D- carries "
        'FLASH_DP and CANB_H). TUSB321RWBR C139392 p.3. U39 74LVC1G17W5-7 C151394 (Diodes DS35124 Rev. '
        '8-2 p.1 Pin Assignments, SOT25: 1 NC 2 A 3 GND 4 Y 5 Vcc, read as an image 2026-12-08; the Nexperia alternate '
        '74LVC1G17GV,125 C6076 has the same five pins, Rev. 16 p.3 Table 3). SN74LVC06APWR C7807 (SCAS596N p.1 PW). SN74LVC2G06DBVR C402162 (SCES307J p.3). TCAN3413 '
        '(SLLSFS8 p.3: 1 TXD 2 GND 3 VCC 4 RXD 5 VIO 6 CANL 7 CANH 8 STB). SN74LVC1G139DCTR C2653260 p.3 (Y0 '
        '= 7 open). CH334P C5373042, SN65HVD230DR, USBLC6-2SC6 C7519: as quality A4 (read 2026-11-18/26).'
    ),
    # digital group
    "M39": (
        "Quality 'unconnected' record read pin by pin. U1: 83 unused GPIO with no pad; RM0433 reset state is "
        "analog mode, and firmware keeps them analog (ST AN4899's low-power treatment), as optical.py M39; no"
        ' spare brought out (SWD + USART1 + the CM5 reach the part); PC14/PC15 (LSE) open. U35 TUSB321: '
        'OUT1/OUT2/DIR/VCONN_FAULT are open-drain outputs, left open; PORT open = DRP by the pin table. U37 '
        'CH334P: DS4 (pins 3-4) open, a downstream port with internal 15k pull-downs (DS3 is U1 second link, 2026-12-07); RESET#/PGANG open on'
        ' internal pull-ups. U39 pin 1 is n.c. (Nexperia 74LVC1G17 Rev. 16 p.3 Table 3). U203 Vref is an output, open (SLOS346). U214 Y0 '
        'output open. U36/U221 TPS259470: FLT, AUXOFF open-drain outputs open, DVDT/ITIMER open = fastest / '
        'default (Table 6-1 permits). U33.7 / U34.7 are NC per SLLSEP4K / SLLSER9E. U13/U14 STUSB4500: pin 3 NC floating (table 1); ATTACH, POWER_OK2, '
        'POWER_OK3, GPIO, A_B_SIDE and ALERT are open-drain outputs left open, as ST fig. 9 draws them. '
        'J1/J2/J7 SBU A8/B8 open (USB 2.0). U5/U212 PG/FAULT and U205 CC/CDC open-drain or '
        'flag outputs open; U205 PG (pin 3) is PG_5V to U1 PG0, open drain, pulled up inside the MCU '
        '(firmware note).'
    ),
    # errata (2026-11-29)
    "M35": (
        'U1 STM32H743: ES0392 Rev 16 read for rev V, and the items this board uses are in brain_board '
        'FIRMWARE_NOTES (FDCAN 2.24.3/4, USART 2.20.3/4, I2C 2.19.3/4/9, ADC injected/dual, TIM 2.16.2, OTG '
        '2.25.6/7, backup domain 2.2.32). Non-ST parts: no maker errata is published for AD8402, AP2112K, '
        'AP2114H, USBLC6-2SC6, CH334P or B0509S-1WR3, so each datasheet was read for usage limits. STUSB4500 (ST): '
        'no errata sheet found; its software guide UM2650 was read for what firmware may and may not send. '
        'AD8402: no power-on preset (p.20); R38/C62 RS reset to midscale, SHDN tied inactive. B0509S: load '
        '10-100 % (R60 1k2 holds the minimum); max capacitive load 1000 uF at 9 V, against C161 4.7 uF + '
        'C162 1 uF; no hot-plug, and its input is a board rail. CH334P: RESET# floats on the internal '
        "pull-up; the 12 MHz crystal is used, not the crystal-free option. CM5: RP1's errata (Raspberry Pi "
        'CM4-to-CM5 transition paper) affects only analogue audio on GPIO18/19. This board uses GPIO19 as a '
        'digital BOOT0 drive, which is unaffected.'
    ),
    # polarity (2026-11-29)
    "M2": (
        'KiCad Diode_SMD / LED_SMD pad 1 = cathode, and CP_Elec pad 1 = +. Each polarised part was checked '
        'net by net in the gen6 netlist against its datasheet marking. '
        'Cathode-band parts: SS34 C8678 (D14/D16/D24, K on VSTBY, OR-ing); SMCJ22A C3015346 (D11/D15, K on '
        'VBUS); SMCJ26A C310042 (D203, K on +24V); SMF24A C169430 (D201, K on VIN_BRAIN); SMF6.0A C178260 '
        '(D25, K on SVC_VBUS); 1N4148WT C917006 (D217, K on BST_BST; D4, K on V5_PRE across the relay coil; D223 / D224, K on the VBUS monitor node P*_VS, A on P*_VBUS); '
        'BAT54WS C124205 (D213, K on SW_GATE from PWR_HOLD; D221, K on EN5 from FLASH_EN_D; D28, K on SVC_ID); '
        'MM5Z10VT1G onsemi C242279 since 2026-12-08 night (was Diodes BZT52C10T C248313; same SOD-523, pin 1 cathode p.4, VZ 9.4-10.6 V p.3) (D208, K on SW_SENSE); BZT52C12T C507911 (D212, K on VIN_BRAIN over the PFET '
        'gate; D20/D21 and D22/D23 anti-series, common anode on P*_GCLAMP). '
        'Numbered pins: PESD2USB5UX C3709087 (D219/D220/D222: pins 1/2 = K1/K2 on the lines, pin 3 = common '
        'anode on GND, sheet p.2). No LED is on this board since 2026-11-30 (owner: debug by test pads or '
        'USB; the CM5 activity line is pad TP208). Since the P-FET port switches: D20 / D22 BZT52C12T-7, K (pad 1) on '
        'P*_VBUS (the P-FET source), A on its gate -- the zener clamps gate-source. '
        'Bidirectional, either way round: LESD5L5.0CT1G (D2/D3/D12/D13) and TPD1E10B06 (D5/D7). '
        'C313/C314 MA50V330M10X12: + on +24V, + side marked by the chamfered base corners (sheet p.2).'
    ),
    # ratings (2026-11-29)
    "M5": (
        'voltage_check.py on the 2026-12-04 netlist (STUSB4500 ports): 1844 pins, 1675 checked, FAIL 0, SUSPECT 0, '
        'UNVERIFIED 0. The 12 FAULT lines are fault-only levels (a shorted conductor), not steady or transient. '
        'Fixed in this review: +5V_A at LP2985 non-A +-4 % (SLVS522O p.5: 5.20 / 5.36 V); VIN_BRAIN at the '
        'port clamps D11/D15 SMCJ22A (27.8 V at most at 4.3 A), since R112 4 mR ties it to VIN_BUS, so L202 FXL0630 '
        '(VW 30 V max, cjiang p.14) holds; ISO9_RAW 10.8 / 11.5 V against the YLPTEC sheet (+-15 % envelope, '
        '+-1.2 % line, 0.03 %/C: 10.6 V worst); +3V3_HUB seeded; R41 (C871499, 200 V), Q230/Q231 (BSS138 '
        '50 V / 20 V) and Y2 now rated. Caps: C92/C93 22 uF 35 V on VIN_BUS at 27.8 V peak (79 %), 21 V '
        'steady (60 %); every 50 V part <= 75 %. Currents: J1/J2 and FL1/FL2 5 A against the 5 A contract (at their rating); R112 '
        '0.26 W at 8 A; F203 1.70 / 3 A; J240 1 A per contact against 0.5-0.75 A per way. F201 (4 A) carries '
        'the CM5 input and limits a soft fault; it opens only at 10 A (JDT p.2), so a hard U205 short is '
        "the chargers' OCP. The description now says so."
    ),
    # verified 2026-11-30 against the k22 board and netlist (five reviewers, one per group)
    "M6": (
        'Measured on k22/pre_bleedfix.kicad_pcb (pcbnew, pad-to-pad path of each net; DP / DM mm, skew, '
        'vias). USB 2.0 high-speed pairs, all 0.2 mm wide (0.166-0.2 at pad necks), budget 8.3 mm: GADGET '
        '(J202 -> U46) 37.97 / 38.01, skew 0.04, F.Cu only, no via. GADP (U46 -> U17) 115.93 / 117.77, skew '
        '1.84, F.Cu 24.2 / 22.2 + In2 91.7 / 95.6, 4 / 4 vias (F>In2 at (142.50,66.35) / (144.00,65.60), '
        'In2>F (115.23,82.20) / (115.84,82.80), F>In2 (99.60,83.75) / (99.59,84.60), In2>F (50.60,94.55) / '
        '(49.74,94.75)). GADS (U46 -> U38) 18.14 / 18.39, skew 0.25, F.Cu, no via. USBA (FL3 -> U17) 12.51 / '
        '10.77, skew 1.74, F.Cu, no via. USBB (FL4 -> U17) 27.96 / 27.73, skew 0.23, F.Cu 12.5 / 13.8 + In2 '
        '15.4 / 13.9, 2 / 2 vias. HUBU (J202 -> U37) 43.31 / 48.08, skew 4.77, F.Cu 34.3 / 37.8 + In2 9.0 / '
        '10.3, 2 / 2. HUB2 (U37 -> U38) 23.52 / 21.89, skew 1.63, F.Cu, no via. SVC (U38 -> J7) 18.65 to B6 /'
        ' 24.58 to A7, skew 5.93 on the main path (2.05 on total copper), F.Cu + 16.6 / 15.7 In2, 2 / 2 layer'
        ' changes (+2 on DP for the A6-B6 bridge at the receptacle). USBA_J (FL3 -> J1) 20.18 / 18.09, skew '
        '2.09, F.Cu + 1.2 / 1.1 In2, 2 / 2. USBB_J (FL4 -> J2) 19.66 / 17.86, skew 1.80, F.Cu, no via. Whole '
        'lanes, skews added as if all one sign: CM5 -> J1 5.7 mm, -> J2 3.9, -> J7 6.2, hub -> J7 7.6, all '
        'under 8.3 mm (55 ps of a 2,083 ps bit). Full speed only (12 Mbps, budget 60): MCU 95.23 / 96.62, '
        'skew 1.39, 3 / 3 vias; FLASH 84.06 / 56.27, skew 27.8, 6 / 9 vias. Reference: every high-speed pair '
        'is on F.Cu and In2 only; both face the In1 GND plane (one island, 12,412 mm2; In4 the same), so a '
        'F.Cu <-> In2 change keeps its return plane and needs no stitching via; the nearest GND via to each '
        'change is 0.85-4.4 mm. In1 is open under the pairs only at via and pin antipads (0.5 mm zone '
        "clearance): longest run 4.1 mm (SVC_DP at J7's A6-B6 bridge), 3.0 mm (HUBU_DM), 2.9 mm (HUB2_DP), "
        'under 2.3 mm on GADP -- holes the return passes round, no slot is crossed. In2 runs over In3 pours '
        'for 10.5 of 92 mm (GADP: +5V_OPT, V5_PRE) and 3.6-7.2 mm (SVC: V5_PRE), and along an In3 track only '
        'at FLASH_MODE (5-8 mm, a static level). Edge rate: only these pairs matter (480 Mbps, about 0.5 ns '
        'edges); SAI / SPI are 12.288 MHz at most (81 ns a bit) and are not match groups. Impedance, by '
        'decision: stack-up ordered by name JLC06161H-3313, no impedance control (order_options); 0.2 / 0.2 '
        "mm is about 77-81 ohm on F.Cu (IPC microstrip formula 77, the earlier review's field solve 81) and "
        "about 98 ohm on In2 (that field solve, not re-derived), against USB 2.0's 90 ohm +-15 % -- the F.Cu "
        'figure is at the low edge and is accepted for a first board; USBA, HUB2 and USBA_J run as two '
        'separate tracks over In1 (median 0.55-1.3 mm apart), about 2 x 43 ohm. First board: high-speed '
        'enumeration of the gadget port on J1 and J2 (about 190 mm, two switches and a choke) and of the '
        'service port.'
        ' After the display re-route (R325 / R326): UI_SCLK_R runs beside GADP_DP on In2 for 6.4 mm at a 0.19 mm gap and '
        'UI_SDIN beside HUBU_DP for 1.6 mm -- a display SPI line behind 33R coupling onto one leg, accepted.'
    ),
    "M7": (
        'Power ICs, final netlist k22/output_board.net pin by pin against each sheet. U5 LMR33640DDDAR '
        '(C1852154, ZHCSKF5C pin table p.4: 1 PGND 2 VIN 3 EN 4 PG 5 FB 6 VCC 7 BOOT 8 SW): R11 100k / R12 '
        "24k9 = TI's 5 V pair (Table 9-2 p.20, VREF 0.985 / 1 / 1.015 p.6) -> 5.02 V; EN on VIN ('can be "
        "connected directly to VIN'); L1 4.7 uH against the table's 3.3 uH at 1 MHz; C4 100 nF BOOT, C63 1 uF"
        " VCC; CIN C2 + C17 2 x 10 uF 50 V 1206 (>= 10 uF, p.22) at 3.7 / 3.2 mm; PG open ('can be left "
        "open'). Deviation stated: TI's 'small case size 220-nF' HF capacitor (p.22) is two 100 nF 50 V 0402,"
        ' C3 1.9 mm and C18 3.2 mm from pin 2. U6 AP2112K-3.3 (C51118): EN on IN, 1 uF ceramic in / out '
        '(p.1), C58 at 1.4 mm. U21 AP2114H-3.3 (C150716): fixed, no EN, C151 / C152 10 uF at 2.7 / 2.8 mm '
        "('stable with 4.7 uF', p.1). U31 LP2985-50 (C74511, SLVS522O p.3): ON/OFF on VIN, BYPASS C163 10 nF "
        "C0G, CIN C162 at 1.9 mm, COUT C7 / C164 at 4.2 / 4.6 mm (both 'within 1 cm', p.12-13). U30 "
        'B0509S-1WR3 (C5369463): 4.5-5.5 V in, 111 / 12 mA, max 1000 uF (p.1), C160 / C161 4.7 uF; the 12 mA '
        "minimum is R60 1k2 (7.5 mA) plus the audio side's static draw -- open_items records the first-board "
        'measurement. U13 / U14 STUSB4500QTR (C2678061, ST DS12499 fig. 9 p.25 + table 1 p.4), value for value where the '
        'figure gives one: VREG_1V2 / VREG_2V7 1 uF each (C81 / C82, C87 / C88; 2.2.13, 2.2.15); VBUS_VS_DISCH through '
        'R73 / R78 470R, D223 / D224 and C334 / C335 as the peak hold, R70 / R75 1k to the pin (R1, D4, '
        'C4, R4); CC1DB / CC2DB on CC1 / CC2; ADDR0 / ADDR1 and RESET to ground (the figure uses 100k; a direct tie '
        'is what table 1 allows); EP + pin 10 GND. Ours, beyond the figure: VSYS on +3V3D with C83 / C89 100 nF '
        '(table 21: 3.0-5.5 V) so the chip of an empty port stays on its bus; DISCH through R335 / R336 4k7, not 1k (4.5 mA '
        'against 500 mA, 94 mW for the 288 ms pulse); the gate network is sized for this P-FET -- VBUS_EN_SNK through '
        'R71 / R76 5k1 with R72 / R77 49k9 and D20 / D22 12 V gate-source, where the figure has 22k / 100k and no '
        'zener on a 20 V-gate FET; R74 / R79 10R ahead of the VDD cap C330 / C331 2.2 uF 50 V 0805 (the figure ties VDD '
        'to VBUS with 1 uF; the RC keeps a hot-plug ring off a 28 V pin). '
        "U15 / U206 / U211 / U212 TPS2553 (C55266 p.4): RILIM "
        '15k / 49k9 inside 15-232 k, EN defined (R88 down, R236 / R237 up, U212 on IN), IN >= 0.1 uF. U18 / '
        'U19 / U43 LM74700 (C2941042 p.3, p.5): VCAP 100 nF to ANODE, EN on ANODE (U43: SVC_ID), GATE to the '
        'FET. U36 / U221 TPS259470A (C3662799 p.4, p.7-8): U36 EN/UVLO 1.80 V from R64 / R65 (rising '
        '1.183-1.223 V, <= 5 V), OVLO GND, R43 2k74 inside 549-6650 R; U221 EN5 <= 3.95 V at 21 V, OVLO R319 '
        '374k / R320 100k = 5.69 V with the pin at 1.09 V (0.5-1.5 V range), R321 750R = 3.96 / 4.45 / 4.84 '
        'A, AUXOFF R324 100k up, C329 1 uF at IN. U42 / U45 TPS22918 (C131941 p.3): ON driven (R47 10k up / '
        "CM5_3V3), CT open, QOD open (U42) or on VOUT (U45). U205 TPS552892-Q1 (the commercial part's sheet "
        'C19272254, ZHCSRE2A p.3-7): MODE GND, DITH/SYNC GND, EXTVCC on VCC, FSW R312 49k9 = 400 kHz, R210 '
        '100k / R211 30k1 = 5.19 V (VREF 1.188-1.212), R313 13 mR at 48 / 50 / 52 mV = 3.69 / 3.85 / 4.00 A, '
        "VCC C219 10 uF ('more than 4.7 uF') at 2.3 mm, BOOT 100 nF each, L202 4.7 uH inside 1-10 uH and over"
        ' 1.2 / fSW = 3.0 uH (p.25), EN/UVLO R212 / R213 = 6.53 V, R314 10k + C324 15 nF + C325 22 pF by eq. '
        "24-26. PG_5V goes to U1 PG0 with no resistor: the MCU's internal pull-up is the pull-up. U220 "
        'LM5122MHX (C77241, SNVS954H p.5-6, 20-pin column; p.36-42 example): OPT GND, MODE open (0.15 V '
        'default = diode emulation), SYNCOUT open, RT R300 36k5 = 250 kHz, UVLO R301 49k9 / R302 18k2 = 4.49 '
        'V with 0.5 V hysteresis, FB 50.725k / 2k67 = 24.0 V, R309 4 mR, 100R / 100 pF sense filter, R307 '
        '100k slope, R306 68k1 + C302 22 nF + C303 330 pF, C300 100 nF SS, C301 470 nF RES, VIN R308 3R + '
        'C297 470 nF, VCC C298 10 uF at 2.3 mm. TI asks 2.2-4.7 uF at VIN below 8 V in (p.38): the boost is '
        'not run under a 9 V contract (FIRMWARE_NOTES). U16 INA226 (C49851 p.3-4): A0 / A1 GND, VS +3V3D, IN+'
        ' VIN_BUS, IN- and VBUS VIN_BRAIN across R112, 40 V inputs. U215 TLV6700DDC (C2868382 p.3: 1 OUTA 2 '
        'GND 3 INA+ 4 INB- 5 VDD 6 OUTB): R239 649k / R245 10k = 26.4 V, OUTB on BST_UVLO. Analog / audio / '
        'clock share, each read pin by pin against k22/output_board.net and the cached sheet (2026-11-30). U2'
        ' PCM1808PWR (SLES177A p.5 pin table, p.14 Tables 2 / 3, p.19 circuit + notes, p.20): 1 VREF, 2 AGND,'
        ' 3 VCC +5V_A, 4 VDD +3V3_A, 5 DGND = AGND (one net, joined under the part, p.19); MD0 / MD1 / FMT '
        '(10 / 11 / 12) to AGND = slave, 256 / 384 / 512 fS autodetect, I2S 24-bit; 6 SCKI = I2S_MCK_ISO, 7 '
        'LRCK / 8 BCK / 9 DOUT on U32, which runs from the same +3V3_A as VDD (VIH 2 V to VDD, p.3); VINL + '
        "VINR (13, 14) both on ADC_IN through C24 1 uF (TI's 1 uF, p.19 note 1; two 60 k inputs in parallel ="
        ' 5.3 Hz); VCC, VDD, VREF each 0.1 + 10 uF (C13 / C21, C22 / C23, C19 / C20; p.19 notes 2, 3). U3 '
        'PCM5102APWR (ZHCSA60C p.5 pin table, p.26 Fig 33, p.28 Table 12): 1 CPVDD / 8 AVDD / 20 DVDD on '
        '+3V3_A with 0.1 + 10 uF each (C26 / C27, C14 / C25, C28 / C29); 2-4 CAPP-CAPM C32 2.2 uF, 5 VNEG C33'
        ' 2.2 uF, 18 LDOO C30 100 nF + C31 10 uF; 3 / 9 / 19 grounds; DEMP (10), FLT (11), FMT (16) to AGND ='
        ' no de-emphasis, normal filter, I2S; XSMT (17) to +3V3_A (p.16: tie to AVDD when unused); 12-15 SCK '
        '/ BCK / DIN / LRCK from U32 / U33; outputs 470 R + 2.2 nF C0G (R13 / C34, R23 / C45; p.8 note 3) '
        'into 14.7-15.3 k (R14 10 k + R15 10 k || 9.1 k) against 1 k minimum (p.6). U7 / U8 / U9 TLV9061IDBVR'
        ' followers (1 OUT tied to 4 IN-), U11 inverter R26 = R27 10 k 0.1 % about VMID; 2 V- AGND, 5 V+ '
        '+5V_A (SBOS839I p.6 pin table, SOT-23 column), each with its own 100 nF 1.4-2.1 mm from pin 5. U12 '
        'TS5A3159DCKR (SCDS174C p.3: 1 NO, 2 GND, 3 NC, 4 COM, 5 V+, 6 IN): NO RING_GAIN, NC INV_OUT, COM to '
        "U9.3, IN = JACK_MODE_ISO; VIH 2.4 V at 5 V (p.4) against U34's 3.3 V output. U10 AD8402ARZ10 (Rev E "
        'p.12 Fig 7 / Table 8): 1 AGND and 5 DGND on AGND, 6 SHDN and 11 VDD to +5V_A, 10 RS on R38 100 k / '
        'C62 100 nF (midscale at power-on), 7 / 9 / 8 CS / CLK / SDI from U33, 13 / 14 (A1 / B1) OUT_BUF_IN '
        'to VMID with 12 W1 to U7.3, 3 / 2 (A2 / B2) RING_BUF_IN to VMID with 4 W2 to U12.1; VIH 2.4 V at 5 V'
        ' (p.4) against 3.3 V isolator outputs, at the cost of the TTL-level supply current (0.9 typ / 4 mA '
        'max, p.4). The 8-12 k track (p.4) lies across R16 / R22, so C39 / C42 (now 10 uF) see 9.1 k = 1.75 '
        'Hz (1.5-2.2 Hz) and the DAC arrives at 0.313 x 5.94 = 1.86 Vpp. U32 ISO7741DBQR / U33 ISO7740DBQR '
        '(ZHCSF48F p.6 drawings, p.7 pin table): 1 / 16 VCC1 / VCC2, 2 / 8 GND1, 9 / 15 GND2, U32 3-5 INA-INC'
        " = MCK / CK / WS out on 14-12, 11 IND = the ADC's data back out on 6; U32.7 EN1 to +3V3D, pin 10 EN2"
        ' to +3V3_A on both, U33 3-6 in, 14-11 out, 7 NC. U34 ISO7710FDR (ZHCSFQ7B p.3, D package: 1 / 3 '
        'VCC1, 2 IN, 4 GND1, 5 GND2, 6 OUT, 7 NC, 8 VCC2; F = low default, p.16-17) with R37 100 k down on '
        'its input. One 100 nF per isolator supply pin, 1.3-2.0 mm away on F.Cu (C165-C170). K1 G6K-2F-Y DC5 '
        '(Omron sheet C47190 p.3 coil table, p.6 terminal drawing): 21.1 mA, 237 ohm, must-operate 80 % = 4.0'
        " V against V5_PRE 4.75 V minimum (brain_board.py EN / UVLO note; the power group's rail); coil 1 (+)"
        ' V5_PRE, 8 (-) to Q1; at rest 2-3 and 7-6 closed, so NC 2 / 7 = DIRECT_AC, COM 3 / 6 = AUDIO_SEL / '
        "RING_SEL, NO 4 / 5 = DAC_ATT / RING_ATT: de-energised is direct; the footprint's pads sit 1-4 / 8-5 "
        'with the 3.2 mm coil gap as drawn. Q1 AO3400A (C20917 p.1-2: 48 mohm max at VGS 2.5 V, Vth 1.45 V '
        'max): gate 3.3 V x 100 k / 102.3 k = 3.2 V through R54 2k2 + R5 100 R, R36 100 k holds it off in '
        'reset, U41.6 (open drain) clamps RELAY in flash mode; D4 1N4148WT cathode to V5_PRE. Crystals Y1 / '
        "Y2 are under M24; the isolated supply (U30 / U31 / U6) is the power group's. Digital ICs, final "
        'netlist k22 + pre_bleedfix board. U1 STM32H743IIT6 (DS12110 Rev 10): 14 VDD pins each with a 100 nF '
        '1.8-2.1 mm (centres) away (C120-C133, C139 at VBAT pin 6, C140 at VDDA/VREF+ 38/39, C137 + C141 1 uF'
        ' at VDD33USB 114), bulk C138/C152 10 uF; VCAP1/VCAP2 (81/125) C134/C135 2.2 uF 0805 (Table 25 p.107:'
        ' 2.2 uF +-20 %, ESR < 100 mOhm); routed VCAP1 12.6 mm, 2 vias, 26 mOhm of copper (re-laid on B.Cu, '
        'was 96), VCAP2 11.6 mm, 2 vias, 28 mOhm; PDR_ON 171 on VDD; BOOT0 R7 10k down; NRST R6 10k + C54 100'
        ' nF (p.145 Fig 23; C54 is 18.7 mm / 4 vias from pin 31, not re-placed); HSE Y1 25 MHz CL 10 pF '
        '(C403946 p.4) with C15/C16 12 pF = 6 pF + pin and track, crystal 4.2-6.0 mm from pins 29/30, no via.'
        ' U46 (new) / U38 / U17 TS3USB221RSER (SCDS220I p.3 pins, p.12 Table 1): VCC +3V3D (2.3-3.6 V), one '
        '100 nF each 1.5-1.7 mm from pin 10 (C333 on 1.49 mm of 0.55 mm track, C55, C117); U46 OE# pin 6 GND,'
        ' S pin 9 FLASH_MODE, 1D = GADP (to U17), 2D = GADS (to U38), D = GADGET (to J202); U38 OE# GND, S '
        'FLASH_MODE; U17 OE# FLASH_MODE, S DATA_SEL (R92 100k down). U209/U210/U213 TS3USB221A: VCC +3V3D, '
        'C237/C238/C262 at 1.5 mm, OE# GND, S from U214. U35 TUSB321: VDD V5_PRE (4.5-5.5 V, p.4), C48 1.5 '
        'mm, R41 900k 0.1 % SVC_VBUS to VBUS_DET (RVBUS 891/900/909 k, p.6), PORT open = DRP, CURRENT_MODE '
        'GND, ID R42 10k to VDD. U37 CH334P (WCH V2.91): V5 and VDD33 both on +3V3_HUB (p.26: tie V5 and '
        'VDD33 to an external 3.3 V), C52 100 nF 2.3-2.8 mm + C53 1 uF shared by the adjacent pins (pin table'
        ' p.4: 1 uF / 0.1 uF), Y2 12 MHz with no external capacitors (p.26: about 16 pF inside XI and XO), Y2'
        ' 6.5-8.4 mm from pins 1/2. U45 TPS22918: VIN +3V3D C332 1 uF, ON = CM5_3V3 (never floating: R225 + '
        'R226 to GND), QOD on VOUT, CT open (p.3: can be left floating). U39/U40/U41/U214 LVC logic on +3V3D,'
        ' 100 nF each at 1.4-1.8 mm (C56, C57, C61, C261). U44 USBLC6-2: pin 5 V5_PRE with C68 100 nF 1.8 mm '
        'away, both pads of each I/O on SVC_DP / SVC_DM. U202 TCAN3413: VCC 3.0-3.6 V and VIO 1.7-3.6 V '
        '(SLLSFS8 p.4) both +3V3D, one C233 100 nF 3.4-3.6 mm from pins 3 and 5 (p.29), STB R203 10k down. '
        'U203 SN65HVD230: C234 2.0 mm, Rs R204 10k = 15 V/us slope control (SLOS346 p.2), Vref open. '
        'Q230/Q231 BSS138 pass gates: gate CM5_3V3, source the CM5 side with R330/R331 10k. J201/J202 (CM5, '
        'RP-008180-DS-8 Rel 4 Table 4 PDF pp.18-23): 5V on 77-87 odd, GPIO_VREF 78 tied to CM5_3.3V 84/86 as '
        'the table requires, every GND pin on GND, USB_OTG_ID 101 open = device.'
    ),
    "M9": (
        "Programming: the normal path is M43's (CM5 -> USART1 ROM loader, or SWD from the CM5). For dead "
        'hardware, 1.5 mm bare pads on F, measured on the routed board: TP1 SWDIO (125.98,111.10), TP2 SWCLK '
        '(131.84,91.90), TP3 NRST (113.08,75.30), TP4 GND (127.38,82.50), TP5 +3V3D (129.08,84.70), TP6 BOOT0'
        ' (131.48,83.20), TP207 nRPIBOOT (140.60,92.30); nearest other pad 0.73-1.91 mm. They span 19 x 36 mm'
        ' and are reached with flying leads, not one probe site, by decision (recovery only). Silk prints the'
        ' references only: the signal names of TP1-TP6 and JP201 have no free silk site (decision); the '
        'names are in quality silk_labels and this record. Rails: no dedicated pads, by decision -- each rail'
        ' is metered at its largest F-side pad (KiCad mm): VIN_BUS D24.2 (78.7,117.1) 1.8 x 2.5; VIN_BRAIN '
        'C201.1 (133.7,145.7); VIN_SW C292.1 (146.2,136.0); VSTBY D16.1 (71.2,127.0); V5_PRE L1.2 '
        '(110.9,139.2) or R98.1 (126.7,51.5); +24V C313.1 (151.0,142.0); +24V_LED F203.2 (108.2,125.4); '
        '+24V_RIB F204.2 (121.3,124.5); +5V_BB C222.1 (84.1,129.9); +5V_RAW R313.2 (89.0,133.7); +5V_CM5 '
        'C224.1 (144.0,90.0); +5V_OPT C119.1 (78.8,107.9); +3V3D TP5; SVC_VBUS R41.1 (106.5,63.0); PA_VBUS / '
        'PB_VBUS C80.1 (48.6,103.1) / C86.1 (47.8,115.6); V5_ISO C160.1 (88.0,85.2); ISO9 C162.1 (69.0,88.6);'
        ' +5V_A C21.1 (83.2,55.5); +3V3_A C9.1 (56.6,84.3); 0402 pads only for CM5_3V3 C247.1 (112.0,128.3), '
        '+3V3_UI C246.1 (115.2,128.3), +3V3_HUB C52.1 (144.5,75.5), +5V_BUSB_PED / _LEV C239.1 (94.9,116.1) /'
        " C240.1 (124.2,119.4). Ground for a clip: J7's shell, four plated GND pins at (112.68 / 121.32, "
        '63.65 / 67.83); AGND at R60.2 (75.9,86.0). MCU_TX / MCU_RX are probed at R231 / R230. U16 (INA226) '
        'reports VIN in firmware once the MCU runs.'
    ),
    "M10": (
        'Measured on the routed board (pad edge to pad edge, and track length). J1 / J2 data: LESD5L5.0C '
        'clamps on the connector side of the common-mode chokes (nets *_J), returning to PA_GND_J / PB_GND_J:'
        ' D2 5.8 mm from J1.A6 (13.9 mm of track), D3 5.1 mm from A7 (12.6); FL3 is 6.7-7.2 mm of track '
        'beyond them. D12 5.7 mm from J2.A6 (6.7 mm of track), D13 10.6 mm from A7 (12.7); FL4 6.2-13.5 mm '
        'beyond. Nothing but track between pin and clamp. Clamp ground to the receptacle: D3.2 2.4 mm on F.Cu'
        " to J1.A1/B12, D2.2 3.7 mm to J1's shell pin, D12.2 6.1 mm and D13.2 12.0 mm to J2.A1/B12 (0.2 mm "
        "track, mostly In3) -- D13's return is long (about 10 nH), accepted: the clamp still stands ahead of "
        'FL4 and U17. J1 / J2 VBUS: D11 / D15 SMCJ22A 7.0 / 11.7 mm from A9 (pad centres, run k41; the SMC body sits no nearer); C94 / C95 100 nF are nearer (2.9 '
        '/ 3.5 mm) by decision -- an 8 kV 150 pF discharge lifts 100 nF by 12 V on a 50 V part. CC1 / CC2 of '
        'J1 / J2 (the STUSB4500 pins themselves: Rd inside, 22 V rated, 3 kV HBM, DS12499 table 20; ST fig. 9 adds an ESDA25W there, not fitted) and of J7 (TUSB321, 7 kV HBM, C139392 '
        'p.4): no clamp, by decision. J7: VBUS clamp D25 SMF6.0A 2.3 mm from A4, ahead of C51 (4.6 mm); data '
        'array U44 USBLC6-2SC6 flow-through, 2.2-4.0 mm from the four data pins. J5: D5 / D7 TPD1E10B06 on '
        'OUT_BLOCKED / RING_BLOCKED inside the DC blocks (phantom guard, recorded). J8: no clamp, inside the '
        'enclosure. J240 (internal ribbon): PESD2USB5UX D219 / D220 / D222 at the bus switches; the field '
        'clamps are on the connector board. Power input: a USB-C plug cannot be reversed; each port has its '
        'STUSB4500-driven P-FET switch (Q4 / Q5) and an LM74700 ideal-diode OR FET (Q6 / Q7; Q8 for the service port), so '
        "no port back-feeds another; F201 4 A after VIN_BRAIN; the service port's 5 V out is the TPS259470A "
        "eFuse U36 (reverse-blocking), the optical board's is U15 TPS2553."
    ),
    "M15": (
        "U5 LMR33640 at 1 MHz / 5 V: TI's table asks 2 x 22 uF minimum, 3 x 22 uF typical (ZHCSKF5C Table 9-2"
        " p.20), as EFFECTIVE capacitance (p.19; TI's own example de-rates 10 % for bias, p.22). Fitted C5 / "
        "C6 / C64 3 x 22 uF 25 V X5R 1206 (C12891), 6.6-8.8 mm from L1: the bank meets TI's minimum (39.6 uF)"
        " while each part keeps 60 % at 5 V, one fifth of its rating. ACCEPTED LIMIT: Samsung's curve for "
        "C12891 could not be read (LCSC's PDF is the general catalogue, Samsung serves the curve by script "
        'only), so 60 % is a class figure -- measure one part at 5 V bias on the first board. Dropout 150 mV '
        'at 1 A (p.8): at a 9 V or higher contract the input is >= 8.5 V. U21 AP2114H: stable with 4.7 uF '
        'ceramic (C150716 p.1), C152 10 uF 25 V 0805 at 3.3 V; input V5_PRE 5.02 V - 1.2 R x 0.66 A = 4.23 V '
        'against 3.3 V + 0.50 V (750 mV max at 1 A, p.12, scaled). U6 AP2112K: stable with 1 uF (C51118 p.1),'
        " 5 x 10 uF on +3V3_A, 1.9 V of headroom. U31 LP2985-50: minimum 2.2 uF, 'can be increased without "
        "limit', ceramics 'as low as 5 mOhm' (SLVS522O p.12-13), Fig. 20 (p.10, read from the page image) "
        'stable from about 4 mOhm to about 0.5 Ohm above 30 mA; fitted C7 10 uF through 3.7 mm of 0.2 mm '
        'track (9 mOhm) and C164 4.7 uF through 7.5 mm (18 mOhm), measured on the routed board: 6 mOhm of '
        "copper alone before the capacitors' own ESR -- inside the range, close to its floor (bring-up: a 10 "
        '-> 80 mA step on +5V_A shows no ringing). Input C162 10 uF 25 V 0603 at 1.9 mm (>= 1 uF needed; '
        'about 2 uF at 9-10 V, class figure); 9 V in less 2R2 x 0.12 A against 5.2 V + 0.28 V dropout. U205 '
        'TPS552892: COUT 4 x 22 uF 25 V 1206 inside 10-1000 uF effective, CIN 2 x 10 uF 50 V 1206 inside '
        '4.7-22 uF, L 4.7 uH inside 1-10 uH (ZHCSRE2A p.5); compensation 10k / 15 nF / 22 pF from eq. 24-26 '
        "(p.25-26) at the boost corner, GEA 190 uA/V (p.7), RSENSE 0.055. U220 LM5122: TI's 8.2 network "
        '(SNVS954H p.42) on 2 x 330 uF polymer + 5 x 22 uF. LIMIT, 5 V-only input (low-power mode): V5_PRE is'
        ' 4.05-4.35 V in dropout, so +3V3D regulates only up to about 0.38 A and U30 / U35 sit under their '
        "4.5 V minimum; full load needs a 9 V or higher contract (FIRMWARE_NOTES '5 V ONLY')."
    ),
    "M16": (
        'Cable-fed inputs: J1 / J2 (PD) and J7. A Type-C source applies only vSafe5V at attach, so each rings'
        ' to at most 2 x 5.25 = 10.5 V. J1 / J2: D11 / D15 SMCJ22A on the socket side of FL1 / FL2 (PA_VBUS_J'
        ' / PB_VBUS_J), C80 / C86 10 uF behind the choke; lowest absolute maximum on PA_VBUS is the STUSB4500 '
        'at 28 V (VDD behind R74 / R79 10R + 2.2 uF, VBUS_VS_DISCH behind 470R + 1k, VBUS_EN_SNK behind 55k; DS12499 '
        'table 20), against a clamp of 27.8 V at most at a 20 V live plug (voltage_check) and 10.5 V here, then '
        'the P-FET at -40 V. J7: D25 SMF6.0A 3.6 mm from the socket, C51 4.7 uF 25 V; '
        'U36 OUT min(28, VIN + 21) V (ZHCSL91B p.6), Q8 40 V, U43 65 V (C2941042 p.5). Inrush: Q4 / Q5 close '
        'at attach, at vSafe5V (VBUS_EN_SNK asserted at attach, STUSB4500 table 6 with the factory NVM), into about 97 uF: 1.2 mJ, at most tens of amps through'
        ' the cable, against DMP4015SPS IDM 100 A (C155290 p.2); D14 / D16 / D24 SS34 IFSM 80 A (C8678 p.1). '
        'Q202 (VIN switch): gate-drain C249 470 nF with R250 22k: on the plateau 0.74 mA at 20 V in -> 1.58 '
        'V/ms, 13 ms, into VIN_SW 2 x 22 uF + +24V 5 x 22 uF + 2 x 330 uF + C244 / C322 = 834 uF: 1.3 A, up '
        "to about 2.5 A early in the ramp with the X7R's bias loss; SQD50P06-15L SOA (Vishay 69098 p.4, 10 ms"
        ' / DC line read from the page image) passes 7.5 A at 20 V. DECISION recorded: C249 stays 470 nF; the'
        " connector board's bulk (about 1.2 mF beyond this board) adds 1.6 A per mF at 20 V and is the "
        "connector board's inrush budget. C248 1 uF gate-source holds Q202 off at the 5 V attach (0.32 x 5 V "
        '= 1.6 V). U221: DVDT open, about 16 V/ms x 100 uF = 1.6 A under ILIM 3.96 A min. U15 / U206 / U211 /'
        ' U212 / U36 are current-limited switches. F201 sees only C216 / C217 2 x 10 uF.'
    ),
    "M17": (
        'No ferrite bead is left on the board (netlist: no BLM part). The seat FB1 is a 2R2 1 % 0603 resistor'
        ' (C22939) between ISO9_RAW (U30 out, C161 4.7 uF) and ISO9 (C162 10 uF 25 V 0603, U31 in): an RC, '
        "corner about 7 kHz nominal and about 33 kHz with C162 near 2 uF at 9-10 V, against U30's 250 kHz "
        'switching (YLPTEC p.3) -- no resonance; 0.26 V and 32 mW at the 0.12 A ceiling in a 100 mW part, and'
        ' U31 keeps over 3 V of headroom. FL1 / FL2 (TDK ACM90V-701) are common-mode chokes on VBUS + GND: the DC '
        'cancels in the core, 8 A rated to 85 C against the 5 A contract; their leakage with C80 / C86 is the hot-plug ring of '
        'M16 (10.5 V against 28 V). FL3 / FL4 carry data only.'
    ),
    "M23": (
        'Final board, measured pad to pad. Clamps first: panel ports D2/D3 (J1) and D12/D13 (J2) '
        'LESD5L5.0CT1G 0.5 pF sit on USBx_D*_J, the connector side of the chokes FL3/FL4, in line (stub < 1 '
        'mm), 12.1-12.6 / 6.7-11.4 mm of track from the receptacle pads, returned to PA_GND_J / PB_GND_J with'
        ' the VBUS clamps D11/D15; service port U44 USBLC6-2 2.3-6.0 mm from J7 ahead of U38, D25 SMF6.0A on '
        'SVC_VBUS. No stub on the CM5 OTG pair: GADGET_DP/DM run J202.5/.3 to U46.7/.8 only, 38.0 mm on F.Cu,'
        ' no via; U46 (S = FLASH_MODE, OE# GND, SCDS220I p.12) passes it to GADP (U17, 115.9 / 117.8 mm, F.Cu'
        ' + In2, 4 vias each) when low and to GADS (U38, 18.1 / 18.4 mm F.Cu, no via) when high, so the leg '
        'not in use is behind an open switch (Cio(off) 3-4 pF, p.5). Vias per pair net, equal on both halves:'
        ' GADGET 0/0, GADP 4/4, GADS 0/0, USBA_J 2/2, USBA 0/0, USBB_J 0/0, USBB 2/2, SVC 2/2 on each routed '
        'path (A6/B6 joined through In2), HUB2 0/0, HUBU 2/2; MCU 3/3 is full speed. Stated limit: end to end'
        ' a panel port line is three nets, 6 vias and 185 mm (port A) / 202 mm (port B) through U17 + U46 + '
        'the choke; DP-DM mismatch summed along it is under 1.5 mm; the flash path (GADGET + GADS + SVC, '
        'about 75 mm) is 3.6-5.1 mm DM-long, 25-33 ps. Layer changes are F.Cu to In2.Cu only, both against '
        'the In1 GND plane, so no return changes plane (judge: 0 pair vias switching reference). Pull-ups and'
        ' series resistors are inside the PHYs: H743 OTG_FS (DS12110 p.202 note 2), CH334P 1.5k upstream '
        '(V2.91 p.1), CM5; none fitted. Clocks: Y1 25 MHz +-10 ppm / +-20 ppm over temperature (C403946 p.4) '
        'for full speed; Y2 YSX321SL 12 MHz +-10 or +-20 ppm, +-20 ppm over temperature, +-3 ppm/year (YXC '
        'sheet p.1, read as an image), under +-200 ppm even with the CL variant mismatched, against +-500 '
        'ppm. Pairs P to P: J202.5 USB_P -> U46.7 -> U46.2 -> U17.8 -> U17.1/.3 -> FL3/FL4 1-4 -> A6/B6, and '
        'U46.4 -> U38.3 -> U38.8 -> J7 A6/B6; U46 carries both pairs on the opposite-named channel '
        'consistently (D- channel = DP). VBUS not fed back: J1/J2 are sinks behind LM74700 U18/U19 with Rd '
        '5k1; J7 sources through U36 TPS259470A only while SVC_ID is low (Q20 off) and U43 (EN = SVC_ID) is '
        'off then; U37 is powered through U45 only while CM5_3V3 is up. Decision recorded: no CC-line clamp.'
    ),
    "M25": (
        'Measured on the routed board. Exposed pads on the net the sheet names, vias direct into the In1 / '
        'In4 planes (solid): U5 pad 9 GND, nine filled 0.3 mm vias in the 2.95 x 4.90 pad (ZHCSKF5C 11.1 '
        'items 6 and 8, p.31), paste one aperture 56 %; U220 pad 21 GND, 2 vias (SNVS954H p.6, p.44), paste 4'
        ' windows 76 %; U13 / U14 pad 25 GND, 1 / 2 vias (STUSB4500: the exposed pad is ground, DS12499 table 2; the chip only signals and gates, milliamps, no heat to carry); Q208 / Q209 tab paste 8 '
        'windows 50 %. Tabs: Q208 = BST_SW (drain; 139 mm2 F.Cu island, no via by design), Q209 = +24V (2 '
        'vias 0.45 / 0.5 mm, 146 mm2 on In3), Q202 = VIN_SW (116 mm2 F.Cu island), U21 = +3V3D (pin 2 + tab, '
        '27 mm2) -- none floating, none wrongly grounded. Junctions at 45 C ambient: U5 LMR33640 about 1.3 W '
        'at the 2.57 A V5_PRE budget (1 MHz efficiency curve p.26 read at about 89 %, less L1) x about 35 C/W'
        " (estimate between the sheet's 42.9 JEDEC p.6 and 26-28 at 20 cm2, fig. 9-3 p.25) = 90 C; 2.2 W = "
        "122 C at the 4 A rating, limit 125 (p.24) -- no margin there, so 2.6 A is this board's continuous "
        'figure. U205 TPS552892 about 1.0 W (22 / 14 / 11 mohm, p.7) x 27.5-43.4 C/W (p.6) = 73-88 C. U220 '
        'LM5122 0.58 W (2 x 45 nC x 250 kHz + IBIAS 5 mA at 21 V, C507088 p.2, SNVS954H p.7) x 36 C/W = 66 C.'
        ' Q208 about 0.5 W, Q209 about 0.25 W (2.6 mohm max at a 4.5 V gate, RthJC 1.0, C507088 p.2): about 75 C. Q202 6.5 '
        'A^2 x 15.5 mohm x 1.5 = 0.98 W x about 75 C/W (50 on 1 in2, Vishay p.1) = 119 C of 175. U221 '
        'TPS259470A 4 A^2 x 45 mohm (C3662799 p.8) = 0.72 W x 41.7 (p.7) = 75 C. U15 TPS2553DBV 1.20 A^2 x '
        '135 mohm (C55266 p.4) = 0.19 W x 160 C/W = 76 C, inside the 1.2 A / 125 C row. U21 AP2114H: V5_PRE '
        '5.02 V less R98 1.2 ohm; 0.59 W at 0.58 A, 0.62 W at the declared 0.72 A x 128 C/W (C150716 p.7) = '
        "121-124 C of the 150 C maximum, 97 C at 0.3 A typical. Estimates, not sheet figures: U5's 35 C/W, "
        'the FET and Q202 board resistances, switching losses.'
    ),
    "M27": (
        'Every part on each strap, reset and debug net, read off the final netlist. NRST: U1.31, R6 10k to '
        "+3V3D, C54 100 nF, TP3, R232 1k to Q230's drain; the CM5's GPIO25 (J201.41) is behind Q230 (gate "
        'CM5_3V3, R330 10k to CM5_3V3 on the CM5 side), so an off CM5 loads nothing and an idle one holds its'
        ' side at 3.3 x 35 / 45 = 2.57 V or more (RPD 35k min, CM5 Table 8 PDF p.27) against VIH 0.7 VDD = '
        '2.31 V. BOOT0: U1.166, R7 10k down, TP6, R233 1k to GPIO19 (J201.26). SWDIO: U1.124, TP1, R316 1k to'
        ' Q231 (as Q230, R331 10k). SWCLK: U1.137, TP2, R315 1k to GPIO8 (J201.39) and R334 10k to GND, 1.9 '
        "mm from the pin (the same direction as PA14's own pull-down, so it forces nothing). No LED, no pull "
        'to another rail, no peripheral output on any of them; PA13/PA14 have no other use, PA15 (138) is '
        'open, PB3 (161, SWO) is OPT_EMIT and SWD does not need it (SWO is never enabled). CM5 nRPIBOOT '
        '(J201.93): Q217 drain + TP207 only; PWR_Button (92): Q214 drain only; WL_nDisable, BT_nDisable, '
        'PMIC_Enable, USB_OTG_ID (89, 91, 99, 101) open on their internal pull-ups (Table 4). U214 A/B: GPIO4'
        ' / GPIO7 with R228 / R229 4k7 down and nothing else. U37 RESET#/CDP and PGANG, U35 PORT: no part; '
        'CURRENT_MODE on GND. Condition on the CM5 image: GPIO8 / GPIO7 are SPI0 CE0 / CE1 (CM5 Table 1 PDF '
        'p.12) and SPI0 is used on GPIO10/11, so SPI0 must be enabled without chip selects and '
        'GPIO4/7/8/9/19/25 driven only by the flasher / selector code.'
    ),
    "M34": (
        "Logic is 3.3 V CMOS at both ends: U1, the six USB switches' controls, U39/U40/U41/U214, U202 (VIO) /"
        ' U203, and the CM5 GPIO bank (GPIO_VREF on CM5_3V3; VIL 0.8 / VIH 2.0 V, Table 8 PDF p.26). Levels '
        'where a divider is in the path (H743 VIL 0.3 VDD = 0.99 V, VIH 0.7 VDD = 2.31 V, RPU/RPD 30/40/50k, '
        'DS12110 pp.137-138; CM5 RPU 37/55/86k, RPD 35/55/98k): SWCLK idle against a CM5 pull-up 3.3 x 8.33k '
        '/ (8.33k + 1k + 37k) = 0.59 V worst with R334 10k (it was 0.85-1.88 V without), driven high 3.3 x '
        '7.5 / 8.5 = 2.91 V; NRST low through Q230 + R232 0.48-0.74 V for a 0.1-0.4 V CM5 low; SWDIO high '
        "through Q231's body diode about 2.8 V and PA13's pull-up finishes it, a U1 low reaches the CM5 at "
        'about 0.45 V; BOOT0 from GPIO19 3.0 V against 0.17 VDD + 0.6 = 1.16 V; SEL_PED / SEL_LEV at rest 3.3'
        ' x 4.7 / 41.7 = 0.37 V against LVC 0.8 V. Polarities read in both sheets: TS3USB221 / 221A OE# low ='
        ' on, S low = 1D, S high = 2D (SCDS220I p.12 Table 1); U46 and U38 OE# GND, S = FLASH_MODE (U39 '
        'push-pull, high = a PC on J7): low = U46 1D = GADP to U17 and U38 1D = HUB2, high = U46 2D = GADS to'
        ' U38 2D = the CM5 on J7; U17 OE# = FLASH_MODE (off in flash), S = DATA_SEL low = J1; U214 Y active '
        'low, Y0 unwired, so 00 = every bus switch on 2D = CAN; TPS22918 ON high (U45 = CM5_3V3); TCAN3413 '
        'STB low = normal (R203); TPS259470A EN high when SVC_ID is low; nRPIBOOT and PWR_Button active low '
        'through Q217 / Q214. Pairs: J202.5 USB_P -> SVC / panel D+ and J202.3 USB_N -> D- on every hop (U46 '
        'swaps both pairs onto the other-named channel consistently; CM5 s2.4 PDF p.9: USB 2.0 pairs cannot '
        'be P/N swapped, none is); HUBU_DP U37.12 -> J202.63 USB3-1-DP, MCU_DP U1.123 PA12 -> J202.34 '
        'USB3-0-DP, MCU2_DP U1.95 PB15 -> U37.6 DP3 and MCU2_DM U1.94 PB14 -> U37.5 DM3 (the second '
        'audio link, 2026-12-07); CAN H carries D+ on all three flash lanes (U209.8, U213.8 straight, U210 both pairs '
        'swapped). Open-drain lines have one pull-up each: SVC_ID R42 10k to V5_PRE (pin rated VDD + 0.3), '
        'I2C R80-R83 10k to +3V3D. STUSB4500 SDA/SCL at 3.3 V: VIH 1.2 V, VIL 0.35 V, VOL 0.4 V at 3 mA (0.33 mA here), I/O operating to 4.5 V, '
        'abs max 6 V (DS12499 table 22 p.30, tables 20 / 21). J4 far end is declared, not '
        'built: its IOVDD must be 3.3 V.'
    ),
    "M36": (
        'Every supply that leaves the board, connector by connector in the netlist. J4 +5V_OPT (2 ways, 1.0 A'
        ' per contact, HX PZ1.27 drawing): U15 TPS2553, R86 15k, 1.61-1.80 A (C55266 p.4), FAULT to U1 (R87),'
        ' off in reset (R88). J7 SVC_VBUS as a source: U36 TPS259470A, R43 2k74, 1.03-1.39 A (ZHCSL91B p.8, '
        'scaled from the 3.32k and 1.65k rows), on only while ID is low. J240 +5V_BUSB_PED / _LEV: U206 / '
        'U211, R222 / R235 49k9, about 0.475-0.565 A. J240 +24V_RIB: F204 2920L200/60GR PPTC, 2 A hold / 4 A '
        'trip (LUTE p.2), four ways; +24V_LED: F203 JFC1206-1300FS 3 A (opens within 5 s at 2.5 In, JDT p.2),'
        ' four ways. J205 +3V3_UI: U212, R244 49k9, from CM5_3V3; its button lines carry <= 2.2 mA (R253 + '
        "R254 9k4, D208 10 V). The CM5 socket is on the board, behind R313's 3.69-4.00 A loop and U221. J1 / "
        'J2 take power only (Q6 / Q7 and D14 / D16 block the way back). One 5 V short does not pull V5_PRE '
        'down: U5 regulates up to about (ILIMIT + ISC) / 2 = (3.9 + 4.8) / 2 = 4.35 A at the minimum limits '
        "(ZHCSKF5C eq. 1 p.15, p.6); the board's own 2.57 A plus a shorted optical ribbon (+0.72 A) is 3.29 "
        'A, a shorted arm 2.88 A, a shorted service output 3.96 A. ACCEPTED for the 24 V outputs: they are '
        "fused, not limited -- a hard short there is fed through L204 and Q209's body diode, so the chargers'"
        ' own over-current limit is the ceiling until the fuse opens, VIN sags, and with U1 browned out '
        'BRAIN_EN falls and Q202 opens.'
    ),
    # second round, 2026-11-30, on kept board v6 after the fixes
    "M1": (
        'Ten connectors, kept board v6 netlist and copper. J201 / J202 (DF40C-100DS) to the CM5: pad n = CM5 '
        'pin n / n + 100, read in RP-008180-DS-8 Rel 4 Table 4 PDF pp.18-23: 21 LED_nACT, 24/25/27/29/49 '
        'GPIO26/21/20/16/18 (UI_DC, UI_SCLK, UI_SDIN, UI_RES_N, UI_CS_N), 50/48/46/47/45 GPIO17/27/22/23/24 '
        '(UI switches), 34/30 GPIO5/6 (encoder), 38/44 GPIO11/10 (SCK_PI, SDI_PI), 51/55 GPIO15/14 (foot '
        'SPI), 31/28 GPIO12/13 (UART4 TX / RX), 26 GPIO19 (BOOT0 link), 41 GPIO25 (NRST link), 39/40 GPIO8/9 '
        '(SWCLK / SWDIO), 54/37 GPIO4/7 (SEL_PED / SEL_LEV), 77-87 odd 5V, 78/84/86 GPIO_VREF + CM5_3.3V, 92 '
        'PWR_Button, 93 nRPIBOOT, 103/105 USB_N / USB_P (GADGET_DM / DP), 134/136 USB3-0-DP / DM (MCU), '
        '163/165 USB3-1-DP / DM (HUBU); all 51 ground pads are CM5 GND pins. On the routed board J201 pad 1 '
        'is at (148.46, 71.20), pad 2 +3.08 x, pad 99 +19.60 y, J202 pad 1 +34.00 x, all F.Cu: the CM5IO '
        'frame (cm5_mech.py), not mirrored, so the module seats one way on its four holes. J240 = '
        'harness.CONN_RIBBON 30 of 30 (the tuple connector_board.py J1 is built from; straight IDC, wire n = '
        'way n; rotation-safe by assert). J205 = harness.UI_RIBBON 16 of 16 (ways 9 / 11 are the ribbon side '
        'of R325 / R326). J4 = harness.OPT_RIBBON 20 of 20 (ways 4 / 6 are the ribbon side of R332 / R333): '
        'ONE constant, brain_board.py builds J4 from it and src/deck_v2_region.py OPT_J4_PINOUT is the same '
        "tuple (check_j4_mirror); the optical board's end is DECLARED from it and has no netlist yet -- "
        're-check when optical R2 is generated. J4 is not keyed, by record: turned, +5V_OPT meets GND and '
        'SCL; this side survives (U15 limit), the optical side does not. The three ribbon headers are '
        "unshrouded: a '1' on the front at way 1, the pinout block on the back (read on the board for J4), "
        'stripe-to-way-1 step in INSTALL_NOTES (Brain board: ribbon stripes to way 1, 2026-11-30). J1 / J2 '
        "(PTCFW-H22A-005) and J7 (TYPE-C-31-M-12): USB-C contact names off the makers' drawings (pinouts), "
        'both rows wired. J5 NMJ6HCD2: T JACK_TIP, R JACK_RING, S and the three normals AGND. J8 '
        "DB2ERC-2.54-2P-GN (DORABO's drawing numbers nothing; numbering is the footprint's, pinouts record "
        "2026-12-01): pad 1 at (77.45, 75.46) AGND, pad 2 at (74.91, 75.46) PICKUP_HOT, silk '1' at pad 1 on "
        "the front and '1 AGND' / '2 PICKUP_HOT' under the pins on the back; INSTALL_NOTES names pin 1 as the"
        " coil's return."
    ),
    "M3": (
        "Measured on kept/v6 (pcbnew, same-layer copper union of each net; 'neck' = widest disc that passes, "
        "capped by the pad's short side). No GND zone on F.Cu; In1 / In4 are GND planes of one island each "
        '(12,406 / 12,405 mm2), so a return that reaches them is wider than any supply path; what is checked '
        'is the way in. Port grounds (5 A, nets PA_GND_J / PB_GND_J): J1.A12/B1 -> FL1.2 and J2.A12/B1 -> '
        "FL2.2 each on a 1.0 mm F.Cu track that starts on the pad, neck 0.6 mm (the pad's own height), as "
        "wide as the supply side's F.Cu neck (0.6); the A1/B12 end joins through the shell pins (0.2 mm x "
        '0.27 mm stubs between pads) -- accepted, the plug bonds both ends. After the chokes: FL1.3 five vias'
        ' in the pad, FL2.3 four. U5 (4 A buck): pin 1, the exposed pad, C3.2, C18.2 and C2.2 are one F.Cu '
        'island of 22.5 mm2 with 12 vias (9 in the pad), necks pin 1 -> pad 0.60, pin 1 -> C3.2 0.56 mm. U205'
        " (3.9 A buck-boost): PGND bar + C218.2 + C230.2 one island on a 0.40 mm link (neck 0.25 = the bar's "
        'own width), 2 vias ((87.45,125.95) on 0.5 mm, (87.83,127.65) on 0.2 mm); the six bulk-capacitor '
        'grounds keep one via each. Q208 (boost low side, about 4.6 A rms): sources 1 / 2 / 3, C315.2 and '
        'C306.2 are one island of 15.1 mm2 with 8 vias; pin 2 reaches six of them on 0.5 mm copper, pins 1 '
        'and 3 join on 0.2 mm stubs under 0.6 mm long (one lead frame inside the part) -- accepted. U220: '
        'pins 2, 15 and pad 21 one island, 2 vias; its feedback divider and the Kelvin pair BST_CSP_K / '
        "BST_CSN_K do not share the FET's source path; the audio AGND island is separate. Connectors: J201 21"
        ' ground pads / 19 vias, J202 30 / 30, J240 10 / 8, J4 8 / 8, J7 on its four plated shell pins. One '
        'via per pad remains, by decision, at the bulk and bypass capacitors (C17, C63, C5, C6 + C64, C216 / '
        'C217 / C221 / C222 / C231 / C232, C219, C305 / C307 / C308 / C309, C313 / C314, C292 / C293, C201, '
        "C92 + C96 + C97 + C202, C93) and D203: none is a power path's only return."
    ),
    "M13": (
        'Measured on kept/v6. U5 LMR33640 (ZHCSKF5C 11.1 p.31): C3 0.81 / 0.81 mm from VIN 2 / PGND 1, C18 '
        '2.11, C17 1.36, C2 2.46 mm; pin 1 - C3 - C18 - C2 and the 9-via exposed pad on one F.Cu ground '
        'island (necks 0.56-0.60 mm), no via in the loop; FB divider R12 1.57 / R11 2.41 mm from pin 5, FB '
        '4.18 mm on F.Cu, no via, 3.05 mm from SW, 0 mm under L1; SW 6.68 mm of 1.05-1.4 mm F.Cu, no via, no '
        'zone; BOOT C4 2.35 mm from pin 7 and VCC C63 2.36 mm from pin 6, each through 2 vias and about 4 mm '
        'of track -- accepted. U205 TPS552892 (ZHCSRE2A 8.4.1 p.29): C218 1.16 / 1.12 mm and C230 0.56 / 1.63'
        " mm across VIN / VOUT and the PGND bar on the bar's own F.Cu island (0.40 mm link), no via in either"
        ' loop; 2 ground vias on that island (item 2); SW5_1 9.64 mm, SW5_2 5.20 mm, F.Cu, no via; BOOT caps '
        'C220 0.61, C323 1.03 mm; VCC cap C219 1.39 mm from pin 18 with one ground via where item 6 asks '
        'three to four (no free in-pad site) -- accepted; FB5 5.59 mm F.Cu, 0 mm under L202, R210 1.70 mm '
        'from pin 14; the COMP network (R314 14.5, C325 12.2, C324 18.5 mm from pin 15; COMP5 4.3 mm F.Cu + '
        '6.5 In2 + 9.0 In3, 9.9 mm of it under L202 but below the In1 plane) is not at the pin -- accepted as'
        ' a shielded inner run, load step on +5V_CM5 to be checked on the first board. U220 LM5122 + Q208 / '
        "Q209 (SNVS954H 10.1 p.44): C315 1.21 mm from Q209's drain and 1.42 mm from Q208.3, on the one F.Cu "
        'ground island that holds all three source pins, C306.2 and 8 vias, no via in the loop; VCC C298 0.67'
        ' / 0.67, BST C299 0.73 / 0.76, CS filter C304 0.58 / 0.58, VIN C297 1.77 mm; LO 8.0 mm (limit 10), '
        'HO 14.2 mm (limit 14.5, recorded); CSP / CSN a Kelvin pair on In2 (28.4 / 28.5 mm, 2 vias each); '
        'BST_FB 13.9 mm, 5.64 mm from BST_SW, 0 mm under L204, R305 1.67 mm from pin 10; BST_SW F.Cu only, no'
        " via, 114 mm2 zone that is also Q208's drain tab by need."
    ),
    "M19": (
        'Every FET in the netlist, drive against its sheet. Q4 / Q5 DMP4015SPS-13 (P-channel port switches, '
        'source on P*_VBUS, drain on P*_VOUT; the open-drain VBUS_EN_SNK of the STUSB4500 pulls the gate down through R71 / '
        'R76 5k1 against R72 / R77 49k9 gate-source, D20 / D22 BZT52C12 across gate-source): Vgs = -0.91 x '
        'VBUS up to the clamp -- -4.3 V at vSafe5V min (4.75 V), -8.2 V at 9 V, -11.4 to -12.7 V from 15 V up '
        '-- against Vth -1.5 / -2 / -2.5 V, RDS(on) 15 mOhm max at -4.5 V and 11 at -10 V (C155290 p.1, p.3) '
        'and a +-25 V gate rating (p.2). On a 5 V charger the drive is 0.2 V short of the -4.5 V row of the sheet '
        'with 1.8 V over the worst threshold, at 3 A at most there (about 0.15 W); a 20 V / 5 A contract is 0.28 W at 11 mOhm: accepted, and open_items keeps '
        'the first-board Vgs reading at 5 V and 20 V. Off = pin released: R72 / R77 hold Vgs at 0 and the '
        'pin sits at VBUS through 55k -- 21 V at a 20 V contract, 27.8 V at most at the D11 / D15 clamp -- inside its 28 V '
        'rating (DS12499 table 20). On, at 20 V, the zener passes (20 - 12) / 5k1 = 1.6 mA into a pin whose 0.4 V low '
        'level is given at 3 mA (table 22). With no firmware the switch is closed whenever a charger is attached '
        '(factory NVM): nothing here needs a GPIO. Q202 SQD50P06-15L:'
        ' Vgs = -VIN x 100 / 122 (R251 / R250), -7.4 V at a 9 V contract, clamped near -12.7 V by D212 (+-20 '
        'V, RDS(on) 20 mOhm at -4.5 V, 69098 p.1-2); -4.1 V at a 5 V input is under the lowest specified '
        "point and the switch is not closed there (FIRMWARE_NOTES '5 V ONLY', BRAIN_EN low); off by R251 "
        "100k, BRAIN_EN R252 100k down, Q203's gate R263 1M to its source, R250 22k in series. Q6 / Q7 / Q8 "
        'WSD40120DN56G on LM74700 GATE (charge pump, GATE - ANODE up to 15 V abs, C2941042 p.5). Q208 / Q209 on '
        "LM5122 LO / HO from VCC 6.9-8.3 V (SNVS954H p.7), between the FET's 4.5 V and 10 V points. Q1 "
        'AO3400A at 3.3 V x 100k / 100.1k, specified at 2.5 V (C20917 p.2), R36 down. 2N7002 (CJ C8545 p.2: '
        'Vth 1 / 1.6 / 2.5 V, RDS(on) 7 Ohm max at 5 V): Q20 (SVC_ID, 5 V), Q203 (SW_GATE up to 10 V), Q212 '
        'at >= 5 V; Q210, Q214, Q215, Q217, Q219 and the pulse FET Q216 at a 3.0-3.3 V gate, where the sheet '
        'has no RDS(on) row -- accepted on load: each sinks <= 0.7 mA (Q216 0.44-0.64 mA through R317 4k7 and'
        ' R212) against the 250 uA threshold point plus 0.8 V of overdrive. Q218 is now BSS138-7-F (C40912: '
        'Vth 0.5 / 1.2 / 1.5 V; Fig. 1 p.3 gives 260-360 mA at 2.75-3.0 V) for the 23 mA of R322 220R at a '
        '3.3 V gate. Q230 / Q231 BSS138 pass gates on CM5_3V3. Every gate has its rest state: R36, R252, '
        "R224, R217, R258, R263, R318 down; R323 up (discharge on by default), R324 up; Q20's gate R42."
    ),
    "M20": (
        'Kept board v6. CAN A is a line with two 120R: R205 across CANA_T_H / L, 2.7 / 4.7 mm from U202.7 / '
        '.6, on the transceiver side of U213 so the flash lane never sees it, and connector_board.py R1 at '
        'the far end of the motor row. CAN B: the brain is mid-bus, no terminator here (CANB_H / L carry '
        "U203, U209, U210 only; U203's tap is 36 mm from U209, U209 to U210 10.7 mm); the two 120R are "
        'lever_sensor.py R4 + SW1 on the last board of each arm. I2C1 (U1, U13, U16) and I2C3 (U1, U14): one '
        'pair each, R80-R83 10k to +3V3D, above (3.3 - 0.4) / 3 mA = 0.97k; PDA is 98 / 99 mm with 8 / 6 '
        'vias, about 30-40 pF, 0.8473 x 10k x 40 pF = 339 ns, so both run at 100 kHz (limit 118 pF; '
        "FIRMWARE_NOTES 'I2C RATES'). I2C2: U1.17 / U1.16 to J4.19 / J4.18 only, no pull-up on this board; "
        'the optical board fits the one pair (J4 contract; 100 kHz unless it fits 2k2). SAI_SCK (12.288 MHz) '
        'and SAI_FS leave U1.4 / U1.3 through R332 / R333 33R, 8.8 / 6.2 mm of track from the pins (about '
        '0.06 ns against 4.2-5.2 ns edges at OSPEEDR 01, DS12110 p.142), then 30 mm of board and a 95 mm '
        'ribbon. I2S_MCK / CK / WS to U32 are 23-24 mm on this board, one receiver: no resistor. The '
        "display's SPI clock UI_SCLK leaves the CM5 (J201.25, GPIO21) through R325 33R, 1.2 mm of F.Cu track "
        'from the pad, ahead of 32 mm of board, the 214 mm ribbon, the UI board and a 50 mm flat cable. Its '
        'data UI_SDIN has R326 33R 25.9 mm of track and 3 vias from J201.27 (10.3 mm in a straight line; no '
        'seat at the connector): about 0.17 ns, short against edges of 1 ns and slower, and it is a data line'
        " sampled on R325's clock, so the rule does not need it at the pin. The fret-light and foot-strip "
        'clocks and data leave the CM5 through R240-R243 68R, 24-33 mm from its pins, ahead of the 585 mm '
        'ribbon. USB pull-ups and terminations are inside the PHYs (M23).'
    ),
    "M21": (
        'Measured on kept/v6 (2026-11-30). AGND is its own net: only U30, U32-U34 and K1 (coil 1 / 8 against '
        'contacts 2-7) have pins on both sides (49 audio nets, 86 parts, none reaches GND or +3V3D), and '
        'inside the audio L and its 1 mm moat there is no track, via or pad of any other net, nor any audio '
        'net outside it. AGND fills In1, In4 and B.Cu as one polygon each (89 % of the L on In1; no track on '
        'either plane); the gaps are via antipads, the largest under a converter 4.0 x 1.55 mm (U3). U2 AGND '
        '/ DGND (pins 2, 5) reach the plane through vias 2.2 mm apart with unbroken fill between (SLES177A '
        'p.19: join under the package); U3 CPGND / AGND / DGND (3, 9, 19) likewise (0 / 0.15 / 0.95 mm of '
        'antipad on the lines between their vias). VREF: C19 100 nF 1.40 mm from U2.1 on F.Cu, 1.52 mm routed'
        ' (p.20); C20 10 uF stays 16.8 mm away (17.7 mm routed, 8.05 mm of it on In2, 2 vias) by decision -- '
        'the bulk half, not re-placed. U3 LDOO C30 / C31 2.4 / 2.6 mm from pin 18 on F.Cu, supply 100 nF '
        '1.3-1.8 mm from pins 1 / 8 / 20; charge pump C32 / C33 3.4-5.5 mm (ZHCSA60C p.34), accepted. The '
        'dead In2 leg on DAC_LDOO left by the C30 / C31 move is taken up (lay.py prune, 2026-11-30); its via '
        'at (63.735, 52.15) stays, unused. Clocks beside analog on one layer: ADC_IN / I2S_WS_ISO 0.35 mm for'
        ' 1.9 mm, ADC_VREF / I2S_CK_ISO 0.50 mm (2.0 mm within 1 mm), PICKUP_IN / JACK_MODE_ISO (static) 0.37'
        ' mm for 7.5 mm, nothing else under 0.5 mm beyond 0.2 mm touches. Crossings without a plane between: '
        'ADC_IN x POT_CS_ISO / POT_SDI_ISO at 45 deg (idle SPI), AUDIO_PROC and OUT_BUF_IN x JACK_MODE_ISO at'
        ' 90 deg; no I2S clock crosses an analog net. Inductors L202 / L1 / L204 49 / 69 / 80 mm from U8, '
        'U205 47 mm, U5 72 mm; U30 12 mm (noise floor measured at bring-up).'
    ),
    "M24": (
        'Y1 TAXM25M4RDBCCT2T (Yajingxin, LCSC C403946, p.4): 25 MHz AT fundamental, CL 10 pF, ESR 30 ohm max,'
        ' C0 3 pF max. C15 = C16 = 12 pF C0G (C1547): 2 x (10 - 4 pF). gm_crit = 4 x 30 x (2 pi 25 MHz)^2 x '
        '(13 pF)^2 = 0.50 mA/V against Gmcritmax 1.5 mA/V (DS12110 Rev 10 p.126 Table 44). Y2 X322512MOB4SI '
        '(C70565, YXC YSX321SL family sheet p.1: ESR 80 ohm max at 12 MHz, C0 3 pF max, pads 1 / 3 crystal; '
        'CL 12 pF by the part code and the catalogue record -- the 20 pF sibling would sit +40-80 ppm, inside'
        " high speed's 500) on the CH334P with no external capacitors: about 16 pF built in on XI and on XO "
        '(C5373042 V2.91 p.26) = 8 pF in series + 3-5 stray = 11-13 pF; WCH publishes no gm. Layout on '
        'kept/v6: Y1.1 to U1.29 7.5 mm and Y1.3 to U1.30 5.6 mm, F.Cu only, no via on either net (the dead '
        'B.Cu loop on OSC_OUT is gone); C15 1.97 mm and C16 1.62 mm behind the crystal pads, the crystal '
        'between the IC and its capacitors. Beside them on F.Cu: +3V3D (DC) 0.22 / 0.26 mm for 4.4 / 4.1 mm, '
        'I2S_WS 0.55 mm for 3.3 mm; four GND vias at the crystal. Under Y1 only inner-layer tracks below an '
        'In1 ground that is 99 % filled there (read: any layer without a plane between). Y2 was not '
        're-placed, by decision: HUB_XI 7.3 mm (In2 2.8 + B.Cu 1.8 + F 2.7, 2 vias), HUB_XO 9.6 mm (5.1 mm on'
        ' In2 over an antipad slot with FLASH_DP beneath, which moves only in flash mode), HUB2_DM on F.Cu '
        'between its pad rows, ground 66 % under its courtyard; straight 5.2 / 6.7 mm; accepted, checked at '
        'bring-up by the hub enumerating at high speed.'
    ),
    "M33": (
        'Budget per rail on kept/v6 (rule: sum <= rating / 1.5 on a first board), written in brain_board.py '
        "as THE BUDGET. V5_PRE (U5 LMR33640, 4 A): optical 1.08 A (optical.py's own budget) + R98 / +3V3D "
        '0.66 + U30 input 0.227 (YLPTEC p.2) + arms 0.255 + 0.30 (measured) + relay, U35, U215, dividers 0.05'
        " = 2.57 A, 64 %, with nothing on the service port's 5 V output; an expansion board on J7 may draw "
        '0.10 A at the margin (recorded on the U36 path). +3V3D (U21 AP2114H, 1 A): U1 0.48 (DS12110 as '
        'FIRMWARE_NOTES cites) + CAN 0.07 + hub 0.085 + logic 0.02 = 0.66 A, 66 %. U30 B0509S-1WR3 (111 mA): '
        'audio side 80 mA on summed datasheet maxima (41 typical) + R60 7.5-8.8 mA = 88-89 mA, 80 % -- MISSES'
        ' the margin, ACCEPTED 2026-11-30 (44 % on typicals, a module rated for continuous full load, running'
        ' draw measured on the first board: open_items). +5V_A (U31 LP2985, 150 mA): about 80 mA, 53 %. '
        "+3V3_A (U6, 600 mA): about 60 mA. +5V_CM5: the CM5 and its USB 16.7 W = 3.2 A against R313's 3.69 A "
        "minimum limit and under half of U205's 7 A switch rating (ZHCSRE2A p.7). +24V (boost, 4.5 A design):"
        ' lights 1.70 A + motors about 0.4 A = 2.1 A, 47 %. The amps declared in power_paths are the limiter '
        'ceilings, each at or over its budget line (V5_PRE -> R98 0.72 A, VSTBY 1.7 A per port diode, V5_PRE '
        '-> U15 1.8 A, +5V_CM5 4.0 A); the power gate on this board reads 0 FAIL, 0 OPEN of 58 paths. '
        'Contacts: J4 1.0 A per contact (HX PZ1.27 drawing) against 0.54 A per way at the load and 0.9 A at '
        "U15's limit; J240 1 A per contact against 0.5-0.75 A per way (as M5)."
    ),
    "M41": (
        'One contact is read here: the power button (latching, off-board, J205.15 / .16 through JP201 to '
        'SW_SENSE). Its power path is debounced in hardware: R255 10 k / C250 100 nF (1 ms) at Q203, then '
        "Q202's gate (C248 1 uF: 22 ms on through R250 22 k, 0.1 s off through R251 100 k). Its report to U1 "
        '(SW_SENSE -> R257 10 k -> Q212 -> PWR_BTN, PE8, R117 10 k up; no capacitor) is polled and debounced '
        'in firmware, believed after 20 ms stable, and is never an EXTI, wake or reset source -- stated in '
        'the generator (brain_board.py MCU_IO at PE8 and FIRMWARE_NOTES, carried into board.json '
        'firmware_notes). FLASH_MODE, a plug sense, is filtered 60 ms by R45 100 k / R46 150 k / C49 1 uF '
        "into the Schmitt U39. J5's switch lugs are grounded and unread. The UI stick and encoder (UI_SW_*, "
        'UI_ENC_*) only pass J205 -> J201 to the CM5 and are debounced in its software (ui_board.py). No '
        'switch or button footprint is on this board.'
    ),
    "M4": (
        "Each regulator's capacitors against its datasheet, read off the kept v6 netlist with the fitted LCSC"
        ' code and its catalogue voltage (JLC, 2026-11-30). U5 LMR33640 (ZHCSKF5C table 9-2 p.20, p.22): CIN '
        "C2 + C17 2 x 10 uF 50 V 1206 (C13585) against 'a minimum of 10 uF'; CHF C3 + C18 2 x 100 nF 50 V at "
        'the pins where TI names one 220 nF, by decision (brain_board.py: lower inductance, bulk 3-4 mm '
        'away); COUT C5 / C6 / C64 3 x 22 uF 25 V 1206 (C12891) against typical 3 x 22 / minimum 2 x 22 uF at'
        " 1000 kHz, 5 V, and '16 V or more'; CVCC C63 1 uF, CBOOT C4 100 nF. U205 TPS552892 (C19272254 p.5: "
        'effective CIN 4.7 min, COUT 10 min): CIN C216 + C217 2 x 10 uF 50 V + C218 220 nF, COUT C221 / C222 '
        '/ C231 / C232 4 x 22 uF 25 V 1206, VCC C219 10 uF 25 V 0805 at 2.3 mm, BOOT C220 / C323 100 nF. U220'
        " LM5122 (SNVS954H p.16 '4.7 uF or greater', p.38-39): VCC C298 10 uF 25 V at 2.3 mm (100 x CBST), "
        'CBST C299 100 nF, CVIN C297 now 2.2 uF 50 V 0603 (C913904) as TI recommends below 8 V in, output '
        'C305-C309 5 x 22 uF 50 V X7R 2220 + C313 / C314 2 x 330 uF 50 V polymer (20 mohm, 3.5 A ripple) + '
        'C315. U31 LP2985 (SLVS522O p.12-13): CIN C162 10 uF 25 V 0603 (C96446) 1.9 mm from pin 1 against '
        "'minimum 1 uF within 1 cm', C161 4.7 uF behind FB1 2R2; COUT C164 + C7 4.2-4.6 mm away + C21 against"
        ' 2.2 uF minimum; BYPASS C163 10 nF C0G. U30 B0509S (YLPTEC p.4): C160 / C161 4.7 uF. U13 / U14 STUSB4500 '
        "(DS12499 fig. 9, 2.2.13, 2.2.15): C330 / C331 2.2 uF 50 V 0805 on VDD behind R74 / R79 10R, C81 / C82 and C87 / C88 1 uF on the two regulator pins, C83 / C89 100 nF on VSYS."
        ' U21 AP2114H C151 10 uF in, C138 + C152 '
        "out ('stable with 4.7 uF'); U6 AP2112K on the +5V_A / +3V3_A banks (1 uF, p.2). Ratings: catalogue "
        "voltage against quality.net_volts for all 190 capacitors, declared ratings equal to the catalogue's "
        'for the 189 that carry one (C248, 25 V across a 12 V-clamped gate, carries none): every capacitor to'
        ' ground is at >= 2.3x its steady rail except the +24V bank (50 V at 25.70 V worst steady = 1.95x, '
        '2.08x at 24.0 V nominal) and C92 / C93, 22 uF 35 V 1210 on the 21 V VIN_BUS = 1.67x, accepted by '
        "decision (brain_board.py: plain bulk, no regulator's minimum depends on it, 35 V clears the 27.8 V "
        'clamp peak). Effective values at DC bias are class estimates, not maker curves (the Samsung sheets '
        'carry none as text): C162 at 10.8 V and the U5 bank at 5 V are on the first-board measurement list '
        '(open_items).'
    ),
    "M29": (
        'A12 on the kept v6 board (quality 2026-11-30, 0 FAIL): track 0.131 mm (min 0.09), via hole 0.300 / '
        'ring 0.150, PTH ring 0.175 (0.15), NPTH 0.650 (0.50), via hole spacing 0.250 (0.20), pad hole '
        'spacing 0.620 (0.45), silk text 1.5 mm and line 0.150; my own read of the board agrees (10810 '
        'segments, narrowest 0.131; 1434 vias, all through, smallest 0.3 drill / 0.6 pad). Fab table against '
        "JLC's rigid-PCB capability page re-read 2026-11-30 for the service ordered -- 6 layers, 1.6 mm, 1 oz"
        " outer / 0.5 oz inner (the page's default inner weight), ENIG ('FR-4 boards with 6 or more layers' "
        'do not get HASL): track / space 0.09 / 0.09, via 0.15 hole / 0.25 pad, PTH ring 0.15 absolute, hole '
        'spacing 0.2 / 0.45, NPTH 0.50, silk 0.15 line / 1.0 mm text -- unchanged from the 2026-10-04 table; '
        "the page gives no separate inner 0.5 oz figure. Stack-up JLC06161H-3313 is on JLC's impedance page "
        '(0.035 mm outer, 0.0152 mm inner copper, 3313 / 2116 / 3313 prepreg). A14: 136 vias in pasted lands,'
        " filled and capped (order_options POFV, the fab's default process at 6 layers). Two-pad parts: every"
        ' 0402 / 0603 / 0805 two-pad part tested against the F.Cu pours; three have one pad in a pour. C94.1 '
        '/ C95.1 carry the thermal-relief property and the fill shows spokes, with the 1.0 mm VBUS tracks '
        'crossing the pad: accepted by decision (brain_board.py, M29 2026-11-30). C299.2 is solid in the '
        'BST_SW pour by decision (brain.py: the bootstrap loop).'
        ''
    ),
    "M31": (
        "On the kept v6 board after the silkscreen was thinned (owner 2026-11-30: too crowded, be selective): "
        "'BRAIN BOARD r1' on the front, 1.5 mm / 0.3 (silk_name / silk_rev, not the file stem). Every part's "
        "designator is on F.Fab (refs_on_fab); the silk carries 64 texts on the front and 7 on the back, all "
        "1.5 mm: the name, the connectors' way-1 marks and pinouts, the test pads, and a designator beside 38 "
        "of the 53 ICs, fuses, relay and jumper asked for (silk_refs; the 15 with no legible site are not "
        "squeezed in: F201, F203, U12, U205, U209, U211, U212, U215, U220, U33, U38, U42, U44, U6, U7). 1337 "
        "footprint silk lines, all 0.15 mm, against JLC's 1.0 mm text / 0.15 mm line (page re-read "
        "2026-11-30). A18: 0 silk objects clipped by a mask opening or the outline (quality 2026-12-01). A17 "
        "0 FAIL: all ten connectors named on their own side; pinout blocks for J4, J205, J240 on the back "
        "(1.27 mm ribbon headers, declared) and for J8 on the front and back; a way-1 mark beside J4, J8, "
        "J205, J240, J201, J202; J1 / J2 / J7 (USB-C) and J5 (jack) are numbered by their standards, J201 / "
        "J202 are the CM5's. The test pads now print their signals: TP2 SWCLK, TP3 NRST, TP4 GND, TP5 3V3, "
        "TP6 BOOT0, TP207 RPIBOOT, TP208 ACT. TP1 (SWDIO) found no site for its word and prints 'TP1'; JP201 "
        "has no label; the probe table in docs/board-bringup-diagnostics.md names both."
    ),
    "M40": (
        'Values: all 157 orderable BOM rows carry a catalogue code that the fab sells (order_check '
        '2026-11-30, 147 distinct codes; the 4 uncoded rows are copper only: net ties, test pads, JP201); A11'
        " one spelling throughout. 69 parts carry 'DO NOT SUBSTITUTE: <parameter>' in their descriptions, "
        'read in the kept v6 netlist: D11 / D15 SMCJ22A (27.8 V clamp at most), D201, D203 SMCJ26A, D25, D5 / D7, '
        'D219 / D220 / D222 PESD2USB5UX, J1 / J2 PTCFW-H22A-005 (48 V / 5 A), R313 13 mohm,'
        ' R41 900k 0.1 %, R43, R305, R239 / R245 0.1 %, F201 / F203 / F204, Q202 SQD50P06-15L, Q4 / Q5 DMP4015SPS-13 (P-channel, on the land the N-channel WSD40120DN56G beside it uses), Q6-Q8 / Q208 /'
        ' Q209 WSD40120DN56G, Q230 / Q231 BSS138-7-F, L1 / L202, L204, C313 / C314 MA50V330M10X12 (polymer), the'
        ' eight 22 uF 50 V X7R 2220, C1 / C41 100 V, C37 C0G, Y1, Y2 (12 pF load, not the look-alike 20 pF '
        'part), U13 / U14 (STUSB4500QTR, the QFN-24; the STUSB4500L is a 5 V-only part), U21 (H pin order), U34 (F variant), U17 / U38 / U46 against U209 / U210 / '
        'U213 (TS3USB221 and TS3USB221A on one land), U36 / U221 (A variant), U205, U220 (20-pin PWP), U10, '
        "K1 (the reel listing C47190). Every part on the first review's list is "
        'marked. Live tabs said where the part is defined: Q202 (switched VIN) and U21 (tab = +3V3D). No part'
        ' needs a heatsink.'
    ),
    "M42": (
        'order_check 2026-11-30, 10 builds: 147 distinct codes, every one sold by the fab that day, none '
        'short. NO LONGER TRUE FOR ONE CODE (owner 2026-11-30, after that run): U13 / U14 are ordered as the '
        '-FA01, C24374260, which the fab lists but does not stock (0); it is pre-ordered through the JLCPCB parts library (no consignment),'
        ' and order_check reports that code short until the pre-ordered stock is in. U39 moved to C6076 the '
        'same day. order_check re-run 2026-11-30 with both new codes, 10 builds: 161 rows, C24374260 the only short one (0 of 20). '
        'quality.alternates (part_alternates.stamp, 123 entries with the Nexperia part of U39) names a lifecycle note and an alternate or '
        "'none' with the reason for each of the 53 parts chosen by number; the 32 written 2026-11-30 were "
        "read back. Lifecycle is 'Active (ti.com, 2026-11-30)' for the TI parts and 'no maker lifecycle read "
        "/ published' with JLC stock for the Chinese makers and a few others -- stated as such, not claimed "
        'active. By decision: U10 AD8402ARZ10 is last-time-buy (analog.com, 2026-11-10); kept for R1, build '
        'quantity plus spares bought now (2394 at JLC), replaced at the next revision. STUSB4500QTR '
        '(C2678061, 5,403 at JLC 2026-12-04; ST lists it active): no alternate on its land, by record. No alternate, by '
        "record: CH334P, DF40C-100DS (the CM5's mate), LMR33640DDDAR, "
        'LM74700-Q1, TPS259470A, WSD40120DN56G, PTCFW-H22A-005, SN74LVC1G139DCTR, MA50V330M10X12. Several named '
        "alternates carry 'still to be checked' against the fitted part's drawing: they are leads, not "
        "approved swaps. FL3 / FL4 ACM2012-900-2P-T002 are ordered as CND-tek's C55213549 (23 k); TDK marks "
        "its own -T002 not for new design (open_items), TDK's -T001 C307642 (8.5 k) fits the same land. "
        'Q4 / Q5 DMP4015SPS-13 C155290 (2,503 at JLC, 2026-11-30); the automotive DMP4015SPSQ-13 C384564 (259) is the named alternate. U39 is the Diodes '
        '74LVC1G17W5-7 C151394 since 2026-12-08 (10,538 at the fab that day; the Nexperia 74LVC1G17GV,125 C6076 it replaced was down to 4) '
        'and the Nexperia part is the named alternate. Part count: six codes serve two or more value spellings (C25741, C307331, C15850, '
        'C13585, C52923, C1779); no odd value beside a common one.'
    ),
    # fit group (2026-11-30, after the slide-in fit: src/direct_bench._ob_channel)
    "M11": (
        "NOTHING TALL UNDER THE RIBBON SOCKETS (owner 2026-12-09: look for other borderline-tall parts by connectors and move them). A ribbon socket (Samtec FFSD) is 2.05 mm longer than its header at each end and 5.08 wide; on these headers (1.0 plastic, 3.9 to 4.0 pin) it rests on the pin tips with its underside about 1.8 to 2.3 mm over the board, 1.3 at the worst of every tolerance. Three parts stood in that shadow or at its edge and are moved clear in plan: C153 (0805, up to 1.45 tall) was 0.12 under J4's socket, now 0.52 outside; C138 (0805) was 0.08 beside it, now 0.33; U211 (SOT-23-6, up to 1.45 tall) was 0.11 under J240's, now 0.24 outside, with C235 0.12 along. Moves of 0.25 to 0.65 mm; the tracks at U211 were carried with it on the front layer, no via moved (0 unconnected, 0 violations). J205 and the connector board's J1 have only 0402 parts (0.5 tall) near their sockets. "
        "J8'S PLUG HAS A WAY IN (owner 2026-12-08: a plug must be able to come in, tall parts first). The pickup plug comes in from the +Y edge over the board: 13.15 long, 5.85 inside the header, 5.68 wide with margin. U2 (PCM1808, TSSOP-14, 1.2 tall) stood under its width 2.1 mm past the seated plug; U2 with C13 / C22 / C19 is moved 4.7 mm to +X and C21 to beside C23, so U2's body is 1.0 mm outside the plug's side (only its lead feet reach the edge of the strip) and the strip from the seated plug to the board edge holds two 0402 capacitors (C13, C22, 0.5 tall) and nothing else. The eight nets were re-routed on the kept board (0 unconnected, 0 violations). "
        "Fit, 2026-11-30. NO SCREW, by the owner's decision that day: the board slides -X along the body "
        "floor's groove with the +X endplate off, into a U off the -Y wall (a stop 0.4 mm past its -X end, "
        "0.4 mm off each face over the last 2.4 mm, floor to z -17); the endplate's pocket holds the +X end "
        "and its cover keeps the board on the stop; the deck panel's rib stands 1.2 mm over the top edge. "
        "CAD gate on the mated envelope: the lead's build #1163 (ec43bff05, kept v7 in the model with the "
        "CM5, its DF40 plugs and the two IDC sockets mated): 0 unintended overlaps, sweep and world pose "
        "green. The U measured against the board and every neighbour: 0.40 mm to the laminate, 1.5 mm to "
        "the UI clamp, 0 overlap with the anchor screws (scalloped 0.3 mm round their heads). INSTALL "
        "STROKE: each routed part's fab box by its height, the CM5, its plugs and the mated ribbon sockets "
        "carried +X the whole 171 mm out of the body: nothing but the endplate (off for the stroke) is met. "
        "The -X 4 mm of the board carry no part. elec/cad_geom_check.py brain_board: 468 / 468 routed "
        "parts where the CAD draws them, 4 cutouts match, 493 / 493 labels (J5's nose end declared: its "
        "round bushing). CM5 (elec/cm5_mech.py, clean): 200 J201 / J202 pads on the CM5IO reference, worst "
        "0.000 mm; four NPTH 2.7 holes at the CM5IO positions, nearest copper 2.85 mm from a hole centre "
        "against a 5.0 mm spacer and head, laminate all round; nothing under the module but J201 / J202. "
        "R325's 0402 body ends 0.02-0.09 mm OUTSIDE the module's outline -- accepted, decided: it is 0.35 "
        "mm tall under a module whose bare board edge stands 1.5 mm up, and no module part sits in the "
        "outermost 0.2 mm of its edge, so placement tolerance cannot bring the two together. 0 parts on "
        "the back; 0 parts the fab cannot place (fab_package refuses an uncoded row). Plugs: J4, J205, "
        "J240 mate along +Y and J8's plug along -Y over the board, deck off, as INSTALL_NOTES has them; "
        "the sockets may also be on before the board is pushed home (the stroke is clear with them mated)."
    ),
    "M38": (
        "Stress and access, re-measured on kept v6 / v7. Ceramics near the long edges: C64 (1206) 0.66 mm "
        "perpendicular, C29 0.76 perpendicular, C6 (1206) 0.81, C20 1.17, C308 2.00, C21 2.85, C201 3.16 "
        "perpendicular -- all named in order_options.panel with 'no V-cut across the board', rails joined "
        "by mouse-bites only. NO SCREW touches the board (M11): the only heads near it are the four CM5 "
        "spacers', on isolated NPTH holes, nearest copper 2.85 mm from a centre; the holder (the U, the "
        "groove, the endplate pocket) bears on bare laminate edges, the -X 4 mm carrying no part. Test "
        "pads: A33 passes all seven (TP2 0.76 mm against 0.75). Plug and finger room: the CAD gate on the "
        "mated envelope (lead build #1163, 0 overlaps) with the plugs in; nearest courtyards to the plugs "
        "J4 1.01 mm, J240 0.44 (D222), J205 0.34 (C259), J8 0.14 (U10; J8's footprint is the mated one) "
        "-- all low parts beside a plug held by its body from above. No indicator is on this board (owner 2026-11-30: "
        "debug by test pads or USB, the player is told on the UI OLED); the panel's own face (J1, J2, J5) looks out "
        "through the endplate cover."
    ),
    "M32": (
        "Pad 1 against the maker's drawing, each drawing looked at as an image, 2026-11-30 (kept v7; every "
        "footprint on the board is pad-for-pad its library file). J1 / J2 PTCFW-H22A-005 (YUWENFA P-TCF-003 "
        "rev A0 sheet 2): A1/B12 on the left looking into the mouth, as ours (A1/B12 at 30.83, 96.75 / "
        "124.75, mouth -X). J7 TYPE-C-31-M-12 (HRO sheet 1/1, 2020.12.08): pad order A1/B12 ... B1/A12 as "
        "ours. J201 / J202 DF40C-100DS-0.4V: Raspberry Pi CM5 datasheet RP-008180-DS-8 Release 4 Fig. 4 "
        "(p.17) -- the board is that figure turned a quarter turn, not mirrored; pin 1 at (148.46, 71.20), "
        "pin 101 at (182.46, 71.20); the two centrelines 34.0 apart in the figure (3 mm in from each long "
        "edge of the 40 mm module) and on the board (150.00 / 184.00), elec/cm5_mech.py from Raspberry "
        "Pi's CM5IO file; Hirose allows 0.33 mm of self-alignment. J205 / J4 / J240 (1.27 mm 2-row bare "
        "headers; their makers' drawings number nothing and have no key): pad 1 carries the silk '1' and "
        "the F.Fab mark, 2 is across from 1 as on Samtec's FFSD print (rev AW: a plain -D lead is straight, "
        "01 / 02 across); the far-end netlists carry the same signal on every pin for J205 <-> UI board J2 "
        "(16 of 16) and J240 <-> connector board J1 (30 of 30); J4 is 20 of 20 against harness.OPT_RIBBON "
        "(the optical board's 2x10 does not exist yet: repeat there). J5 Neutrik NMJ6HCD2 (ST-NMJ6HCD2, "
        "23.02.2021): T / R / S at 16.7 / 10.35 / 4.0 mm from the panel face, as ours. J8 DB2ERC-2.54-2P-GN "
        "with the DB2EK plug (DORABO drawings 2022.11.24 / 2023.07.05; neither numbers a pin): pad 1 AGND, pad 2 "
        "PICKUP_HOT, silk '1' on the front and the two words on the back. THE 1:1 PRINT offered to the real "
        "parts is NOT done -- no part is in hand before the first order. Decided: the first board is the "
        "print; five hand checks before power are written in docs/board-bringup-diagnostics.md (CM5 seat, "
        "each ribbon rung 1-to-1, the jack with a plug in, J8's plug over the silk '1', the USB-C pegs)."
    ),
    "M30": (
        "IN THE CART 2026-12-10 evening as brain_board_Y53 (saved to the cart, not checked out, not paid; the older line Y52 deleted), 5 boards, THIS package: one spare M3 hole added beside the CM5 (owner 2026-12-10: in case it is wanted for mounting, room for a socket head), 3.2 mm, board (36.5, 45.5), copper kept out from under a 5.5 head on both faces; head rim 1.36 from C151, 1.65 from the CM5's edge; GND pours refilled, no part and no track moved. 6 layers detected at 100 x 163.03; the form as for Y50. 143 of 143 parts matched and ticked, no shortfall. Preview: the hole drawn beside the CM5's, every part on its pads, looked at whole, not re-read part by part (the placement file is byte-identical to Y50's). Quote PCB $64.35 + assembly $695.53 = $759.88. Before that: in the cart 2026-12-10 evening as brain_board_Y52 (saved to the cart, not checked out, not paid; the older line Y51 deleted), 5 boards, THIS package: the board's far end trimmed a second time, 163.03 x 100 (owner 2026-12-10: no lip at that end, as slim as the fab's clearances allow; the MCU_DP track is 0.53 from the edge), the GND pours refilled, no part and no track moved. 6 layers detected at 100 x 163.03; the form as for Y50. 143 of 143 parts matched and ticked, no shortfall. Preview: every part on its pads, looked at whole, not re-read part by part. Quote PCB $64.35 + assembly $695.80 = $760.15. Before that: in the cart 2026-12-10 afternoon as brain_board_Y51 (the cart shows 'brain_board_Y51_Y51'; saved to the cart, not checked out, not paid; the older line Y50 deleted), 5 boards, THIS package: the board's far end trimmed 1.3 mm (owner 2026-12-10: only the clearance it needs), the GND pours refilled to the new edge, no part and no track moved. 6 layers detected at 100 x 166.43; the form as for Y50 (ENIG 1 U, epoxy filled and capped, 0.3 mm via, Remove Mark, production file and parts placement both confirmed and not automatic, Standard). 143 of 143 parts matched and ticked, no shortfall. Preview: every part on its pads on the shorter board, looked at whole, not re-read part by part. Quote PCB $64.65 + assembly $695.80 = $760.45 (Y50: $760.55). Before that: in the cart 2026-12-10 as brain_board_Y50 (saved to the cart, not checked out, not paid; the older line Y45 deleted), 5 boards, THIS package: two part codes changed and no copper or placement (owner 2026-12-10: go ahead with the part swaps). All eight 49k9 are one line, C25897 (were C25897 x2 and C137969 x6); C326 4u7 0603 is the basic 16 V C19666 (was the extended 10 V C1705). The 25 MHz crystal was NOT swapped: the basic one is CL 12 pF / 50 ohm against the 10 pF / 30 ohm the oscillator is worked for. Form as before. BOM 143 of 143 matched, every row ticked, no shortfall. PREVIEW: all parts drawn as on the Y45 walk; neither changed part has a polarity. QUOTE for 5: PCB $64.75, assembly $695.80 (components $503.83 for 143 lines, feeders $132.33 -- UNCHANGED with one line fewer and one extended type fewer, so that fee is not a simple per-line charge), total $760.55 before shipping (was $760.88). BEFORE THAT: in the cart 2026-12-09 midday as brain_board_Y45 (the older line Y44 deleted), 5 boards, THIS package: FL1 / FL2 are the TDK ACM90V-701-2PL-TL00 C87510 (owner: swap if the board stays high quality): 8 A to 85 C against the Wurth part run at its 5 A rating, 80 V, 10 milliohm a line, 3,380 at the fab, $1.47 against $2.56. New 9 x 7 land on the old centres, same pin order; the copper at the eight pads re-laid, nothing else moved. Form as before. BOM 144 of 144 matched, every row ticked, no shortfall. PREVIEW: FL1 and FL2 drawn on their four pads each, pin 1 mark at the corner toward J1 / J2 as on the old part. QUOTE for 5: PCB $64.75, assembly $696.13 (components $504.12, feeders $132.33), total $760.88 before shipping (was $766.82). BEFORE THAT: in the cart 2026-12-09 morning as brain_board_Y44 (saved to the cart, not checked out, not paid; the older line Y42 deleted), 5 boards, THIS package: C153, C138, U211 and C235 moved 0.12 to 0.65 mm clear of the ribbon sockets' outlines (M11), nothing else changed. Form as before. BOM 144 of 144 matched, every row ticked, no shortfall. PREVIEW: every part on the board as before; the four moved parts were shifted, not turned. QUOTE for 5: PCB $64.75, assembly $702.07, total $766.82 before shipping. BEFORE THAT: in the cart 2026-12-09 night as brain_board_Y42 (saved to the cart, not checked out, not paid; the older line Y39 deleted), 5 boards, THIS package: U1 is the STM32H743IIT6 C89597 again (restocked, 1,281 at the fab, $10.10 each against $15.83 for the H753 that stood in for a night). Value-only on the kept board, no copper or placement changed. Form as before. BOM 144 of 144 matched, every row ticked, no shortfall. PREVIEW: U1 is drawn with its body again, pin 1 mark at the corner it had on the earlier H743 walks. QUOTE for 5: PCB $64.75, assembly $701.98 (components $509.97, feeders $132.33), total $766.73 before shipping (was $795.51). BEFORE THAT: in the cart 2026-12-08 late night as brain_board_Y39 (saved to the cart, not checked out, not paid; the older line Y37 deleted), 5 boards, THIS package: U1 is the STM32H753IIT6 C146558 (the H743 C89597 went from 319 to 0 at the fab that evening; owner: swap to the H753) and D208 the onsemi MM5Z10VT1G C242279 (the Diodes part was down to 9). Value-only on the kept board, no copper or placement changed. Form as before: 6 layers at 100 x 167.73, ENIG 1 U, epoxy filled and capped, 0.3 mm via, Remove Mark, confirm production file and parts placement both on and NOT automatic, Standard, top side, 5. BOM 144 of 144 matched, every row ticked, no shortfall. PREVIEW, 2D plan view: every part on its lands; U1 is drawn WITHOUT a body (the fab has no picture of the H753), so its pin 1 could not be read there -- its placement frame was measured on all 176 pads by number and is the H743's (rot 270), and the placement file row for U1 is unchanged. D208's frame is the old diode's (rot 0, pin 1 cathode on both). QUOTE for 5: PCB $64.75, assembly $730.76 (components $538.75, feeders $132.33), total $795.51 before shipping. BEFORE THAT: "
        "in the cart 2026-12-08 night as brain_board_Y37 (saved to the cart, not checked out, not paid; the older line Y34 deleted), 5 boards, THIS package: U2, C13, C19, C21, C22 moved so J8's plug has a way in, nothing else changed. Form as before: 6 layers detected at 100 x 167.73, FR4 TG135, 1.6 mm, green, ENIG 1 U, epoxy filled and capped, 0.3 mm via, Remove Mark, confirm production file and parts placement both on and NOT automatic, Standard, top side, edge rails by JLCPCB. BOM 144 of 144 matched, every row ticked, no shortfall. PREVIEW: opened, the moved parts NOT read one by one (the viewer would not hold a plan view); none of them was turned, only shifted, so their frames are the ones read before. QUOTE for 5: PCB $64.75, assembly $702.96, total $767.71 before shipping. Before that: "
        "in the cart 2026-12-08 (owner's request; saved to the cart, not checked out, not paid), 5 boards, this "
        "package's files after U39 became 74LVC1G17W5-7 (C151394; C6076 was at 4 in stock for 5 needed). Form: 6 "
        "layers detected at 100 x 167.73, FR4 TG135, 1.6 mm, green, ENIG 1 U, epoxy filled and capped, 0.3 mm via, "
        "Remove Mark, confirm production file and parts placement both on and NOT automatic, Standard, top side "
        "(every part is on top), edge rails by JLCPCB. BOM 144 of 144 matched, every row ticked on arrival (U39 "
        "included, 9 to be bought), no shortfall. PREVIEW, 3D: U39's body dot is on our pad 1 (the silk triangle's "
        "corner). QUOTE for 5 before shipping: PCB $64.75 (engineering $33.00, ENIG $18.70, board $12.00, confirm "
        "$1.05), assembly $703.42 (parts $511.41 for 144 lines, loading fee $132.33, SMT $19.19, setup $25.75, "
        "stencil $8.27, hand soldering $3.61, manual assembly $2.34, packaging $0.52), total $768.17; build 7-8 days "
        "PCB + 4-5 days assembly. Product description DIY - HS Code 902300. EARLIER WALKS: "
        "Walked on JLCPCB's order page 2026-11-30 as far as the quote, nothing saved to the cart or paid "
        "(10 boards, this package's files). Form: 6 layers, 1.6 mm, ENIG, epoxy filled and capped vias, "
        "0.3 mm via, Remove Mark, confirm production file and confirm parts placement both on and NOT "
        "automatic; nothing carried over from an earlier board. TIER: the page refused Economic "
        "('Economic PCBA allows max 80 extended part types'; the board has 111) -- Standard PCBA, as "
        "costed since. BOM: 147 rows detected, 146 confirmed. U39 (C6076) arrived unticked at quantity 0 "
        "(the fab names its package TSOP-5, our land SOT-23-5): ticked by hand, 14 pieces. The one row "
        "short is U13 / U14 (C24374260, 20 short): the pre-order part of M12; the page offers 'Do not "
        "place' and that was taken ONLY to reach the preview -- fab.py's part notes say never on a real "
        "order. PLACEMENT PREVIEW: the 15 parts the package could not measure were looked at one by one. "
        "Q4-Q8, Q208, Q209 (then C502976, the NCEP4090GU) previewed a quarter turn out as KiCad wrote them; a hand-entered "
        "frame (fab_frames.json: the fab numbers eight leads and a pad, ours one drain land) was uploaded "
        "and Q4, Q5, Q6, Q7, Q208, Q209 then showed the pin-1 dot on our pad 1 and the four leads on the "
        "four small lands (Q8 is the same frame at Q208's angle). FL1 / FL2 dot on pad 1. J201 / J202 lie "
        "along their lands (no polarising feature; hand frame). D2 / D3 / D12 / D13 are bidirectional. "
        "The package now lists 0 uncorrected. QUOTE (Standard, 10 boards, without U13 / U14 and "
        "shipping): PCB $78.85, assembly $1083.52 (parts $874.11 for 145 lines, loading fee $132.33, "
        "setup $25.75, stencil $8.27), total $1162.37; build 7-8 days PCB + 4-5 days assembly."
        " THIRD LOOK 2026-12-04, after the ports went to 100 W (STUSB4500QTR C2678061, SMCJ22A C3015346; this "
        "package, up to the placement preview only, nothing saved to the cart or paid, the quote NOT re-read): BOM 144 "
        "lines, all matched, D11 / D15 and U13 / U14 ticked with no shortfall; U39 again unticked. PREVIEW, 2D: U13 and "
        "U14 show the pin-1 dot on our pad 1; D11 / D15 show the fab's + mark on our pad 2 (the anode, on the socket "
        "ground), the same reading D14 / D16 / D24 give with their cathodes on VSTBY. Littelfuse's C2760752 was dropped "
        "because the preview drew it as bare pads (no footprint in the fab's library). A FOURTH WALK the same evening went "
        "to the quote with this package (nothing saved to the cart or paid): 6 layers detected at 100 x 167.73, 10 boards, "
        "ENIG, epoxy filled and capped, 0.3 mm via, Remove Mark, confirm production file and parts placement both on and "
        "not automatic, Standard (the page adds two 5 mm edge rails: 167.73 x 110). BOM 144 of 144 matched, no shortfall; "
        "U39 (C6076) again arrived unticked at 0 and was ticked (14). QUOTE for 10 before shipping: PCB $78.85, assembly "
        "$1142.75 (parts $933.29 for 144 lines, loading fee $132.33, SMT $34.30, setup $25.75, stencil $8.27, hand "
        "soldering $3.61, manual assembly $4.65, packaging $0.55), total $1221.60; build 7-8 days PCB + 4-5 days assembly. FILES REBUILT 2026-12-07, NOT RE-WALKED: the second USB link (MCU2_DP / MCU2_DM, U1.95 / .94 to U37.6 / .5), six short nets re-laid beside it and the power-via joins of cadkit b76f20f; no part added, moved or changed, so the rows, the placements and the quote of the fourth walk stand for the parts -- upload the new zip and look at the preview once more before paying."
        " SECOND WALK, the same day, after the HUSB238 swap (this package; as far as the quote, nothing saved to the cart "
        "or paid): 6 layers detected at 167.73 x 100, 10 boards, ENIG, epoxy filled and capped, 0.3 mm via, Remove Mark, "
        "confirm production file and parts placement, Standard. BOM: 144 lines, all matched; U13 / U14 HUSB238_002DD "
        "(C7471904) and Q4 / Q5 DMP4015SPS-13 (C155290) arrive ticked at quantity 20 with no shortfall; U39 (C6076) again "
        "arrives unticked at 0 and was ticked (14). PREVIEW, 2D: U13 and U14 show the pin-1 dot on our pad 1 (the silk "
        "triangle's corner); Q4 and Q5 show the dot on our pad 1 with the lone gate lead beside the three source leads, as "
        "Q6 beside them does from its own frame. QUOTE (Standard, 10 boards, without shipping): PCB $78.85, assembly "
        "$1097.34 (parts $889.07 for 144 lines, loading fee $132.33, SMT $33.11, setup $25.75, stencil $8.27, hand "
        "soldering $3.61, manual assembly $4.65, packaging $0.55), total $1176.19; build 7-8 days PCB + 4-5 days assembly."
    ),
}
