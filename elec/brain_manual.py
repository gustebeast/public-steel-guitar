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
        'U16 A0/A1 GND = 0x40. U13/U14 VSEL floating = 5 V default (DS46176 Table 4, FA02 parts). U34 '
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
        ' A max (C77241 p.9). FL1/FL2 are common-mode (DC cancels), 5 A rated vs 3.25 A.'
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
        'OPT_EMIT / PF0-PF1 analog until OPT_VBUS_EN and OPT_FAULT_N (FIRMWARE_NOTES). PD ports: AP33772S '
        'SDA/SCL rated -0.3 to 7 V absolute (DS46176 p.5), so the 10k pull-ups meet no clamp in an unpowered '
        'part. Audio: crosses only ISO7741 / ISO7740 / ISO7710 and K1; each isolator side is powered by, and '
        'wired only to, its own domain (side 1 +3V3D with U1, side 2 the audio rail with U2 / U3 / U10). '
        'TS3USB221/221A Ioff +-2 uA at VCC = 0 (SCDS220 p.5, SCDS277 p.5); LVC06A / 2G06 / 1G17 '
        'partial-power-down Ioff (SCAS596N p.1).'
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
        'STM32H743IIT6 C89597 (DS12110 Rev 10 Fig 9 p.59 + Table 9 LQFP176 column: 6 VBAT, '
        '14/22/48/61/71/90/102/113/126/135/148/158 VSS, 15/23/36/49/62/72/82/91/ 103/127/136/149/159/172 VDD,'
        ' 29/30 PH0/PH1, 31 NRST, 37 VSSA, 38 VREF+, 39 VDDA, 81/125 VCAP, 114 VDD33USB, 120-123 PA9-PA12, '
        '124 PA13, 137 PA14, 128/129 PH13/14, 166 BOOT0, 171 PDR_ON). TS3USB221RSER C130085 (SCDS220I p.3) '
        'and TS3USB221ARSER C128396 (SCDS277 p.3): 1 1D+ 2 1D- 3 2D+ 4 2D- 5 GND 6 OE 7 D- 8 D+ 9 S 10 VCC; '
        "U17/U38/U209/U213 straight, U210 both pairs on the '-'/'+' swap consistently (LEV_H = D- carries "
        'FLASH_DP and CANB_H). TUSB321RWBR C139392 p.3. SN74LVC1G17DBVR C7836 (SCES351V p.3: 1 NC 2 A 3 GND 4'
        ' Y 5 VCC). SN74LVC06APWR C7807 (SCAS596N p.1 PW). SN74LVC2G06DBVR C402162 (SCES307J p.3). TCAN3413 '
        '(SLLSFS8 p.3: 1 TXD 2 GND 3 VCC 4 RXD 5 VIO 6 CANL 7 CANH 8 STB). SN74LVC1G139DCTR C2653260 p.3 (Y0 '
        '= 7 open). CH334P C5373042, SN65HVD230DR, USBLC6-2SC6 C7519: as quality A4 (read 2026-11-18/26).'
    ),
    # digital group
    "M39": (
        "Quality 'unconnected' record read pin by pin. U1: 83 unused GPIO with no pad; RM0433 reset state is "
        "analog mode, and firmware keeps them analog (ST AN4899's low-power treatment), as optical.py M39; no"
        ' spare brought out (SWD + USART1 + the CM5 reach the part); PC14/PC15 (LSE) open. U35 TUSB321: '
        'OUT1/OUT2/DIR/VCONN_FAULT are open-drain outputs, left open; PORT open = DRP by the pin table. U37 '
        'CH334P: DS3/DS4 (pins 3-6) open, downstream ports with internal 15k pull-downs; RESET#/PGANG open on'
        ' internal pull-ups. U39 pin 1 is NC (SCES351V). U203 Vref is an output, open (SLOS346). U214 Y0 '
        'output open. U36/U221 TPS259470: FLT, AUXOFF open-drain outputs open, DVDT/ITIMER open = fastest / '
        'default (Table 6-1 permits). U33.7 / U34.7 are NC per SLLSEP4K / SLLSER9E. U13/U14 AP33772S: FLIP '
        'and LED (outputs) open; DP/DN unused (moisture sensing); NC pins 2/10/14/21 open; GPIO (FA02) powers'
        ' up input-disabled, output-disabled, no pull (DS46176 Table 14: register 00h); VSEL floating = 5 V '
        '(Table 4). J1/J2/J7 SBU A8/B8 open (USB 2.0). U5/U205/U212 PG/FAULT/CC/CDC open-drain or flag '
        'outputs open.'
    ),
    # errata (2026-11-29)
    "M35": (
        'U1 STM32H743: ES0392 Rev 16 read for rev V, and the items this board uses are in brain_board '
        'FIRMWARE_NOTES (FDCAN 2.24.3/4, USART 2.20.3/4, I2C 2.19.3/4/9, ADC injected/dual, TIM 2.16.2, OTG '
        '2.25.6/7, backup domain 2.2.32). Non-ST parts: no maker errata is published for AD8402, AP33772S, '
        'AP2112K, AP2114H, USBLC6-2SC6, CH334P or B0509S-1WR3, so each datasheet was read for usage limits. '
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
        'Cathode-band parts: SS34 C8678 (D14/D16/D24, K on VSTBY, OR-ing); SMBJ22A C224015 (D11/D15, K on '
        'VBUS); SMCJ26A C310042 (D203, K on +24V); SMF24A C169430 (D201, K on VIN_BRAIN); SMF6.0A C178260 '
        '(D25, K on SVC_VBUS); 1N4148WT C917006 (D217, K on BST_BST; D4, K on V5_PRE across the relay coil); '
        'BAT54WS C124205 (D213, K on SW_GATE from PWR_HOLD; D221, K on EN5 from FLASH_EN_D; D28, K on SVC_ID); '
        'BZT52C10T C248313 (D208, K on SW_SENSE); BZT52C12T C507911 (D212, K on VIN_BRAIN over the PFET '
        'gate; D20/D21 and D22/D23 anti-series, common anode on P*_GCLAMP). '
        'Numbered pins: PESD2USB5UX C3709087 (D219/D220/D222: pins 1/2 = K1/K2 on the lines, pin 3 = common '
        'anode on GND, sheet p.2). KENTO LEDs D18/D218 number the anode pin 1, so PART_NOTES on C2286 / '
        'C12624 put the cathode corner on pad 1; D18 has K on GND, and D218 has K on CM5_LED_nACT (active '
        'low). Bidirectional, either way round: LESD5L5.0CT1G (D2/D3/D12/D13) and TPD1E10B06 (D5/D7). '
        'C313/C314 MA50V330M10X12: + on +24V, + side marked by the chamfered base corners (sheet p.2).'
    ),
    # ratings (2026-11-29)
    "M5": (
        'voltage_check.py --declare on the 2026-11-29 netlist: 1839 pins, 1657 checked, FAIL 0, SUSPECT 0, '
        'UNVERIFIED 0. The 14 FAULT lines are fault-only levels (a shorted conductor), not steady or transient. '
        'Fixed in this review: +5V_A at LP2985 non-A +-4 % (SLVS522O p.5: 5.20 / 5.36 V); VIN_BRAIN at the '
        'port clamps D11/D15 SMBJ22A (29.1 V at 4.3 A), since R112 4 mR ties it to VIN_BUS, so L202 FXL0630 '
        '(VW 30 V max, cjiang p.14) holds; ISO9_RAW 10.8 / 11.5 V against the YLPTEC sheet (+-15 % envelope, '
        '+-1.2 % line, 0.03 %/C: 10.6 V worst); +3V3_HUB seeded; R41 (C871499, 200 V), Q230/Q231 (BSS138 '
        '50 V / 20 V) and Y2 now rated. Caps: C92/C93 22 uF 35 V on VIN_BUS at 29.1 V peak (83 %), 21 V '
        'steady (60 %); every 50 V part <= 75 %. Currents: J1/J2 and FL1/FL2 5 A against 3.25 A; R112 '
        '0.26 W at 8 A; F203 1.70 / 3 A; J240 1 A per contact against 0.5-0.75 A per way. F201 (4 A) carries '
        'the CM5 input and limits a soft fault; it opens only at 10 A (JDT p.2), so a hard U205 short is '
        "the chargers' OCP. The description now says so."
    ),
}
