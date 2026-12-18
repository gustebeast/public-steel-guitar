"""Fab outputs -- gerbers, drill, BOM and CPL, one zip per board.

    python3.12 cadkit/kicad.py elec/fab.py                # every board
    python3.12 cadkit/kicad.py elec/fab.py lever_sensor   # just one

The machinery is cadkit's (`cadkit/pcbflow/fab_package.py`: what a package contains, every check
it runs before it will write one, and why rotation cannot be solved here are documented
there). THIS file is what is ours: which boards the instrument has, which LCSC part each
value is ordered as, the order-form settings, and the check that holds BOM.md against the
packages just built.
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from cadkit.pcbflow import fab_package as _fab  # noqa: E402

# SIX boards: the power board merged into motor_ctrl, and the optical pickup landed
# (both 2026-09-15). This is now the whole instrument.
# ...plus the two FRET LIGHTING boards (2026-09-29), which are one design in
# elec/fret_led.py cut to two panels -- see that module. `foot_led` was the OTHER
# lighting job, the one that fired down at the player's feet (gone with v1, 246f34fe). (The single side-mount
# `led_strip` both replaced is gone, 2026-10-01.)
# THE INSTRUMENT'S BOARDS (user 2026-11-13 architecture, lead's BOM swap): the output
# board IS the brain (CM5 + H743, brain.py built onto it) and the field connectors are on
# the passive connector board. motor_ctrl, output_panel and pi_cap left the count here;
# their generators and fab outputs stay as the locked R1 record (r1-boards-locked).
BOARDS = ("can_tee", "lever_sensor", "brain_board", "connector_board",
          "optical", "optical_board", "ui_board", "fret_led")
# fret_led is the v2 deck's one board (2026-12-03); fret_led_mid / _key were the v1 pair (git).
# optical_board is the optical pickup's R2 (elec/optical_board.py, 2026-12-03); "optical" is R1, kept as the record.
# foot_led_a / _b left with the v1 chassis they lit (main 246f34fe): a foot light for the
# direct instrument is re-authored against its body when it is wanted; brain J4 keeps the
# LED_DROP socket for it.

# ── SOURCING ─────────────────────────────────────────────────────────────────
# ONLY codes the repo already recorded, keyed by the part VALUE as the netlist
# carries it. Nothing is inferred: an entry here means a human wrote that number
# down somewhere in elec/ or BOM.md, and a blank means the decision has not been
# made. See the module docstring on why blank beats a guess.
#
# HOW A PART IS CHOSEN, AND WHEN ONE MAY BE SWAPPED (owner, 2026-12-10). In this order:
#   1. QUALITY: the part does its job in the circuit with the margin the board's notes ask for.
#   2. STOCK, at JLCPCB only (they solder it; no consignment). A part with NO drop-in must be deep in
#      stock and restocked: a wait for a restock fails. A part WITH a one-for-one replacement -- same
#      land, same pins, every rating equal or better, nothing firmware can see -- may sit on thinner
#      stock, because the next order takes its replacement and the board does not change. Record that
#      replacement in elec/part_alternates.py.
#   3. FEES: a basic part over an extended one (about 3 USD a type on Economic assembly, a loading fee a
#      type on Standard), and ONE value where two near-duplicates would both do -- a resistor that only
#      needs AT LEAST X may be the cheaper or commoner X + Y when that is only more headroom.
# A REVISION IS ONE BOARD TO FIRMWARE. Boards are ordered through the year; every board of a revision
# runs the same firmware build. A swap that firmware could notice (an address, a pin, a threshold, a
# gain or divider ratio it relies on, an ID it reads) is not a swap: it is a new revision.
LCSC = {
    # the brain board's PD power half (brain_board.py / output_split.py, 2026-11-13)
    "AP33772SDKZ-13": "C24374260",  # Diodes USB PD sink, W-QFN4040-24: the -FA01 (owner 2026-11-30). 0 on JLC's shelf: a Pre-order part there (est. $3.72, 2026-11-30), bought ahead. -FA02 is C50341643
    "LM74700QDBVRQ1": "C2941042",   # TI ideal-diode controller, SOT-23-6
    "NCP15XH103F03RC": "C77131",    # Murata 10k NTC 0402, the AP33772S OTP sensor
    "SS34": "C8678",                # MDD 40 V 3 A Schottky, SMA
    "KT-0603R": "C2286",            # KENTO red 0603 LED
    "S8B-XH-A": "C157914",          # 8-way side-entry XH, motor tee trunk
    "DSHP01TSGER": "C3293141",      # 1-position slide DIP switch, the tee's terminator; 21,200 stock
    "2.54-2*20P": "C5124634",       # 2x20 female header, the pi_cap's Pi socket
    "B6B-PH-K-S": "C131342",        # B6B-PH-K-S(LF)(SN) -- motor_ctrl J5, the Pi's 5 V out
    "B4B-PH-K-S": "C131334",        # B4B-PH-K-S(LF)(SN) -- motor_ctrl J4, the USB lead; 110k stock
    "S6B-PH-SM4-TB": "C265405",     # S6B-PH-SM4-TB(LF)(SN) -- pi_cap J2, the Pi's 5 V in; 5,510 stock
    "S4B-XH-A": "C157925",          # S4B-XH-A(LF)(SN), through-hole side entry -- pi_cap J6 (foot drop)
    "S4B-PH-K-S": "C157926",        # S4B-PH-K-S(LF)(SN), 4-way THT side-entry PH: the 11
                                    # lever/pedal J1 + J2 (bus in / out; were one S8B-PH-SM4-TB,
                                    # C265121, until 2026-10-19). 39,976 in stock that day.
    "S4B-PH-SM4-TB": "C265102",     # 4-way side-entry PH: motor_ctrl J2/J6 (bus B,
                                    # split so each half unplugs from under the
                                    # instrument). Same family as the 8-way above.
                                    # Verified 2026-09-25: 28,934 in stock.
    "SN65HVD230DR": "C12084",       # CAN transceiver: bus B on motor_ctrl, the lever boards
    "TCAN3413DR": "C22433320",      # TI, SOIC-8, +-58 V bus fault: bus A on motor_ctrl; 13,888 (2026-10-06)
    "NUP2105LT1G": "C14486",        # onsemi dual CAN-line TVS, 24 V stand-off, SOT-23; 273,420
    "LMR16006XDDCR": "C87080",      # 60 V 0.6 A buck, lever + motor controller
    "TYPE-C-31-M-12": "C165948",    # USB-C receptacle, motor controller + panel
    "PTCFW-H22A-005": "C54829820",  # YUWENFA USB-C 16P, 48 V / 5 A, TYPE-C-31-M-12's land; 3,835 on 2026-11-13 (output_power J1/J2)
    "HX-TYPE-C 16P 180 LC-B H10.0": "C49261584",  # motor_ctrl R2 J4: vertical USB-C, THT; 1,765 (2026-11-03)
    "CH32V203G6U6": "C5142280",     # lever board MCU until 2026-11-03 (rev 1)
    "CH32V203C8T6": "C3001172",     # lever board MCU since 2026-11-03: USBFS on PB6/PB7; 9,420 on 2026-11-03
    "CH32V307WCU6": "C5142795",     # motor controller MCU
    "TLE5012BE1000": "C123083",     # the lever board's angle sensor since 2026-12-03 (16,663 at JLCPCB that day)
    "AO3400A": "C20917",            # logic-level N-ch FET; the optical board's Q1 too
    # ── the optical board, every line checked against the manufacturer's datasheet on
    # 2026-09-17 (pinout verified pin by pin, not just the package) ──────────────────
    "STM32H753IIT6": "C146558",     # the brain board's since 2026-12-08: the H743 with CRYP / HASH, same LQFP176 pinout; 82 that night
    "STM32H743IIT6": "C89597",      # LQFP176; pins re-derived from ST's CubeMX symbol. The brain board's again since 2026-12-09 (1,281 in stock)
    "USB3300-EZK-TR": "C108383",    # ULPI PHY, QFN-32 5x5; 17,431 in stock 2026-10-05
    "USBLC6-2SC6": "C7519",         # ESD array, SOT23-6L: 1 IO1 2 GND 3 IO2 4 IO2 5 VBUS 6 IO1
    "TLV9062IDGKR": "C398356",      # dual TIA, VSSOP-8 -- same die as the TLV9064 it
                                    # replaced (TI SBOS839); 34k stock vs the quad's 107
    "TLV9061IDBVR": "C398358",      # mid-rail buffer -- DBV, NOT the DCK part once ordered
    "AP2114H-3.3TRG1": "C150716",   # 3V3 digital LDO, ceramic-stable: 1 GND 2 VOUT/tab 3 VIN;
                                    # 11,540 in stock 2026-10-04 (optical U8)
    "TPS7A2033PDBVR": "C2862740",   # 3V3 analog LDO, ceramic-stable: 1 IN 2 GND 3 EN 4 N/C 5 OUT;
                                    # 203,032 in stock 2026-10-04 (optical U9)
    "LTE-C9901": "C2683614",        # 940 nm emitter, 0603, Lite-On DS50-2017-0074:
                                    # 8 mW/sr typ @20 mA, 65 deg FULL, 0.98 tall, 60 mA DC
    "PD15-22B/TR8": "C161211",      # Everlight PIN photodiode, 940 nm peak, 11k stock (2026-09-21)
    "TLV320ADC5140IRTWR": "C2876368",  # TI 4-ch audio ADC, WQFN-24 RTW, pin and register twin of the ADC3140; 1,299 stock (2026-12-09)
    "TLV320ADC3140IRTWT": "C1852021",  # TI 4-ch audio ADC, WQFN-24 RTW, 306 stock (2026-09-21)
    "S4B-XH-SM4-TB": "C161861",     # the (LF)(SN) form, 20,992; the bare listing is 0
    # Crystals are specified by PART, not by frequency -- see the note beside Y1.
    # Inductors are specified by PART too -- see the note beside L1. Isat 1.35 A
    # worst case against the TPS560430's 1.4 A maximum current limit, which is the
    # number TI tells you to size against.
    "WPN4020H4R7MT": "C98363",       # 4.7 uH, 4x4x2.0 closed-circuit, Isat 4.0 A (optical L1)
    "FXL0630-4R7-M": "C167220",      # 4.7 uH, 6.45x6.6x2.8 molded, 6 A / 9 A (brain_board L1, merged)
    "SWPA5040S4R7MT": "C48496",      # 4.7 uH, 5x5x4.0 shielded, Isat 3.50 A min (the LED bucks)
    "LMR33630BDDAR": "C544370",      # the same 1.4 MHz buck in the padded HSOIC-8 (fret_led U10, elec/buck_cell_dda.py)
    "LMR33630BRNXR": "C2071384",     # the 1.4 MHz RNX part (the LED bucks, elec/buck_cell.py; optical U13)
    # -- motor_ctrl's parts that were values and not parts until the 2026-10-04 review --
    "PNR3015-150M": "C19634062",     # APV 15 uH 3015, Isat 1.4 A guaranteed; 906 (LMR16006 L1).
                                     # Fits: ANR3015T470M C7427088 (0.43 A, 14.9k)
    "VLS6045EX-6R8M": "C415364",     # TDK 6.8 uH 6045, Isat 4.7 A, 36 mOhm; 4,123 (5 V buck
                                     # L2). Nearest: Sunlord SWPA6045S6R8MT C57254 (4.3 A)
    "JFC1206-1100FS": "C136343",     # JDT 1206 fuse 1 A 63 V; 96,232
    "JFC1206-1200FS": "C136345",     # JDT 1206 fuse 2 A 63 V; 11,363 on 2026-10-05 (foot_led_a F1)
    "JFC1206-1300FS": "C136347",     # JDT 1206 fuse 3 A 63 V; 37,944
    "JFC1206-1400FS": "C136349",     # JDT 1206 fuse 4 A 63 V; 45,541
    "JFC1206-1150FS": "C136344",     # JDT 1206 fuse 1.5 A 63 V, 240 mohm cold; 5,908 on 2026-10-07 (motor_ctrl F1)
    "DSS16": "C7467023",             # FUXINSEMI, SOD-123 1 A 60 V Schottky; 8,105 on 2026-10-07 (the buck catch diodes)
    "SMCJ26A": "C310042",            # Brightking, SMC, unidirectional 1.5 kW: 28.9-31.9 V, 42.1 V at 35.7 A; 23,395 stock (the R2 rail clamp, brain D3 / brain board D203)
    "SMCJ24A": "C310039",            # Brightking, SMC, unidirectional 1.5 kW: 26.7-29.5 V, 38.9 V at 38.6 A; 12,745 on 2026-10-07
    "SMBJ5.0A": "C83333",            # Littelfuse, SMB, unidirectional; 26,310
    "LESD5L5.0CT1G": "C5274293",     # LRC 0.5 pF bidirectional 5 V clamp, SOD-523; 12,023
    "TAXM12M4RFBCCT2T": "C133337",   # Yajingxin 12 MHz 3225, CL 12 pF, ESR 80 ohm max
    "TS5A3159DCKR": "C46388",        # SPDT analog switch, VIH 2.4 V at 5 V
    "RK73B3ATTE2R0J": "C5139521",    # 2 ohm 2512, KOA: optical R44, the 24 V input damper,
                                     # chosen for its one-pulse curve; 3,354 in stock 2026-10-05
    "FRC2512F1R20TS": "C2960682",    # FOJAN 1.2 ohm 1 % 1 W 2512: optical R54, U8's input drop; 11,740 on 2026-10-31
    "BLM18KG601SN1D": "C85833",      # 0603 bead, 600R@100MHz, 1.3 A, DCR 150 mohm
    "1N4148WT": "C917006",           # SOD-523 switching diode, 75 V 150 mA
    "TAXM8M4RFDCET2T": "C403948",    # Yajingxin 8 MHz 3225, CL 12 pF, ESR 250 ohm max;
                                     # 75,154 in stock 2026-10-04 (motor_ctrl HSE)
    "TAXM25M4RDBCCT2T": "C403946",   # Yajingxin 25 MHz 3225, CL 10 pF, ESR 30 ohm max;
                                     # 7,232 in stock 2026-10-04 (optical MCU HSE)
    "CJO05-240003320B30": "C712738",   # JSCJ 24 MHz 3.3 V CMOS oscillator, 3225; PHY reference
    # ── sourced 2026-09-17 from JLCPCB's own parts API, not from memory ──────────
    # Each line names the listing's exact model and the stock it showed, because a code
    # with no source is the thing this file exists to refuse. Picked by EXACT model and
    # genuine manufacturer; where a listing was the bare MPN at 0 stock and its (LF)(SN)
    # tin-plated form was stocked, the stocked form is the same part as ordered from JST.
    "B4B-PH-SM4-TB": "C160354",     # JST B4B-PH-SM4-TB(LF)(SN), SMD top entry, 100 V 2 A (connector board J2 / J3 until 2026-12-04)
    "DB2ERC-3.81-4P-BK": "C2938681",  # DORABO 3.81 mm pluggable header, right angle, 4-way, black, 300 V 8 A; 1,650 stock 2026-12-04 (connector board J2 / J3)
    "DB2EK-3.81-4P-BK-S": "C2938680", # its plug, M2 slotted screws, 28-16 AWG; 1,830 stock -- the mating half (tools/lcsc_prices.PLUGS)
    "B4B-XH-A": "C144395",          # JST B4B-XH-A(LF)(SN), stock 60,424
    "TLC5971RGER": "C543004",       # 12-ch 16-bit constant-current LED driver, VQFN-24 (fret_led, foot_led)
    "XL-5050RGBW": "C7371891",      # XINGLIGHT RGBW 5050, separate anodes/cathodes (fret_led, foot_led)
    "S6B-PH-SM4-TB": "C265405",     # 6-way side-entry PH, the LED strip's chain connector
                                    # and pi_cap J3, 5 V + SPI out to the strip
    "S4B-XH-SM4-TB": "C161861",     # S4B-XH-SM4-TB(LF)(SN), 20,777 -- pi_cap J2/J4,
                                    # side entry so they fit UNDER the cap (see there)
    "YZF0002-38080-02": "C5203987", # side-mount SMD pogo, 24 V / 12 A: the fret seam, x6 a side
    "B2B-XH-A": "C158012",          # JST B2B-XH-A(LF)(SN), stock 381,008 -- sourced
                                    # 2026-09-19 by asking the catalogue, and it is the
                                    # (LF)(SN) trap again and not a preference: the BARE
                                    # "B2B-XH-A" listing is C19272845 with ONE piece in
                                    # stock. Same shape as S4B-XH-SM4-TB and B4B-XH-A.
    "S4B-XH-A": "C157925",          # JST S4B-XH-A(LF)(SN), stock 88,547
    "LMR33630ADDAR": "C841384",     # TI, ESOP-8 (= HSOIC-8 PowerPAD), stock 6,730
    "KPJX-4S-S": "C2875467",        # Kycon KPJX-4S-S, 4-pin power jack; stock 44 on
                                    # 2026-10-01 -- THIN: check before a build of 10
    "MX126-5.0-02P": "C5188434",    # MAX MX126-5.0-02P-GN01-Cu-S-A, stock 48,416
    "MX128-5.0-02P-Y": "C5188463",  # MAX MX128-5.0-02P-GN01-Cu-Y-A, slotted, stock 1,353 on 2026-10-30 -- output_panel R2 J8 (R2-3)
    "TUSB320LAIRWBR": "C132554",    # TI USB-C role detect, X2QFN-12; 2,603 on 2026-10-30 -- THIN
    "TS3USB221RSER": "C130085",     # TI USB 2:1 switch, UQFN-10; 64,390 on 2026-10-30
    # brain_board's U205 swap and the service port / flash mode (2026-11-17)
    "TPS552892QWRYQRQ1": "C22375748",  # TI 36 V 8 A buck-boost, VQFN-HR-21 3x5: the CM5's 5 V
    "TPS259470ARPWR": "C3662799",   # TI eFuse, adjustable OVLO, auto-retry, RPW QFN-10 2x2: the CM5's rail (BRAIN_CM5_PROTECT efuse); 4,872 on 2026-11-22
    "TPS22965DSGR": "C122837",      # TI 6 A load switch with QOD, WSON-8: the CM5's rail
    "TUSB321RWBR": "C139392",       # TI USB-C CC logic, GPIO only, X2QFN-12; 2,542 on 2026-11-17
    "TPS2552DBVR": "C46506",        # TI current-limited switch, active-low EN; 9,800 on 2026-11-17
    "CH334P": "C5373042",           # WCH USB 2.0 4-port hub, QFN-16 3x3; 27,419 on 2026-11-17
    "STUSB4500QTR": "C2678061",     # ST USB PD sink, QFN-24 4x4: brain U13 / U14 since 2026-12-04 (owner: 100 W a port); 5,403 at JLC that day, extended
    "SMCJ22A": "C3015346",          # EIC Semicon SMC TVS, 1.5 kW, 24.4-26.9 V breakdown, 35.5 V at 42.3 A (its sheet p.2): brain D11 / D15 under the STUSB4500's 28 V; 2,375 at JLC 2026-12-04. NOT Littelfuse C2760752: the fab's library has no footprint for it, so the preview draws bare pads
    "HUSB238_002DD": "C7471904",    # Hynetek USB PD sink, DFN-10 3x3: brain U13 / U14 since 2026-11-30 (owner: a shelf part); 10,705 at JLC that day
    "DMP4015SPS-13": "C155290",     # Diodes -40 V P-FET, PowerDI5060-8: brain port switches Q4 / Q5 since 2026-11-30; 2,503 at JLC that day
    "74LVC1G17W5-7": "C151394",     # Diodes Schmitt buffer, SOT25 on the SOT-23-5 land: brain U39 since 2026-12-08 (C6076 was down to 4); 10,538 at JLC that day
    "74LVC1G17GV,125": "C6076",     # (U39 until 2026-12-08, now its named alternate) Nexperia Schmitt buffer, SOT753 / SC-74A on the SOT-23-5 land: brain U39 since 2026-11-30; 2,302 at JLC that day
    "SN74LVC1G17DBVT": "C2862344",  # TI, the same function and pinout on the small reel: U39's named alternate since 2026-11-30 (16 in stock that day; C7836 read 4)
    "SN74LVC1G17DBVR": "C7836",     # TI Schmitt buffer, SOT-23-5; 613 on 2026-11-17 -- THIN (UMW C7394021 7,026)
    "SN74LVC06APWR": "C7807",       # TI hex inverter, open drain, TSSOP-14; 6,879 on 2026-11-17
    "SN74LVC2G06DBVR": "C402162",   # TI dual inverter, open drain, SOT-23-6; 8,555 on 2026-11-17
    "TPS22918DBVR": "C131941",      # TI 2 A load switch, SOT-23-6; 66,391 on 2026-11-17
    "X322512MOB4SI": "C70565",      # YXC 12 MHz 3225, CL 12 pF; 133,527 on 2026-11-29 (brain Y2; was the 20 pF C9002)
    "SMF6.0A": "C178260",           # SOD-123FL TVS, 6 V stand-off, 200 W; 182,665 on 2026-11-17
    "SMBJ22A": "C224015",           # Littelfuse SMB TVS, 22 V stand-off, 600 W: the output power half's port clamps
    "SMF24A": "C169430",            # SOD-123FL TVS, 24 V stand-off, 200 W; 99,839 on 2026-10-30
    "INA226AIDGSR": "C49851",       # TI power monitor, VSSOP-10; 42,364 on 2026-10-30
    # The two CLASS lines whose pinout the netlist actually writes out, so a part can be
    # checked against it pin for pin rather than chosen by name:
    "NMJ6HCD2": "C368502",          # Neutrik 1/4 in TRS jack, THT. 1350 in stock 2026-10-02
                                    # (it was at ZERO on 2026-09-17 and sat in OPEN_VALUES)
    "SQD50P06-15L": "C3281500",     # Vishay SQD50P06-15L_GE3, P-ch 60 V 15.5 mOhm TO-252;
                                    # 6,668 in stock 2026-10-04 -- the output panel's power
                                    # switch. Same pinout: NCE60P50K (28 mOhm), AOD409 (40)
    "2N7002": "C8545",              # CJ 2N7002 SOT-23, JLC basic part, 1.6 M in stock
    "BSS138-7-F": "C40912",         # Diodes BSS138-7-F SOT-23, Vth 0.5-1.5 V; 398,850 on 2026-11-29 (brain Q230/Q231 CM5 pass gates)
    "MM5Z10VT1G": "C242279",        # onsemi 10 V zener, SOD-523, VZ 9.4-10.6 V, pin 1 cathode; 3,192 on 2026-12-08 (the brain board's D208).
                                    # MDD BZT52C10T C2993010 was tried first: the fab's library has no footprint for it, so no rotation to check
    "BZT52C10T-7": "C248313",       # Diodes Inc 10 V zener, SOD-523; 3,376 in stock
                                    # 2026-10-04. Alternates in the footprint: BZX584C10,
                                    # MM5Z10VT1G
    "B6B-XH-A": "C144397",          # JST B6B-XH-A(LF)(SN), 38,933 in stock 2026-10-04 --
                                    # the motor board / output panel power + switch cable
    "TPS2553DBVR": "C55266",        # TI current-limited switch, SOT-23-6 (motor_ctrl U6, pi_cap U1); 58,077 in stock
                                    # 2026-10-04 -- motor_ctrl U6, bus B's 5 V
    "PZ1.27-2x8P": "C22438114",     # the same family's 2x8, for the UI board's 16-way
    "PZ1.27-2x8P ZZ": "C22438123",
    # 2026-11-17: the brain board's ribbons, SMD as their lands (the ZZ values they carried
    # are the THROUGH-HOLE parts). JLC parts API: 1,105 / 875 in stock; no 1.27 mm shrouded
    # header is stocked (the box-header listings read 0), so both are plain.
    "PZ1.27-2x10P TP": "C41376042",  # HX, 2x10 1.27 SMD vertical: brain_board J4 (optical ribbon)
    "A127M05-0B30P51-H10A40": "C41427104",  # JXTCONN 2x15 1.27 SMD vertical, 1 A: brain J240 + connector_board J1
    # connector board R1 (2026-11-30, the active board): stock read at JLC that day
    "TMC2209-LA-T": "C2150710",     # Trinamic step/dir driver, QFN-28 5x5; 22,715
    "TL431BIDBZR": "C41283",        # TI 0.5 % shunt reference, SOT-23: the VM clamp; 89,614
    "BAT54A": "C181199",            # Hottech dual Schottky, common anode, SOT-23: the reset strobe's AND; 155,885
    "BAV70": "C68978",              # CJ dual diode, common cathode, SOT-23: the DIAG OR; basic, 508,087
    "B5819W": "C8598",              # CJ B5819W SL, 40 V 1 A Schottky SOD-123: the 3V3 buck's catch diode; basic
    "FNR3015S470MT": "C167766",     # cjiang 47 uH 0.43 A shielded, 3 x 3 x 1.5: the 3V3 buck; 29,769
    "MA50V220M10x10": "C46550473",  # jieerrui 220 uF 50 V conductive polymer, 10 x 10: VM bulk; 30,062
    "CRCW251210R0FKEGHP": "C2073542",  # Vishay 10R 1.5 W pulse-proof 2512: the clamp's load; 1,878 -- THIN for 4 a board
    "LMR33640DDDAR": "C1852154",     # TI 4 A buck, DDA HSOIC-8, 1 MHz: brain_board U5; 2,358 in stock  # its STRAIGHT sibling (brain J5, vertical): 1,580 on 2026-11-13
                                    # ribbon; 2050 in stock 2026-10-04
    "PB-22E85-S-5.7C-C-W": "C22462024",   # Legion self-locking push switch, 2P2T, THT,
                                    # 12 V 0.3 A; 2535 in stock 2026-10-04. The power button.
    "MCP4261-103E/ST": "C185580",   # dual 10k digital pot, TSSOP-14 -- 96 in stock on
                                    # 2026-10-08 and no thicker MCP42x1 listing: REPLACED
                                    # on output_panel by the part below; kept for the record
    "AD8402ARZ10": "C578716",       # Analog Devices dual 10k SPI pot, SOIC-14 (AD8402ARZ10-REEL);
                                    # 2,460 in stock 2026-10-08
    "TLV9061IDBVR": "C398358",      # TI, SOT-23-5: 1 OUT 2 V- 3 IN+ 4 IN- 5 V+ -- exact
                                    # match to U7/U8. Stock 301,906. Same family as the
                                    # optical board's TIAs. RRIO, 5.5 V max on a 5 V rail.
    "AP2112K-3.3TRG1": "C51118",    # Diodes Inc, SOT-23-5: 1 IN 2 GND 3 EN 4 NC 5 OUT --
                                    # exact match to U6. 600 mA against a 300 mA class.
                                    # Stock 55,831.
    # ── the brain board's analog rewrite, 2026-09-21: every one of these is wired pin by
    # pin from the maker's own table (see output_panel.py), which is what the three
    # placeholder OPENs below were waiting for ─────────────────────────────────────────
    "PCM1808PWR": "C55513",         # TI ADC, TSSOP-14 (SLES177B Pin Functions)
    "PCM5102APWR": "C107671",       # TI DAC, TSSOP-20 (SLAS859C Pin Functions, Figure 33)
    "CH334F": "C5187527",           # WCH HS hub, QFN-24 4x4 (DS V2.5 Table 1-3, "4F")
    "CH340C": "C84681",             # WCH USB-serial, SOP-16, DTR# + RTS#, no crystal; 106,932 on 2026-10-30
    "AO3401A": "C15127",            # P-FET SOT-23, JLC basic; 1,019,825 on 2026-10-30
    "MMBT3904": "C20526",           # CJ NPN SOT-23 (1 B 2 E 3 C), JLC basic; 2,847,066 on 2026-11-03 -- motor_ctrl R2 Q2
    "G6K-2F-Y-DC5": "C47190",       # Omron DPDT, 5 V coil (terminal arrangement p.6): the TAPE-AND-REEL listing (G6K-2F-Y-TR DC5), 64,883 on 2026-10-08; the tube listing C326376 was down to 44
    "TPD1E10B06DYARQ1": "C3013901", # TI bidirectional 5.5 V TVS, SOD-523, 12 pF: the jack's phantom guards (brain board D5 / D7)
    "ESD5B5.0ST1G": "C93623",       # onsemi bidirectional 5 V TVS, SOD-523, ~166k
    # the brain board's isolated audio barrier and port filters (brain_board._isolation /
    # the USB-C ports), picked 2026-11-14 with their ratings in voltage_ratings.json
    "ISO7741DBQR": "C913840",       # TI 4-ch isolator 3F/1R, QSOP-16; 15,604 stock
    "ISO7740DBQR": "C2877511",      # TI 4-ch isolator 4F, QSOP-16; 9,224 stock
    "ISO7710FDR": "C2865544",       # TI 1-ch isolator, F = low default, SOIC-8; 1,321 stock
    "LP2985-50DBVR": "C74511",      # TI 5 V 150 mA LDO, SOT-23-5 (TI's own, not a clone); 14,190 stock
    "B0509S-1WR3": "C5369463",      # YLPTEC 1 W 5 -> 9 V isolated module, SIP-4; 1,575 stock (Mornsun's own not stocked)
    "2920L200/60GR": "C49326266",   # LUTE PPTC 2920, 2 A hold / 4 A trip, 60 V; 19,696 stock (brain board F204)
    "PESD2USB5UX": "C3709087",      # Nexperia 2-line deep-snapback ESD, SOT-23, 5 V, 0.47 pF; 16,970 stock (bus B at U209 / U210)
    "ACM90V-701-2PL-TL00": "C87510",    # TDK ACM90V-701 8 A / 80 V common-mode choke; 3,404 stock 2026-12-09 (was Wurth 744273501 C2651123)
    "ACM2012-900-2P-T002": "C55213549",  # T-CND, TDK ACM2012-900 pattern, 50 V 0.4 A; 5,094 stock (TDK's C19972: 0)
    "MX15EDGRC-3.5-04P": "C5188297",  # MAX 3.5 mm pluggable header, right angle, 4-way, 300 V 8 A; 8,523 stock (connector board J11-J20)
    "MX15EDGRC-3.5-02P": "C5188295",  # its 2-way: brain_board J8, the magnetic pickup (user 2026-11-14)
    "MX15EDGK-3.5-02P": "C5188249",   # the 2-way plug, slotted (Y); stock to confirm at order time
    "DB2ERC-2.54-2P-GN": "C2927503",  # its 2-way: brain_board J8, the magnetic pickup (user 2026-12-01); 9,472 stock
    "DB2EK-2.54-2P-GN-S": "C2927483", # the 2-way plug, M1.6 slotted screws, 26-20 AWG; 9,121 stock
    "DB2ERC-2.54-4P-GN": "C2927505",  # DORABO 2.54 mm pluggable header, right angle, 4-way, 5 A; 29,718 stock 2026-11-30 (connector board J11-J20)
    "DB2EK-2.54-4P-GN-S": "C2927485", # its plug, M1.6 slotted screws, 26-20 AWG; 20,603 stock -- the mating half (tools/lcsc_prices.PLUGS)
    "MX15EDGK-3.5-04P": "C5188251",   # its plug, M2 slotted screws, 28-16 AWG; 9,319 stock -- the mating half (tools/lcsc_prices.PLUGS)
    "KF350-3.5-2P": "C474892",      # Cixi Kefa 3.5 mm 2-way screw terminal, M2 slot, 300 V 10 A; 10,892 stock
    "TS3USB221ARSER": "C128396",    # TI USB 2:1 switch, 5.5 V tolerant I/O, UQFN-10 -- lever pair select; 74,249 on 2026-11-03
    "SN74LVC1G139DCTR": "C2653260", # TI 2-to-4 decoder, SM8 -- bus A flash-lane target select (brain U214); 2,569 on 2026-11-26
    "TLV6700DDCR": "C2868382",      # TI window comparator, 18 V -- the +24V OVP (brain U215); 1,175 on 2026-11-26
    "LMV331IDBVR": "C34731",        # TI comparator, open drain, SOT-23-5 -- lever BOOT0 detector; 194,411 on 2026-11-03
    # -- the UI board, 2026-09-25, every line read off the LCSC listing itself ------
    "RKJXT1F42001": "C160841",      # Alps 4-way stick + encoder + push, 7,354 in stock.
                                    # DigiKey's listing for the same part is 0 in stock
                                    # at $9.22 and describes it as "non-continuous",
                                    # which is wrong -- see the note in BOM.md.
    "52271-2079": "C588186",        # Molex 20-way 1.0 mm FFC socket, bottom contact,
                                    # 3.0 high: the display's ribbon (2026-10-23, in place
                                    # of JUSHUO AFA07-S20FCA-00 C262724, which has no
                                    # published current rating). 5,590 in stock.
    # -- the brain board, 2026-11-13, every code read back off JLCPCB's parts API --------
    # (three codes quoted in brain.py's descriptions were NOT these parts: C191023 is a
    # 1N5819WS, C72043 an Everlight LED, C2848476 is not in the catalogue)
    "BZT52C12T-7": "C507911",       # Diodes Inc BZT52C12T-7, SOD-523; 5,736 on 2026-11-13 (brain D12)
    "1N5819WS": "C191023",          # Hottech, SOD-323, 1 A 40 V Schottky, JLCPCB basic: the lever board's reverse clamp D4 since 2026-12-10; 4,813,613
    "B5819WS": "C22624",            # JCET, SOD-323, 1 A 40 V Schottky: the lever board's reverse clamp D4; 519,314 on 2026-12-04
    "BAT54WS": "C124205",           # Diodes Inc BAT54WS-7-F, SOD-323; 64,872 on 2026-11-13 (brain D13)
    "KT-0603G": "C12624",           # Hubei KENTO KT-0603G, 0603 green; 267,918 on 2026-11-13 (brain D18)
    "LM5122MHX/NOPB": "C77241",     # TI LM5122MHX/NOPB: the HTSSOP-20 PWP reel (SNVS954H orderables; the value was "LM5122PWPR" until 2026-11-29,
                                    # there is no "LM5122PWPR"); 20,357 on 2026-11-13 (brain U20)
    "WSD40120DN56G": "C507088",     # Winsok, DFN5x6-8; 4,389 on 2026-12-04 (brain Q6-Q8, Q208, Q209)
    "NCEP4090GU": "C502976",        # the part those were until 2026-12-04: 0 in stock that day; same land
    "DF40C-100DS-0.4V(51)": "C597931",   # Hirose DF40C-100DS-0.4V(51) itself: 21,196 on 2026-11-17
                                    # (restocked; it was 34 on 11-13, when the (58) C3642394 stood
                                    # in -- that one is down to 24). 2 per instrument (brain J1/J2)
    "S6B-XH-SM4-TB": "C191914",     # JST S6B-XH-SM4-TB(LF)(SN), 5,661; the bare listing
                                    # C20493992 is 0 (brain J10/J12)
    # Keyed by value, not in PASSIVES: lcsc_check.check_passives reads a chip size out of
    # the footprint name, which these two do not have.
    "APS1513M100F": "C49261410",     # Coilank = Bourns SRP1513CA-100M clone, 10 uH 30 A; 186 on 2026-11-17 (brain L4)
    "MA50V330M10X12": "C53120968",       # jieerrui MA50V330M10X12, SMD POLYMER D10x12.5, 50 V, 20 mohm, 3.5 A ripple; 13,181 stock (brain C113/C114 since 2026-11-14)
    "470uF/35V": "C46550472",       # jieerrui MA35V470M10X13, SMD POLYMER D10x13, 35 V, 16 mohm,
                                    # 3.8 A ripple at 100 kHz; 66,146 on 2026-11-13 (brain C113/C114).
                                    # Was C46550413, a wet Al part rated 0.42 A at 250 kHz against
                                    # a boost whose output caps carry ~5.8 A RMS between them
    # optical_board R2 (2026-12-01), JLC parts API stock on that day
    "VSMB2000X01": "C5137034",      # Vishay IR emitter 940 nm +-12 deg, reverse gullwing; 6,456
    "DMN2300UFB4-7B": "C154728",    # Diodes N-FET X2-DFN1006-3, 1.3 A 0.175 ohm; 15,363 (2026-12-01): optical row switch
    "DMG1012T-7": "C20512",         # Diodes N-FET SOT-523, Vth 0.5-1.0 V; 44,219 (2026-12-01): optical sunlight drain
    "VEMD8081": "C3001848",         # Vishay PIN photodiode, 5.4 mm2, 4.8 x 2.5 x 0.48, clear; 2,585 (2026-12-01)
    "TEMD7100X01": "C145452",       # Vishay PIN photodiode, daylight filter, 2.0 x 1.25 x 0.85; 5,109
    "XL9535QF24": "C5444301",       # XINLUDA 16-bit I2C expander, QFN-24 4x4; 4,382
    "TCA9543APWR": "C2653307",      # TI 2-channel I2C switch, TSSOP-14; 782
    "MCP4725A0T-E/CH": "C144198",   # Microchip 12-bit I2C DAC, SOT-23-6; 8,783
    "AP7361C-Y5-13": "C507885",     # Diodes 1 A adjustable LDO, SOT89-5; 2,365
}
# ── EVERY PASSIVE, BY (VALUE, FOOTPRINT) ──────────────────────────────────────────────
# These rows used to go to the fab with no part number -- "a generic passive, chosen at
# order time". On 2026-10-06 a dry run of a real order showed who does the choosing:
# JLCPCB's matcher read `C_0402_1005Metric` as 01005 and put a 01005 6.3 V capacitor on the
# 100 nF row and a 01005 resistor on the 10 k row. Economic assembly does not place 01005,
# so both came up unselected at quantity 0 and the order would have built the board without
# them. So each row names its part, and cadkit's builder refuses a package with a blank.
#
# KEYED ON THE PAIR because the value alone is not a part: "100nF" is an 0402 on six boards
# and an 0805 on the optical board; "4.7uF/50V" is an 0805 on the lighting boards and a
# 1206 on the motor board. Two spellings of one part ("100nF", "100nF/50V") are two keys
# to one code: the higher rating covers the bare value, and every bare-value capacitor was
# checked to sit on 5 V or less (2026-10-06, from the netlists).
#
# Every code was read on JLCPCB's parts catalogue on 2026-10-06: package, value, voltage,
# dielectric, tolerance. `elec/lcsc_check.py` re-reads them all and compares. Basic parts
# wherever one exists (no extended-part fee, placed by Economic assembly).
PASSIVES = {
    # connector board R1 (2026-11-30)
    ("0R11 1% 0.5W", "R_1210_3225Metric"):   "C407220",  # UniOhm 1210W2F110LT5E, 0.5 W; 16,127
    ("1k", "R_0603_1608Metric"):             "C21190",   # UniOhm 0603WAF1001T5E; basic
    ("1k5", "R_0603_1608Metric"):            "C22843",   # UniOhm 0603WAF1501T5E; basic
    ("36k 1%", "R_0402_1005Metric"):         "C43676",   # UniOhm 0402WGF3602TCE; 210,183
    ("499R 0.1%", "R_0603_1608Metric"):      "C2889161", # Viking AR03BTCX4990, thin film 0.1 % 25 ppm; 31,660
    ("22uF/10V", "C_0805_2012Metric"):       "C45783",   # the 22uF/16V 0805 below (CL21A226MAQNNNE, 25 V X5R)
    # brain_board 2026-11-17 (U205 swap, service port)
    ("10mR 1%", "R_1206_3216Metric"):        "C601097",  # HoLR1206-1W-10mR-1%, 1 W; 78,790 in stock
    ("13mR 1%", "R_1206_3216Metric"):        "C201279",  # STE1206M1W0R013F, 1 W 50 ppm; 5,153 on 2026-11-20 -- brain R313 (BRAIN_POWER_SIZING)
    ("15nF", "C_0402_1005Metric"):           "C501821",  # 0402B153K500NT, 50 V X7R; 12,937 in stock
    ("22pF", "C_0402_1005Metric"):           "C1555",    # 0402CG220J500NT, 50 V C0G; basic
    ("23k2 1%", "R_0402_1005Metric"):        "C25873",   # UniOhm 0402WGF2322TCE; 84,116 in stock
    ("30k1 1%", "R_0402_1005Metric"):        "C2076806", # as "30k1"
    ("2k2", "R_0402_1005Metric"):            "C25879",   # UniOhm 0402WGF2201TCE; basic
    ("887k 1%", "R_0402_1005Metric"):        "C423127",  # UniOhm 0402WGF8873TCE; 7,119 in stock
    ("900k 0.1%", "R_1206_3216Metric"):      "C871499",  # RT1206BRE07900KL, thin film 0.1 % 50 ppm 200 V; 4,031 in stock (brain R41, 2026-11-29)
    ("4u7/10V", "C_0603_1608Metric"):        "C19666",   # Samsung CL10A475KO8NNNC, 16 V X5R 10 %; BASIC, 3,997,476 on 2026-12-10. Was the 10 V CL10A475KP8NNNC C1705 (extended): same series and size, more voltage rating
    ("4.7uF/10V", "C_0603_1608Metric"):      "C19666",
    # the brain board's PD half: each ordered as a part fab already buys, rated at least as asked
    ("10uF/35V", "C_1206_3216Metric"):       "C13585",   # the 10uF/50V 1206 below (CL31A106KBHNNNE, 50 V X5R)
    ("1uF/10V", "C_0402_1005Metric"):        "C52923",   # CL05A105KA5NQNC, 25 V X5R
    ("100nF/25V", "C_0402_1005Metric"):      "C307331",  # CL05B104KB54PNC, 50 V X7R
    ("6k2", "R_0402_1005Metric"):            "C25915",   # UniOhm 0402WGF6201TCE, 1 %
    ("22k6", "R_0402_1005Metric"):           "C26960",   # UniOhm 0402WGF2262TCE, 1 %; 55,584 on 2026-11-30 (brain HUSB238 ISET)
    ("49k9", "R_0402_1005Metric"):           "C25897",   # UniOhm 0402WGF4992TCE, 1 %; 709,950 on 2026-11-30 (brain port switch gate-source)
    ("10R", "R_0402_1005Metric"):            "C25077",   # UniOhm 0402WGF100JTCE, 1 %; basic; 2.9 M on 2026-11-30 (brain HUSB238 VIN series)
    ("200R", "R_0402_1005Metric"):           "C25087",   # UniOhm 0402WGF2000TCE, 1 %
    ("100nF", "C_0402_1005Metric"):          "C307331",   # Samsung CL05B104KB54PNC, 50 V X7R 10 %; basic
    ("100nF/16V", "C_0402_1005Metric"):      "C307331",
    ("100nF/50V", "C_0402_1005Metric"):      "C307331",
    ("10nF C0G", "C_0402_1005Metric"):       "C22400107",   # Murata GRM1555C1H103JE01D, 50 V C0G 5 %; 66,861 in stock
    ("10uF", "C_0402_1005Metric"):           "C15525",   # Samsung CL05A106MQ5NUNC, 6.3 V X5R 20 %; basic. Every one sits on 3.3 V or a 1.8 V regulator pin
    ("12pF", "C_0402_1005Metric"):           "C1547",   # FH 0402CG120J500NT, 50 V C0G 5 %; basic
    ("15pF", "C_0402_1005Metric"):           "C1548",   # FH 0402CG150J500NT, 50 V C0G 5 %; basic
    ("1uF", "C_0402_1005Metric"):            "C52923",   # Samsung CL05A105KA5NQNC, 25 V X5R 10 %; basic
    ("1uF/16V", "C_0402_1005Metric"):        "C52923",
    ("1uF/25V", "C_0402_1005Metric"):        "C52923",
    ("2.2nF C0G", "C_0402_1005Metric"):      "C2987940",   # Murata GRM1555C1H222GA01D, 50 V C0G 2 %; 103,502 in stock
    ("10pF", "C_0402_1005Metric"):           "C32949",   # Samsung CL05C100JB5NNNC, 50 V C0G 5 %; basic
    ("2.2pF", "C_0402_1005Metric"):          "C325452",   # Yageo CC0402BRNPO9BN2R2, 50 V NP0 +-0.1 pF: the TIA's Cf, tighter than the +-10 % its stability sum assumes
    ("22nF/50V", "C_0402_1005Metric"):       "C1532",   # FH 0402B223K500NT, 50 V X7R 10 %; basic
    ("4.7uF", "C_0402_1005Metric"):          "C23733",   # Samsung CL05A475MP5NRNC, 10 V X5R 20 %; basic. On 3.3 V
    ("10uF/25V", "C_0603_1608Metric"):       "C96446",   # Samsung CL10A106MA8NRNC, 25 V X5R 20 %
    ("10uF", "C_0805_2012Metric"):           "C15850",   # Samsung CL21A106KAYNNNE, 25 V X5R 10 %; basic
    ("10uF/16V", "C_0805_2012Metric"):       "C15850",
    ("10uF/25V", "C_0805_2012Metric"):       "C15850",
    ("1uF", "C_0805_2012Metric"):            "C28323",   # Samsung CL21B105KBFNNNE, 50 V X7R 10 %; basic
    ("2.2uF", "C_0805_2012Metric"):          "C377773",   # Samsung CL21A225KBQNNNE, 50 V X5R 10 %; basic
    ("22uF/16V", "C_0805_2012Metric"):       "C45783",   # Samsung CL21A226MAQNNNE, 25 V X5R 20 %; basic (25 V where 16 is asked)
    ("4.7uF", "C_0805_2012Metric"):          "C1779",   # Samsung CL21A475KAQNNNE, 25 V X5R 10 %; basic
    ("4.7uF/25V", "C_0805_2012Metric"):      "C1779",
    ("4.7uF/10V", "C_0805_2012Metric"):      "C1779",    # the isolated audio supply's C160 / C164: the 25 V part
    ("1uF/25V", "C_0603_1608Metric"):        "C15849",   # Samsung CL10A105KB8NNNC, 50 V X5R 10 %; basic, 13.3 M in stock (C162)
    ("4.7uF/50V", "C_0805_2012Metric"):      "C98192",   # Samsung CL21A475KBQNNNE, 50 V X5R 10 %; extended, 340,236 in stock
    ("100nF C0G", "C_1206_3216Metric"):      "C170182",   # FH 1206N104J500CT, 50 V NP0 5 %; 175,852 in stock
    ("10uF/50V", "C_1206_3216Metric"):       "C13585",   # Samsung CL31A106KBHNNNE, 50 V X5R 10 %; basic
    ("22uF/25V", "C_1206_3216Metric"):       "C12891",   # Samsung CL31A226KAHNNNE, 25 V X5R 10 %; basic
    ("4.7uF/50V", "C_1206_3216Metric"):      "C29823",   # FH 1206B475K500NT, 50 V X7R 10 %; basic
    ("2.2uF/50V", "C_0603_1608Metric"):      "C913904",   # Samsung CL10A225KB8NNNC, 50 V X5R 10 % (brain C297, LM5122 VIN filter)
    ("2.2uF/16V", "C_0402_1005Metric"):      "C170151",   # 16 V X5R (brain C82/C88, AP33772S V5V)
    ("2.2uF/100V", "C_1210_3225Metric"):     "C92775",   # Taiyo Yuden HMK325B7225KN-T, 100 V X7R 10 %; 81,275 in stock
    ("220nF/50V", "C_0603_1608Metric"):      "C64705",   # Samsung CL10B224KB8NNNC, 50 V X7R 10 %; 365,491 in stock
    ("0R", "R_0402_1005Metric"):             "C17168",   # UniOhm 0402WGF0000TCE; basic
    ("100R", "R_0402_1005Metric"):           "C25076",   # UniOhm 0402WGF1000TCE, 1 %; basic
    ("1k", "R_0402_1005Metric"):             "C11702",   # UniOhm 0402WGF1001TCE, 1 %; basic
    ("15k 1%", "R_0402_1005Metric"):         "C25756",   # UniOhm 0402WGF1502TCE, 1 %; basic
    ("910k", "R_0402_1005Metric"):           "C25800",   # UniOhm 0402WGF9103TCE, 1 %; 30,482 on 2026-10-30. TI's 900k is 8 pieces at JLC
    ("5mR 1W", "R_0805_2012Metric"):         "C6351848",  # Yageo PA0805FRF870R005L, 1 %; 10,923 on 2026-10-30 -- R2 inlet shunt
    ("2k74 1%", "R_0402_1005Metric"):        "C33360",   # UniOhm 0402WGF2741TCE; 7,294 on 2026-11-26 (U36 ILM)
    ("100k", "R_0402_1005Metric"):           "C25741",   # UniOhm 0402WGF1003TCE, 1 %; basic
    ("100k 1%", "R_0402_1005Metric"):        "C25741",
    ("100k 0.1%", "R_0402_1005Metric"):      "C136979",  # Yageo RT0402BRE07100KL, thin film 0.1 % 50 ppm; 60,888 on 2026-11-22 (brain R120, U21 OVLO)
    ("374k 0.1%", "R_0603_1608Metric"):      "C861356",  # Yageo RT0603BRD07374KL, thin film 0.1 % 25 ppm; 19,796 on 2026-11-22 (brain R119, U21 OVLO)
    ("649k 0.1%", "R_0603_1608Metric"):      "C5266147", # Viking ARG03BTC6493, thin film 0.1 % 25 ppm, 75 V; 365 on 2026-11-26 (brain R239, +24V OVP divider top; Yageo RT0603BRD07649KL had 6)
    ("750R", "R_0402_1005Metric"):           "C25132",   # UniOhm 0402WGF7500TCE, 1 %; 963,949 on 2026-11-22 (brain R121, U21 RILM)
    ("220R", "R_0805_2012Metric"):           "C17557",   # UniOhm 0805W8F2200T5E, 1 % 125 mW; basic (brain R122, +5V_CM5 discharge)
    ("33R", "R_0402_1005Metric"):            "C25105",   # UniOhm 0402WGF330JTCE, 1 %; basic
    ("10k", "R_0402_1005Metric"):            "C25744",   # UniOhm 0402WGF1002TCE, 1 %; basic
    ("10k 1%", "R_0402_1005Metric"):         "C25744",
    ("10k 0.1%", "R_0402_1005Metric"):       "C190095",   # Yageo RT0402BRD0710KL, thin film 0.1 % 25 ppm; 729,784 in stock
    ("10k 0.1%", "R_0603_1608Metric"):       "C95204",   # Yageo RT0603BRD0710KL, thin film 0.1 % 25 ppm, 75 V; 1,949,343 on 2026-11-26 (brain R245, +24V OVP divider bottom)
    ("12k 1%", "R_0402_1005Metric"):         "C25752",   # UniOhm 0402WGF1202TCE, 1 %; basic
    ("137k 1%", "R_0402_1005Metric"):        "C138058",   # Yageo RC0402FR-07137KL, 1 %; 27,854 in stock
    ("0R", "R_0402_1005Metric"):             "C17168",   # UniOhm 0402WGF0000TCE, 0 ohm jumper; basic
    ("150k", "R_0402_1005Metric"):           "C25755",   # UniOhm 0402WGF1503TCE, 1 %; preferred extended
    ("1k2 1206", "R_1206_3216Metric"):       "C17891",   # UniOhm 1206W4F1201T5E, 1 % 250 mW; 86,896 in stock (brain board R60, U30's minimum load)
    ("0R", "R_1206_3216Metric"):             "C17888",   # UniOhm 1206W4F0000T5E; basic, 2.6 M in stock (2026-10-06)
    ("120R 100mW", "R_0402_1005Metric"):     "C413065",   # Panasonic ERJ2RKF1200X, 1 %, 100 mW; 43,451 in stock (2026-10-06)
    ("180R 100mW", "R_0402_1005Metric"):     "C413069",   # Panasonic ERJ2RKF1800X, 1 %, 100 mW (the UniOhm / Yageo 0402 is 62.5); 29,615 in stock
    ("18k2 1%", "R_0402_1005Metric"):        "C2076827",   # Panasonic ERJ2RKF1822X, 1 %; 37,043 in stock
    ("1M", "R_0402_1005Metric"):             "C26083",   # UniOhm 0402WGF1004TCE, 1 %; basic
    ("470k", "R_0402_1005Metric"):           "C25790",   # UniOhm 0402WGF4703TCE, 1 %; 161,129 on 2026-11-03 -- lever BOOT0 detector divider
    ("1R", "R_0402_1005Metric"):             "C25086",   # UniOhm 0402WGF100KTCE, 1 %; preferred extended
    ("1k 1%", "R_0402_1005Metric"):          "C11702",   # UniOhm 0402WGF1001TCE, 1 %; basic
    ("200k 1%", "R_0402_1005Metric"):        "C25764",   # UniOhm 0402WGF2003TCE, 1 %; basic
    ("220R", "R_0402_1005Metric"):           "C25091",   # UniOhm 0402WGF2200TCE, 1 %; basic
    ("24k9 1%", "R_0402_1005Metric"):        "C138027",   # Yageo RC0402FR-0724K9L, 1 %; 356,026 in stock
    ("300k 1%", "R_0402_1005Metric"):        "C25774",   # UniOhm 0402WGF3003TCE, 1 %; extended, 1.86 M (2026-12-01)
    ("47k 1%", "R_0402_1005Metric"):         "C25792",   # UniOhm 0402WGF4702TCE, 1 %; basic
    ("249k 1%", "R_0402_1005Metric"):        "C2076822",   # Panasonic ERJ2RKF2493X, 1 %; 30,031 in stock
    ("2R2", "R_0603_1608Metric"):            "C22939",    # UniOhm 0603WAF220KT5E, 1 %, 100 mW (brain board FB1, 2026-11-30)
    ("2R2", "R_0402_1005Metric"):            "C327251",   # Yageo RC0402FR-072R2L, 1 %; 758,197 in stock
    ("30k1", "R_0402_1005Metric"):           "C2076806",   # Panasonic ERJ2RKF3012X, 1 %; 29,132 in stock
    ("330k", "R_0402_1005Metric"):           "C25778",   # UniOhm 0402WGF3303TCE, 1 %; preferred extended
    ("3k3", "R_0402_1005Metric"):            "C25890",   # UniOhm 0402WGF3301TCE, 1 %; basic
    ("470R", "R_0402_1005Metric"):           "C25117",   # UniOhm 0402WGF4700TCE, 1 %; basic
    ("49k9 1%", "R_0402_1005Metric"):        "C25897",   # the same UniOhm part as "49k9" above since 2026-12-10, so a board carries ONE 49k9 line (683,732 that day; preferred extended). Drop-in if it runs out: Yageo RC0402FR-0749K9L C137969 (763,708), 1 %, same ratings
    ("4k7", "R_0402_1005Metric"):            "C25900",   # UniOhm 0402WGF4701TCE, 1 %; basic
    ("56k", "R_0402_1005Metric"):            "C25796",   # UniOhm 0402WGF5602TCE, 1 %; preferred extended
    ("5k1", "R_0402_1005Metric"):            "C25905",   # UniOhm 0402WGF5101TCE, 1 %; basic
    ("68R", "R_0402_1005Metric"):            "C163455",   # Yageo RC0402FR-0768RL, 1 %; 396,451 in stock
    ("7k68 1%", "R_0402_1005Metric"):        "C25919",   # UniOhm 0402WGF7681TCE, 1 %; 106,451 in stock
    ("9k09 1%", "R_0402_1005Metric"):        "C11549",    # UNI-ROYAL 0402WGF9091TCE, 1 %, 62.5 mW; extended, 38,549 in stock 2026-12-03 (Yageo C274897 read 2 that day)
    ("0R", "R_0603_1608Metric"):             "C21189",   # UniOhm 0603WAF0000T5E; basic
    ("120R", "R_0603_1608Metric"):           "C22787",   # UniOhm 0603WAF1200T5E, 1 %, 100 mW; basic
    # -- the brain board, 2026-11-13, read off JLCPCB's parts API ------------------------
    ("22uF/50V", "C_2220_5750Metric"):       "C784103",   # PSA FS55X226K500EHG, 50 V X7R 10 %; 52,414 in stock -- no 22 uF / 50 V 1210 is stocked
    ("22uF/35V", "C_1210_3225Metric"):       "C778721",   # Taiyo Yuden GMK325BJ226MM-P, 35 V X5R 20 %; 148,503 in stock
    ("470nF/50V", "C_0603_1608Metric"):      "C77572",   # FH 0603B474K500NT, 50 V X7R 10 %; 136,525 in stock
    ("100pF/50V", "C_0402_1005Metric"):      "C1546",   # FH 0402CG101J500NT, 50 V C0G 5 %; basic, 3,352,469 in stock
    ("22k", "R_0402_1005Metric"):            "C25768",   # UniOhm 0402WGF2202TCE, 1 %; basic, 1,317,157 in stock
    ("825R 1%", "R_0402_1005Metric"):        "C270580",   # UniOhm 0402WGF8250TCE, 1 %; 30,602 in stock
    ("470nF/25V", "C_0402_1005Metric"):      "C92361",    # Samsung CL05A474KA5NNNC, 25 V X5R; 142,099 in stock
    ("330pF/50V", "C_0402_1005Metric"):      "C190579",   # FH 0402CG331J500NT, 50 V C0G 5 %; 4,542 in stock
    ("36k5 1%", "R_0402_1005Metric"):        "C25887",    # UniOhm 0402WGF3652TCE, 1 %; 88,875 in stock
    ("2k67 1%", "R_0402_1005Metric"):        "C82298",    # UniOhm 0402WGF2671TCE, 1 %; 7,723 in stock
    ("68k1 1%", "R_0402_1005Metric"):        "C11537",    # UniOhm 0402WGF6812TCE, 1 %; 10,081 in stock
    ("3R", "R_0603_1608Metric"):             "C23157",   # UniOhm 0603WAF300KT5E, 1 %, 100 mW; 26,653 in stock
    ("4mR 1W", "R_2512_6332Metric"):         "C326588",   # Yageo PA2512FKF7W0R004E, 1 %, 2 W; 9,402 in stock
    # optical_board R2 (2026-12-01)
    ("51R/0.5W", "R_1206_3216Metric"):       "C6458010",  # Yageo AC1206FR-7W51RL, 1 %, 500 mW; extended, 3.4k (2026-12-01). The optical board's ballasts: 0.25 W at the rail's maximum
    ("51R", "R_1206_3216Metric"):            "C18019",   # UniOhm 1206W4F510JT5E, 1 %, 250 mW; 442,650 in stock
    ("30k 1%", "R_0402_1005Metric"):         "C25776",   # UniOhm 0402WGF3002TCE, 1 %; 5.1 M in stock
    ("27k 1%", "R_0402_1005Metric"):         "C25771",   # UniOhm 0402WGF2702TCE, 1 %; 305,460 in stock
    ("8k2 1%", "R_0402_1005Metric"):         "C25924",   # UniOhm 0402WGF8201TCE, 1 %; 467,083 in stock
    ("22uF/10V", "C_0603_1608Metric"):       "C86295",   # Samsung CL10A226MP8NUNE, 10 V X5R 20 %; extended, 2.98 M (2026-12-01). The optical board's emitter rail (4.74 V max)
    ("22uF", "C_0603_1608Metric"):           "C59461",   # Samsung CL10A226MQ8NRNC, 6.3 V X5R 20 %; basic, 4.7 M in stock
    ("10uF", "C_0603_1608Metric"):           "C19702",   # Samsung CL10A106KP8NNNC, 10 V X5R 10 %; basic, 11.6 M in stock
    ("22uF", "C_0805_2012Metric"):           "C5674",    # Samsung CL21A226MQQNNNE, 6.3 V X5R 20 %; 5.7 M in stock. On 5 V or the emitter rail (4.6 V max)
}

# ⚠ EVERY VALUE STRING MUST BE ACCOUNTED FOR -- IN LCSC, GENERIC, OR HERE.
# branner's catch, and it is the right shape for the bug that happened: usb_panel's
# J2 kept its OLD part number in `value` after its footprint moved to a different
# connector, and the BOM reads `value`. NOTHING ELSE IN THE PIPELINE DOES -- not
# the netlist, not the layout, not DRC -- so a stale part number is invisible
# right up until a box of nine-contact USB 3.0 shells arrives for a four-pad
# footprint. Only running fab.py caught it, and only because I happened to read
# the output.
#
# Reporting unknowns was not enough: a changed value simply joined the OPEN pile
# and looked like every other undecided part. So unknowns are now DECLARED. A
# value that is neither sourced nor generic nor listed below FAILS THE BUILD,
# which means changing a part number forces you to come here and say so.
OPEN_VALUES = frozenset({
    # (The placeholders that stood here -- "FRT5-class 5V", "PCM5102A-class", "CH334-class HS
    #  hub" -- and PCM1808PWR's hold are gone with the 2026-09-21 rewrite: real parts, real
    #  pinouts, sourced above. What still wants a second pair of eyes is the ANALOG DESIGN
    #  -- bias, coupling, the pickup's 1M load -- not a part number.)
})

# ORDER-FORM CHOICES THAT APPLY TO EVERY BOARD (2026-10-02 review). None is in a gerber.
ORDER_EVERY_BOARD = (
    ("mark", "Remove Mark (the fab's order number). Left on, it is printed wherever the "
             "fab finds room -- on the optical board that can be beside the sensors."),
    ("rails", "Edge rails and fiducials: Added by JLCPCB. No board carries its own "
              "fiducials, and the small ones are assembled in a panel the fab makes."),
    ("placement", "Confirm Parts Placement: Yes. An engineer checks polarity and rotation "
                  "before the run; ROTATION-CHECK.txt is the list to compare against."),
    ("prod file", "Confirm Production File: Yes. The last look at the panel before it is cut."),
    ("carry-over", "THE FORM REMEMBERS THE PREVIOUS BOARD'S OPTIONS. After a board ordered "
                   "with 0.25 mm vias the next one opens with 0.25 mm vias, Tg155 and the "
                   "4-wire Kelvin test still selected (Advanced Options), about 40 USD it "
                   "does not need. Unless this file says otherwise above, set: via "
                   "0.3 mm / (0.4/0.45 mm), FR4 TG135, Kelvin test No. Check the build time "
                   "too: it can jump to the paid 2-3 day option."),
    ("upload", "Upload THIS package's -bom.csv and -cpl.csv as they are: every row has "
               "its part number, and each placement that could be measured is "
               "already in the fab's footprint frame. ROTATION-CHECK.txt lists the ones "
               "that were corrected and the ones still to check in the preview."),
    ("tier", "PCBA Type should read Economic. Two boards are Standard and the page "
             "says so itself: brain_board (111 extended part types; Economic takes 80 -- "
             "'Economic PCBA allows max 80 extended part types', 2026-11-30) and "
             "optical (a black solder mask). output_panel is Economic "
             "since its relay is ordered as the reel listing C47190 (2026-10-08: 58 of "
             "58 rows matched, no prompt, and again the same day with the AD8402 pot); under the tube listing C326376 it was "
             "'Standard only'. Standard is a 25 USD "
             "setup, a stencil charge and a loading fee per part type. On any other "
             "board Standard is left over from the previous one: set it back."),
    ("align", "Entering the placement preview the page may ask 'component may be offset "
              "from the PCB, automatically align it?' -- Cancel. The placement file is "
              "already in the fab's frames."),
)

# WHAT THE ORDER PAGE NEEDS DONE BY HAND FOR ONE PART (written into ORDER.txt of each
# board that carries it).
PART_NOTES = {
    "C7471904": "U13 / U14, HUSB238_002DD (owner 2026-11-30: the port chip is one the fab keeps on "
                "its shelf; 10,703 that day). In the preview its pin-1 dot belongs on our pad 1, the "
                "corner lead nearest the socket's supply filter. NEVER accept 'do not place': the "
                "board has no power input without U13 / U14.",
    "C155290": "Q4 / Q5, DMP4015SPS-13: the P-type port switches, on the same land as the N-type "
               "WSD40120DN56G beside them (Q6-Q8). Two part numbers on one land: check each row's "
               "designators against the BOM, and in the preview that the three joined leads "
               "(source) of Q4 / Q5 face the socket side and the lone gate lead our pad 4.",
    "C151394": "U39, 74LVC1G17W5-7 (since 2026-12-08). The fab lists it as 'SOT-25-5' and our land is named "
               "SOT-23-5 (the same outline): if the row arrives unticked at quantity 0 with a footprint warning, as "
               "the Nexperia part it replaced did, tick it. Never accept 'do not place': U39 makes FLASH_MODE, the "
               "service port's flashing path.",
    "C507088": "Q6-Q8, Q208, Q209, WSD40120DN56G. Placed from a hand-entered frame (fab_frames.json): "
               "the fab's footprint numbers eight leads and a pad, ours one drain land. In the "
               "preview the four separate leads (source, source, source, gate) belong on the four "
               "small lands and the pin-1 dot on our pad 1. Uncorrected on 2026-11-30 they "
               "previewed a quarter turn out.",
    "C12624": "the KENTO 0603 green LED (KT-0603G)'s own drawing (p.2) numbers its ANODE pin 1 ('+') and marks the CATHODE, pin 2, with the green corner and the bar; our footprints are KiCad's LED_0603_1608Metric, where pad 1 is the CATHODE (the silk bar). The two numberings are opposite, so in the placement preview the part's green cathode corner belongs on pad 1, the silk-bar end -- never pin 1 on pad 1. Brain board: D18 cathode on GND, D218 cathode on CM5_LED_nACT (brain manual review M2, 2026-11-29).",
    "C2286": "the KENTO 0603 red LED (KT-0603R)'s own drawing (p.2) numbers its ANODE pin 1 ('+') and marks the CATHODE, pin 2, with the green corner and the bar; our footprints are KiCad's LED_0603_1608Metric, where pad 1 is the CATHODE (the silk bar). The two numberings are opposite, so in the placement preview the part's green cathode corner belongs on pad 1, the silk-bar end -- never pin 1 on pad 1. Brain board: D18 cathode on GND, D218 cathode on CM5_LED_nACT (brain manual review M2, 2026-11-29).",
    "C578716": "the gain pot, an Extended part. Seen on the order page 2026-10-08: "
               "matched and ticked under Economic, no prompt for Standard. In the preview "
               "it sits on its pads with the pin-1 dot at the south-west "
               "corner of the package, toward the board centre. NEVER accept 'do not place' "
               "on this row: without U10 there is no sound in any mode (the rescue is "
               "a bridge across its pads 12-13 and another across 3-4).",
    "C5139521": "the fab has no footprint or model for it yet: the preview shows a "
                "placeholder and the build takes one more day.",
    "C54799748": "the fab has no footprint or model for it yet: the preview shows a "
                 "placeholder and the build takes one more day.",
    "C7371891": "the RGBW LED's silk tick marks PIN 1 (the red anode); the package's cut "
                "corner is at pin 8, the opposite corner. In the placement preview "
                "the cut corner belongs AWAY from the tick, not on it.",
    "C2875467": "the 24 V inlet jack stands on flat tabs in plated SLOTS: six of 0.6 x 2.7 mm "
                "and one of 2.2 x 1.0 mm in the drill file, the sizes on Kycon's drawing. If "
                "the fab's engineer proposes round holes or a narrower slot, decline: the "
                "tabs do not enter anything smaller.",
    "C161211": "polarity, to look at in the placement preview and again on the finished "
               "board: each photodiode's STRIPED end (its cathode; Everlight's lands 1 and 4) "
               "is the end toward its op-amp. Nothing is printed there. Twenty of them, "
               "every one the same way round relative to its own op-amp.",
    "C5203987": "the seam pogo pin arrives UNSELECTED (a 'difficult' part, about 0.08 USD "
                "each extra). Tick its row -- it can take two clicks -- or Next stops "
                "with 'Project has unselected parts'.",
}


def _check_bom_md(names):
    """Hold BOM.md against the packages just built, and say so here.

    ⚠ A CHECK NOTHING CALLS IS A CHECK THAT DOES NOT RUN. verify.py sat unrun for
    weeks behind a docstring insisting it existed to remove the human, because no step
    invoked it. bom_check.py and part_totals.py were written today and were in exactly
    that position. This is the step that turns boards into something orderable and
    BOM.md is what a person orders from, so this is where the two belong.

    ⚠ IT REPORTS, IT DOES NOT REFUSE, and the line is drawn at the artefact. A wrong
    part number in BOM.md does not corrupt the fab package -- JLC assembles from the CPL
    and BOM inside the zip, which are generated. Refusing to build the package over a
    documentation error would block the thing that is correct because the thing beside it
    is not. It fails where it actually bites: somebody hand-ordering, or reading the file
    to understand what the instrument is made of.

    Only runs on a FULL build. Against a partial one it would report parts as unnamed
    that are simply not in this run's packages.
    """
    if set(names) != set(BOARDS):
        return
    # The other direction (2026-10-06): does anything still name a part NO board carries?
    # bom_audit.py, which also holds docs/order-parts.md against the netlists.
    try:
        import bom_audit
        print()
        bom_audit.main([])
    except Exception as exc:
        print("  !! bom_audit did not run: %r" % (exc,))
    try:
        import bom_check
        import part_totals
        bad, rows_seen = bom_check.check()[:2]
        per = part_totals.totals()[0]
        bom_txt = open(os.path.join(os.path.dirname(HERE), "BOM.md"),
                       encoding="utf-8").read()
        unlisted = [v for v in per if v in LCSC and v not in bom_txt]
    except Exception as exc:                # a check that breaks must not break the run
        print()
        print("  !! BOM.md checks did not run: %r" % (exc,))
        return
    if not bad and not unlisted:
        print()
        if rows_seen:
            print("BOM.md agrees with the packages: every designator row names the part its "
                  "board places,")
            print("  and every sourced part is named.")
        else:                               # no row to hold against a package: say only what was checked
            print("BOM.md names every sourced part (it has no row per designator to check).")
        return
    print()
    print("!! BOM.md DISAGREES WITH THE BOARDS -- the packages are fine, the document "
          "is not:")
    for board, des, part, code, val, line in bad:
        print("   BOM.md:%-5d %-6s says %-20s %-10s but %s places %s"
              % (line, des, part, code, board, val))
    for val in sorted(unlisted):
        print("   %-20s is placed and SOURCED (%s) but named nowhere in BOM.md"
              % (val, LCSC[val]))


# Hand turns for single parts, {LCSC: (degrees, why)}. Back-side angles are cadkit's (fab_frames.placed_angle,
# fixed 2026-12-03); an entry here is for a part whose fitted frame is itself a half turn out.
FAB_TURN = {
    # VSMB2000X01 emitter: its two end pads are the same size, so the frame fit cannot tell the ends apart.
    # At the fitted angle (KiCad 90 on the back -> 270) JLCPCB's engineer drew it reversed on the Y48 order,
    # 2026-12-15: '+' and the Pin-ID chamfer (= cathode, datasheet p4) on the pad toward U3, where our pad 1
    # (LED_K, the driver's drain) is toward J4. The 12-03 order-page reading 'right at 270' was wrong.
    # Read the '+' against pcbnew in the preview on every order: it must stand on pad 2 (LED_A).
    "C5137034": (180, "emitter frame fit on two identical end pads; fab drew it reversed at 270 (2026-12-15)"),
}

_fab.configure(HERE, BOARDS, {**LCSC, **PASSIVES}, OPEN_VALUES, ORDER_EVERY_BOARD,
               after=_check_bom_md, part_notes=PART_NOTES, fab_turn=FAB_TURN)
fab = _fab.fab
main = _fab.main

if __name__ == "__main__":
    _args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--frames" in sys.argv:          # measure the fab's footprint frames (network)
        _fab.frames(_args or list(BOARDS), refresh="--refresh" in sys.argv)
    else:
        main(_args or list(BOARDS))
