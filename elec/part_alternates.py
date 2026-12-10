"""cadkit M42, the project's half: maker lifecycle and a named alternate for every part chosen
by number (every value with an LCSC code in elec/fab.py), in ONE table.

Every generator calls stamp(notes) just before it writes <board>.board.json, so each board's
quality.alternates is this whole table. quality.py checks it against that board's own
<board>.order.json rows (cadkit/pcbflow/order_check.py) and reads an entry by value or by code.

An entry is "<lifecycle> (<source>, <date seen>); alternate: <part> -- <why it drops in>",
or "alternate: none -- <why>". An alternate is a fallback for the day a part goes away; it is
NOT an instruction to change the BOM. Lifecycle is what the maker or a distributor said on
the date given. Where a small maker publishes no lifecycle status, the entry says so instead
of guessing one.

⚠ CH340C IS WAIVED, NOT REPLACED (lead, 2026-11-10). JLC flags code C84681 as not sold, but
it still holds 97k in stock against about 3 per instrument, and R1 is already built on it.
So the order uses C84681 while stock lasts. The alternate below is the one to switch to when
the stock does run out.
"""

ALTERNATES = {
    "CH340C": (
        "JLC marks code C84681 'no longer manufactured' (2026-11-10; WCH publishes no "
        "lifecycle), yet the same part is still sold as LCSC C7464026, 1425 in stock; "
        "alternate: CH340B WCH C81010 (SOP-16, 4243 in stock) -- the same pinout on every pin "
        "the boards use (1 GND, 2 TXD, 3 RXD, 4 V3, 5/6 UD+/UD-, 13 DTR#, 14 RTS#, 16 VCC) "
        "and an internal clock like the C. The three pins that differ float on every board "
        "(optical U32, output_panel U17, motor_ctrl U7: pins 7, 8, 15): 7 becomes RST# with "
        "an internal pull-up, 8 is NC, and 15 becomes the TNOW output. It enumerates as the "
        "same 1a86:7523 with the ch341 driver on /dev/ttyUSB*, so publicbench.romflash "
        "(find_port, DTR/RTS via TIOCMSET) and the M43 USB-only flash path are unchanged. "
        "CH343G is not a drop-in (CDC-ACM /dev/ttyACM*, a different PID: romflash would "
        "change), CH340K is ESSOP-10, and CH340N is SOP-8 with no DTR#"),
    '1N4148WT':
        'no maker lifecycle found (JSMSEMI; JLC buyable, 1.05M, 2026-11-10); alternate: 1N4148WT-7 Diodes C83482 -- same-MPN SOD-523 switching diode',
    '2.54-2*20P':
        'no maker lifecycle published (BOOMELE; JLC buyable, 7573, 2026-11-10); alternate: 2541FV-2x20P-B HanElectricity C25503128 -- 2x20 2.54 mm THT female, 8.5 mm tall, gold, fits the Pi header',
    '2N7002':
        'no maker lifecycle found (JSCJ; Octopart lists no status, 2026-11-10); alternate: 2N7002,215 Nexperia C65189 -- the same SOT-23 G/S/D 60 V small-signal NMOS',
    '52271-2079':
        'Active (DigiKey, 2026-11-10); alternate: none -- no non-Molex 20-way 1.0 mm bottom-contact FFC socket with this land at LCSC',
    'AD8402ARZ10':
        "LAST TIME BUY (analog.com product page; Octopart EOL, 2026-11-10); alternate: none -- no other maker's dual 10k 256-step pot is pin-compatible in SOIC-14 (MCP42010's pinout differs, AD5262 is TSSOP-16). DECISION (2026-11-30): keep it for R1, buy the build quantity plus spares now (2394 at JLC that day), and replace it at the next revision",
    'AO3400A':
        'Production (Octopart, 2026-11-10); alternate: AO3400A UMW C347475 -- same-MPN second source, SOT-23 30 V NMOS, same pinout',
    'AO3401A':
        'Production (Octopart, 2026-11-10); alternate: AO3401A UMW C347476 -- same-MPN second source, SOT-23 -30 V PMOS, same pinout',
    'AP2112K-3.3TRG1':
        'Active (DigiKey, 2026-11-10); alternate: AP2112K-3.3TRG1 TECH PUBLIC C23380830 -- same-MPN SOT-23-5 second source, 600 mA, VIN/GND/EN/NC/VOUT',
    'AP2114H-3.3TRG1':
        'Active (DigiKey, 2026-11-10); alternate: none -- no second-source 1 A LDO in SOT-223 with the GND/VOUT/VIN order at LCSC (AP2114HA swaps the pins; LM1117-3.3 fits them but drops about 1.2 V)',
    'B2B-XH-A':
        'Production (Octopart, 2026-11-10); alternate: XH-2A BOOMELE C20079 -- XH-compatible 2.5 mm top-entry header, same footprint, takes XHP housings',
    'B4B-PH-K-S':
        'Active (DigiKey, 2026-11-10); alternate: PH-4A HCTL C2908625 -- PH-compatible 4-way top-entry THT, takes PHR-4',
    'B4B-XH-A':
        'Production (Octopart, 2026-11-10); alternate: XH-4A BOOMELE C37815 -- XH-compatible 2.5 mm top-entry header, same footprint, takes XHP housings',
    'B6B-PH-K-S':
        'Active (DigiKey, 2026-11-10); alternate: PH-6A BOOMELE C33478 -- PH-compatible 6-way top-entry THT at 2.0 mm, takes PHR-6',
    'B6B-XH-A':
        'Production (Octopart, 2026-11-10); alternate: XH-6A BOOMELE C5663 -- XH-compatible 2.5 mm top-entry header, same footprint, takes XHP housings',
    'BLM18KG601SN1D':
        'Active (DigiKey, 2026-11-10); alternate: UPZ1608U601-1R3TF Sunlord C97000 -- 0603 600 Ohm at 100 MHz, 1.3 A, 150 mOhm',
    'MM5Z10VT1G':
        'in production (onsemi MM5Z2V4T1 series Rev. 18, 2020); alternate: BZT52C10T-7 Diodes C248313 -- 10 V SOD-523 zener, same pin 1 cathode (9 at JLCPCB on 2026-12-08)',
    'BZT52C10T-7':
        'Active (DigiKey, 2026-11-10); alternate: BZT52C10T MDD C2993010 -- same-MPN 10 V SOD-523 zener from a second maker',
    'CH32V203C8T6':
        'no maker lifecycle published (WCH; JLC buyable, 9076, 2026-11-10); alternate: none -- CH32F103C8T6 / STM32F103C8T6 share the LQFP-48 pinout but are Arm cores: a firmware port, not a drop-in',
    'CH32V203G6U6':
        'no maker lifecycle published (WCH; JLC buyable, 6465, 2026-11-10); alternate: none -- CH32V203G8U6 C5187530 shares the pinout but is not sold, and no other maker has a pin-compatible QFN-28',
    'CH32V307WCU6':
        'no maker lifecycle published (WCH; LCSC sells it, 2026-11-10); alternate: none -- an MCU with its own QFN-68 pinout, and the firmware targets it',
    'CH334F':
        "no maker lifecycle published (WCH, 2026-11-10); alternate: none -- WCH's own QFN-24 hub pinout; the other CH334 variants are other packages",
    'CJO05-240003320B30':
        'no maker lifecycle found (JSCJ; Octopart lists no status, 2026-11-10); alternate: OT322524MJBA4SL YXC C717686 -- a 24 MHz 3225 4-pad CMOS oscillator with the standard OE/GND/OUT/VDD pinout; its supply code still to be confirmed as 3.3 V',
    'DSHP01TSGER':
        'no maker lifecycle published (kangshen; JLC buyable, 11942, 2026-11-10); alternate: DSHP01TSGER KE-SWITCH C5144960 -- the same MPN and recessed-slide SMD body, 24 V 25 mA',
    'DSS16':
        "no maker lifecycle found (FUXINSEMI; JLC buyable, 19378, 2026-11-10); alternate: SL16 Yangjie C698820 -- SOD-123 1 A 60 V Schottky, 550 mV at 1 A (lower than the DSS16's 700)",
    'ESD5B5.0ST1G':
        'Active (DigiKey, 2026-11-10); alternate: ESD5B5.0ST1G-P TECH PUBLIC C907831 -- same-MPN SOD-523 bidirectional 5 V ESD',
    'FRC2512F1R20TS':
        'no maker lifecycle published (FOJAN; JLC buyable, 7755, 2026-11-10); alternate: 25121WF120KT4E UNI-ROYAL C46193 -- 2512 1.2 Ohm 1 % 1 W thick film',
    'G6K-2F-Y-DC5':
        "Production (Octopart; C47190 is the tape-and-reel G6K-2F-Y-TR DC5, 2026-11-10); alternate: HFD4/5-SR Hongfa C64399 -- a 5 V DPDT 10x6.5 mm SMD signal relay sold as the G6K-class equivalent; its pad drawing still to be checked against the G6K's",
    'HX-TYPE-C 16P 180 LC-B H10.0':
        "no maker lifecycle published (hanxia; JLC buyable, 1701, 2026-11-10); alternate: none -- no other maker's vertical THT 16P USB-C with a 10.0 mm body at LCSC (hanxia's HX TYPE-C 16P LC H10.0 C25168811 is the nearest, footprint unchecked)",
    'INA226AIDGSR':
        'Active (ti.com, 2026-11-10); alternate: INA226AQDGSRQ1 TI C2653835 -- the AEC-Q100 grade of the same die, VSSOP-10 (0 at LCSC that day)',
    'JFC1206-1100FS':
        'no maker lifecycle published (JDT; JLC buyable, 29497, 2026-11-10); alternate: 0466001.NRHF Littelfuse C151135 -- 1206 fast 1 A 63 V, 50 A interrupt (rated to 90 C, not 125)',
    'JFC1206-1150FS':
        'no maker lifecycle published (JDT; JLC buyable, 6514, 2026-11-10); alternate: 046601.5NRHF Littelfuse C187598 -- 1206 fast 1.5 A 63 V, 50 A interrupt',
    'JFC1206-1200FS':
        'no maker lifecycle published (JDT; JLC buyable, 38766, 2026-11-10); alternate: 0466002.NRHF Littelfuse C3105 -- 1206 fast 2 A 63 V, 50 A interrupt',
    'JFC1206-1300FS':
        'no maker lifecycle published (JDT; JLC buyable, 31396, 2026-11-10); alternate: 0466003.NRHF Littelfuse C14165 -- 1206 fast 3 A, 50 A interrupt, rated 32 V (enough on a 24 V rail)',
    'JFC1206-1400FS':
        'no maker lifecycle published (JDT; JLC buyable, 36147, 2026-11-10); alternate: 0466004.NRHF Littelfuse C187596 -- 1206 fast 4 A, 50 A interrupt, rated 32 V (enough on a 24 V rail)',
    'KPJX-4S-S':
        "Production (Octopart, 2026-11-10); alternate: none -- Kycon's own 4-pin power DIN footprint and shell",
    '1N5819WS':
        'no maker lifecycle read (Hottech; JLC basic part, 4813613, 2026-12-10); alternate: B5819WS JCET C22624 (439982) -- the part this board carried until 2026-12-10: SOD-323, 40 V, 1 A, 0.60 V at 1 A, cathode on the same land',
    'B5819WS':
        'no maker lifecycle read (JCET; JLC buyable, 519314, 2026-12-04); alternate: B5819WS MDD C64886 (428700) -- the same-MPN SOD-323 1 A 40 V Schottky from a second maker',
    'LESD5L5.0CT1G':
        'no maker lifecycle found (LRC; JLC buyable, 9202, 2026-11-10); alternate: TPESD5L5.0CT1G TECH PUBLIC C2827664 -- same-MPN SOD-523 5 V ESD second source',
    'LMR16006XDDCR':
        'Active (ti.com family page, orderable in stock, 2026-11-10); alternate: LMR16006XDDCR-MS MSKSEMI C54539952 -- same-MPN SOT-23-6 second source of the 0.7 MHz X grade (the Y grade is 2.1 MHz: not a drop-in)',
    'LMR33630ADDAR':
        'Active (ti.com, 2026-11-10); alternate: none -- the B / C grades run at 1.4 / 2.1 MHz instead of 400 kHz (inductor and compensation change), the 400 kHz Q1 grade is VQFN only, and there is no second source at JLC',
    'LMR33630BRNXR':
        'Active (ti.com, 2026-11-10); alternate: LMR33630BQRNXRQ1 TI C1850373 -- the Q1 grade, the same 1.4 MHz B option in the same RNX VQFN (0 at LCSC that day); LMR33630CRNXR C2071783 also sits on the land, at 2.1 MHz',
    'LMV331IDBVR':
        'Active (ti.com, 2026-11-10); alternate: LMV331W5-7 Diodes C107643 -- the same LMV331 SOT-23-5 open-collector comparator, 2.7-5.5 V',
    'LTE-C9901':
        'Production (Octopart, 2026-11-10); alternate: none -- no 0603 IR emitter with this footprint and a matched wavelength and angle at LCSC',
    'TLE5012BE1000':
        'Active (infineon.com ordering code TLE5012BE1000XUMA1, 2026-12-03; 16,663 at JLC, 0 at Mouser with 7,495 on order that day); alternate: none on this land and protocol -- TLE5012BE3005XUMA1 C2655217 is the same die and pinout with the Hall-switch interface preset, read over the same SSC (92 at JLC)',
    'MCP4261-103E/ST':
        'Active (DigiKey; Microchip projects EOL 2036-07, 2026-11-10); alternate: MCP4251-103E/ST Microchip C637078 -- the same TSSOP-14 pinout, 10k dual 257-step; pin 11 WP becomes NC and the wipers are volatile, so firmware restores them at power-up (only 5 at JLC that day)',
    'MMBT3904':
        'no maker lifecycle found (JSCJ; JLC buyable, 4.3M, 2026-11-10); alternate: MMBT3904LT1G onsemi C81464 -- the standard SOT-23 NPN, same pinout',
    'MX126-5.0-02P':
        'no maker lifecycle published (MAX; JLC buyable, 11365, 2026-11-10); alternate: KF126-5.0-2P Cixi Kefa C474900 -- the same 126-style 5.0 mm 2P THT screw terminal, 18 A 250 V',
    'MX128-5.0-02P-Y':
        'no maker lifecycle published (MAX; LCSC C5188463, 2026-11-10); alternate: KF128-5.0-2P Cixi Kefa C474950 -- the generic 128-series 5.0 mm 2P PCB screw terminal, same footprint',
    'NMJ6HCD2':
        "Production (Octopart, 2026-11-10); alternate: none -- Neutrik's own jack footprint and panel cut-out",
    'NUP2105LT1G':
        'Active (DigiKey, 2026-11-10); alternate: PESD2CAN,215 Nexperia C75176 -- 24 V dual CAN-line TVS, SOT-23, two lines and a common pin 3',
    'PB-22E85-S-5.7C-C-W':
        'no maker lifecycle published (Legion; JLC buyable, 2422, 2026-11-10); alternate: PB-22E85PA-S-5.7A-C-W HOOYA C2939301 -- the same 8.5x8.5 DIP-6 self-locking body and 5.7 stem, but a rectangular plunger (cap fit to check) and 2.5 N instead of 1.8 N',
    'PCM1808PWR':
        'Active (ti.com, 2026-11-10); alternate: PCM1808QPWRQ1 TI C2864157 -- the automotive grade of the same part, TSSOP-14',
    'PCM5102APWR':
        'Active (ti.com, 2026-11-10); alternate: PCM5101APWR TI C2667024 -- pin-compatible family member, TSSOP-20, about 106 dB against 112',
    'PD15-22B/TR8':
        "Production (Octopart, 2026-11-10); alternate: CTMLPD15-22B CT Micro C55259952 -- a PD15-22B-style SMD 3.2x2.7 photodiode; its spectral response still to be checked against Everlight's",
    'PNR3015-150M':
        "no maker lifecycle published (APV; JLC buyable, only 878, 2026-11-10); alternate: none -- every other 15 uH 3x3 at LCSC saturates at 0.88 A or below, short of the 1.4 A the LMR16006's current limit needs",
    'PZ1.27-2x8P':
        'no maker lifecycle published (hanxia; JLC buyable, 1909, 2026-11-10); alternate: PZ1.27-2x8PWZ-L13.0-A SHOU HAN C55566475 -- the same 2x8 1.27 mm right-angle gold header; tail and row geometry to be checked against the drawing',
    'RK73B3ATTE2R0J':
        "Active (DigiKey, 2026-11-10); alternate: 25121WJ020JT4E UNI-ROYAL C25479 -- 2512 2 Ohm 5 % 1 W; KOA was chosen for its one-pulse curve, and this one's pulse rating is unchecked",
    'RKJXT1F42001':
        "Active (DigiKey, 2026-11-10); alternate: none -- ALPS only: no other maker's stick + encoder + push shares its footprint",
    'S4B-PH-K-S':
        "Active (DigiKey, 2026-11-10); alternate: PH-4AWD BOOMELE C49994 -- PH-compatible 4-way side-entry THT, 9.9 mm long like JST's, takes PHR-4",
    'S4B-PH-SM4-TB':
        'Active (DigiKey, 2026-11-10); alternate: HC-PH-4AWT HCTL C2845444 -- PH-compatible SMD right-angle 4-way, 12x5.5x8.65 against 11.9x5.5x8.6, takes PHR-4',
    'S4B-XH-A':
        'Active (DigiKey, 2026-11-10); alternate: XH-4AW HCTL C2908613 -- XH-compatible 4-way side-entry THT, takes XHP-4',
    'S4B-XH-SM4-TB':
        'Active (DigiKey, 2026-11-10); alternate: HC-XH-4AWT HCTL C2845685 -- XH-compatible SMD right-angle 4-way with tabs, body 10.5x15x6.1 against 10x15x6: land pattern to be checked against our footprint',
    'S6B-PH-SM4-TB':
        'Active (DigiKey, 2026-11-10); alternate: HC-PH-6AWT HCTL C2845446 -- PH-compatible SMD right-angle 6-way, 16x5.5x8.65 against 15.9x5.5x8.6, takes PHR-6',
    'S8B-XH-A':
        "Active (DigiKey, 2026-11-10); alternate: XH-8AW HCTL C2908617 -- XH-compatible 8-way side-entry THT at 2.5 mm, takes JST's XHP-8 housing",
    'SMBJ5.0A':
        'Active (DigiKey, Littelfuse, 2026-11-10); alternate: SMBJ5.0A Brightking C78423 -- the industry-standard 5 V 600 W SMB unidirectional TVS',
    'SMCJ24A':
        'no maker lifecycle found (Brightking; JLC buyable, 5984, 2026-11-10); alternate: SMCJ24A Littelfuse C224045 -- the industry-standard 24 V 1500 W SMC TVS',
    'SMF24A':
        'no maker lifecycle found (Jingdao; JLC buyable, 97924, 2026-11-10); alternate: SMF24A Littelfuse C315999 -- the industry-standard 24 V 200 W SOD-123FL TVS',
    'SN65HVD230DR':
        'Active (ti.com, 2026-11-10); alternate: SN65HVD230DR-JSM JSMSEMI C46596299 -- same-MPN SOP-8 second source of the 3.3 V transceiver, same pinout',
    'SQD50P06-15L':
        'Production (Octopart, 2026-11-10); alternate: SUD50P06-15L-E3 Vishay C3290999 -- the industrial grade of the same -60 V P-channel in DPAK',
    'STM32H753IIT6':
        'Active (st.com); alternate: STM32H743IIT6 ST C89597 -- the same LQFP-176 pinout and firmware without crypto/hash (0 at JLCPCB on 2026-12-08, 319 earlier that day, 1,281 on 2026-12-09)',
    'STM32H743IIT6':
        'Active (st.com, 2026-11-10); alternate: STM32H753IIT6 ST C146558 -- the same LQFP-176 pinout and firmware, plus crypto/hash (only 26 at LCSC that day; 82 at JLCPCB on 2026-12-09)',
    'SWPA5040S4R7MT':
        'not confirmed (DigiKey lists only the +-30 % SWPA5040S4R7NT, Active; JLC buyable, 3983, 2026-11-10); alternate: FNR5040S4R7MT cjiang C167963 -- 5x5 shielded 4.7 uH +-20 %, Isat 3.8 A (over our 3.5 A minimum), Irms 3.3 A',
    'TAXM12M4RFBCCT2T':
        'no maker lifecycle published (Yajingxin; JLC buyable, 35061, 2026-11-10); alternate: X322512MOB4SI YXC C70565 -- 3225 4-pad 12 MHz, CL 12 pF, ESR 80 Ohm, tighter tolerance',
    'TAXM25M4RDBCCT2T':
        'no maker lifecycle published (Yajingxin; JLC buyable, 17992, 2026-11-10); alternate: X322525MMB4SI YXC C70582 -- 3225 4-pad 25 MHz, CL 10 pF, but ESR 50 Ohm against our 30 Ohm max: oscillator margin to re-check',
    'TAXM8M4RFDCET2T':
        'no maker lifecycle published (Yajingxin; JLC buyable, 58529, 2026-11-10); alternate: XXDCELNANF-8MHZ TAITIEN C367183 -- 3225 4-pad 8 MHz, CL 12 pF; its ESR is unlisted, to be confirmed at 250 Ohm or below',
    'TCAN3413DR':
        "Active (ti.com, 2026-11-10); alternate: TCAN3403DRQ1 TI C31086109 -- TI's automotive twin, same SOIC-8 pinout with VIO on pin 5, +-58 V bus (0 at JLC on 2026-11-10). NOT TCAN3414: its pin 5 is SHDN, and tied to VIO it sits in shutdown",
    'TLC5971RGER':
        'Active (ti.com, 2026-11-10); alternate: none -- TI is the only source, and the sibling TLC59711 is HTSSOP-20, not VQFN-24',
    'TLV320ADC5140IRTWR':
        'Active (ti.com family table in the datasheet, read 2026-12-09); alternate: TLV320ADC3140IRTWT TI C1852021 -- pin, package and register compatible (TI device comparison table), 106 dB against 108',
    'TLV320ADC3140IRTWT':
        'Active (ti.com, 2026-11-10); alternate: TLV320ADC5140IRTWR TI C2876368 -- pin-compatible family member in the same WQFN-24 4x4',
    'TLV9061IDBVR':
        'Active (ti.com, 2026-11-10); alternate: TLV9061QDBVRQ1 TI C22439604 -- the AEC-Q100 grade of the same part, SOT-23-5',
    'TLV9062IDGKR':
        'Active (ti.com, 2026-11-10); alternate: TLV9062QDGKRQ1 TI C4367989 -- the AEC-Q100 grade of the same part, VSSOP-8 (0 at LCSC that day)',
    'TPS2553DBVR':
        'Active (ti.com, 2026-11-10); alternate: TPS2553QDBVRQ1 TI C130055 -- the AEC-Q100 grade of the same part, SOT-23-6',
    'TPS7A2033PDBVR':
        'Active (ti.com, 2026-11-10); alternate: LP5907MFX-3.3/NOPB TI C80670 -- the same SOT-23-5 IN/GND/EN/NC/OUT pinout, a low-noise 3.3 V LDO, but 250 mA against 300: check the load',
    'TS3USB221ARSER':
        'Active (ti.com, 2026-11-10); alternate: TS3USB221ARSER-HXY HXY C49108275 -- same-MPN UQFN-10 1.5x2 second source (FSUSB42UMX is 1.4x1.8: a different land)',
    'TS3USB221RSER':
        'Active (ti.com, 2026-11-10); alternate: TS3USB221ARSER TI C128396 -- the pin-compatible A revision, the same UQFN-10 1.5x2',
    'TS5A3159DCKR':
        'Active (ti.com, 2026-11-10); alternate: TS5A3159ADCKR TI C475493 -- the pin-compatible A revision, the same SC-70-6',
    'TUSB320LAIRWBR':
        'Active (ti.com, 2026-11-10); alternate: TUSB320LIRWBR TI C2836598 -- the same family and X2QFN-12 pinout; LI vs LAI defaults still to be compared',
    'TYPE-C-31-M-12':
        "no maker lifecycle found (HRO; Octopart lists no status, 2026-11-10); alternate: none -- no other maker's 16P receptacle with a verified identical footprint at LCSC",
    'USB3300-EZK-TR':
        "Active (DigiKey, 2026-11-10); alternate: none -- the ULPI PHY pinout is the USB3300's own (USB3320 and similar differ)",
    'USBLC6-2SC6':
        'Active (st.com, 2026-11-10); alternate: USBLC6-2SC6 UMW C2687116 -- same-MPN second source, SOT-23-6, same pinout',
    'VLS6045EX-6R8M':
        "Active (DigiKey, 2026-11-10); alternate: none -- no 6x6 6.8 uH at LCSC reaches 4.7 A Isat; SWPA6045S6R8MT Sunlord C57254 (4.3 A) only if the 5 V buck's peak allows it",
    'WPN4020H4R7MT':
        'Active (DigiKey, 2026-11-10); alternate: CKCSA4020-4.7uH/M CENKER C354583 -- 4x4 shielded 4.7 uH +-20 %, Isat 4.0 A (our design point), Irms 2.85 A, 110 mOhm',
    'XL-5050RGBW':
        "no maker lifecycle published (XINGLIGHT; JLC buyable, 52409, 2026-11-10); alternate: HL-5050RGBW-S1 HONGLITRONIC C917441 -- 5050 8-pin RGBW with separate anodes and cathodes; its die-to-pin map to be checked against XINGLIGHT's before it counts",
    'YZF0002-38080-02':
        'no maker lifecycle published (Xinyangze; JLC buyable, 486 = 30 instruments at 16, 2026-11-10); alternate: none -- no other side-mount SMD pogo with this barrel and land, and above 12 V, at LCSC',
    # brain_board's parts (manual review M42, 2026-11-30)
    'A127M05-0B30P51-H10A40':
        "no maker lifecycle read (JXTCONN; JLC buyable, 875, 2026-11-30); alternate: HC-PZ127-7.2L-2x15PS Hong Cheng C42163015 (473) -- a 2x15 1.27 mm vertical SMD pin header; its land and pin length still to be checked against JXTCONN's drawing",
    'DMP4015SPS-13':
        'no maker lifecycle read (Diodes; JLC buyable, 2,503, 2026-11-30); alternate: DMP4015SPSQ-13 Diodes C384564 (259) -- the same die and PowerDI5060-8 land in the automotive grade, same ratings (-40 V, +-25 V gate, 15 mOhm at -4.5 V)',
    'STUSB4500QTR':
        'no maker lifecycle read (STMicroelectronics; JLC buyable, 5,401, 2026-12-04); alternate: none on this land -- the STUSB4500LQTR is the same die without the dead-battery pins in a different package, and any other PD sink (HUSB238, CH224 family) means a new port block',
    'SMCJ22A':
        'no maker lifecycle read (EIC Semicon; JLC buyable, 2,375, 2026-12-04); alternate: SMCJ22A BORN C383717 (3,299) or Liown C2990093 (2,717) -- one industry part number, the same 24.4-26.9 V / 35.5 V at 42.3 A on each sheet, and each has a footprint in the fab library. NOT a 600 W SMBJ22A, which clamps over the 28 V the port chip stands',
    'APS1513M100F':
        "no maker lifecycle read (Coilank; JLC buyable, 183, 2026-11-30); alternate: SRP1513CA-100M Bourns C17209948 -- the part the Coilank copies (10 uH, 16.5 x 15.5 mm moulded, same land), only 2 at JLC that day; Coilank's own automotive grade AAPS1513M100F C49261563 (173) is the stocked fallback",
    'B0509S-1WR3':
        "no maker lifecycle read (YLPTEC; JLC buyable, 1401, 2026-11-30); alternate: B0509S-1WR3 EVISUN C7500906 (1199) -- the same MPN, the Mornsun-pattern 1 W 5 V to 9 V isolated SIP-4; its pin drawing, isolation and no-load output still to be checked against YLPTEC's",
    'BSS138-7-F':
        'no maker lifecycle read (Diodes; JLC buyable, 397670, 2026-11-30); alternate: BSS138LT1G onsemi C82045 (182093) -- the same SOT-23 G/S/D 50 V logic-level NMOS; its threshold band to be checked against the 0.5-1.5 V the 1.8 V pass gates were signed on',
    'CH334P':
        "no maker lifecycle published (WCH; JLC buyable, 22108, 2026-11-30); alternate: none -- WCH's own QFN-16 3x3 hub pinout; the other CH334 variants are other packages; buy spares",
    'DF40C-100DS-0.4V(51)':
        "no maker lifecycle read (Hirose; JLC buyable, 3429, 2026-11-30); alternate: none -- it is the mate of the CM5's own two DF40 headers, a Hirose-only interface (DF40C-100DS-0.4V(58) C3642394, 670, is the same Hirose part under another packing code, not a second source); buy spares",
    'ISO7710FDR':
        'Active (ti.com, 2026-11-30); alternate: ISO7710FQDRQ1 TI C544533 (40) -- the AEC-Q100 grade of the same part, the same F (default low) option in SOIC-8',
    'ISO7740DBQR':
        'Active (ti.com, 2026-11-30); alternate: ISO7740QDBQRQ1 TI C5216475 -- the AEC-Q100 grade of the same part in QSOP-16 (only 5 at JLC that day); its default-output option to be confirmed as the one fitted',
    'ISO7741DBQR':
        'Active (ti.com, 2026-11-30); alternate: ISO7741QDBQRQ1 TI C5216482 (35) -- the AEC-Q100 grade of the same part in QSOP-16; its default-output option to be confirmed as the one fitted',
    'KT-0603G':
        'no maker lifecycle read (Hubei KENTO; JLC buyable, 118516, 2026-11-30); alternate: 19-217/GHC-YR1S2/6T Everlight C2986059 (569583) -- 0603 green indicator (XINGLIGHT XL-1608UGC-04 C965804 is a second). The makers number anode and cathode differently: re-check the assembly rotation before a swap (fab.PART_NOTES C12624)',
    'KT-0603R':
        'no maker lifecycle read (Hubei KENTO; JLC buyable, 8244640, 2026-11-30); alternate: 19-217/R6C-P1Q2/6T Everlight C2986061 (20826) -- 0603 red indicator (XINGLIGHT XL-1608SURC-06 C965799 and NationStar NCD0603R1 C84263 are others). The makers number anode and cathode differently: re-check the assembly rotation before a swap (fab.PART_NOTES C2286)',
    'LM5122MHX/NOPB':
        'Active (ti.com, 2026-11-30); alternate: LM5122QMHX/NOPB TI C527477 (412) -- the AEC-Q100 grade of the same controller in the same HTSSOP-20',
    'LM74700QDBVRQ1':
        'Active (ti.com, 2026-11-30); alternate: none -- TI is the only source of this SOT-23-6 ideal-diode controller (LM74700QDBVTQ1 C2653623, 122, is the same part on the small reel, not a second source)',
    'LMR33640DDDAR':
        'Active (ti.com, 2026-11-30); alternate: none -- the D (1 MHz) option is the only one the inductor and compensation were sized for: LMR33640ADDAR C2836966 runs at 400 kHz, LMR33630BDDAR C544370 is 3 A at 1.4 MHz, and there is no second source at JLC; buy spares',
    'LP2985-50DBVR':
        'Active (ti.com, 2026-11-30); alternate: LP2985A-50DBVR TI C109382 (17559) -- the tighter-tolerance A grade of the same 5 V 150 mA LDO, the same SOT-23-5 (Active, ti.com, that day)',
    'MA50V330M10X12':
        "no maker lifecycle read (jieerrui; JLC buyable, 13746, 2026-11-30); alternate: none -- no other maker's SMD polymer 330 uF 50 V in a D10 x 12.5 can at JLC (jieerrui's PA50V330M10x15 C46550457 is radial THT, another land); buy spares",
    'MX15EDGRC-3.5-02P':
        'no maker lifecycle read (MAX; JLC buyable, 17127, 2026-11-30); alternate: KF2EDGR-3.5-2P Cixi Kefa C441171 (15727) -- the generic 15EDGRC-style 3.5 mm 2-way right-angle pluggable header (Kangnex WJ15EDGRC-3.5-02P C61791, 1134, is another); its land and its fit to the MX15EDGK plug still to be checked',
    'WSD40120DN56G':
        'no maker lifecycle read (Winsok; JLC buyable, 4389, 2026-12-04); alternate: NCEP4090GU Wuxi NCE Power C502976 -- the part this board carried until 2026-12-04 (0 in stock that day): 40 V, 2.2 / 3.3 mohm, 40 nC, the same DFN5x6 land and pin order (NCE V4.0 p.1), +-20 V gate',
    'PESD2USB5UX':
        "no maker lifecycle read (Nexperia; JLC buyable, 16809, 2026-11-30); alternate: PESD2USB5UXT-Q Nexperia C20235773 (13556) -- Nexperia's automotive listing of the same deep-snapback 2-line 5 V part; its package to be confirmed as the same SOT-23 before it counts. No second maker was found",
    'PTCFW-H22A-005':
        "no maker lifecycle read (YUWENFA; JLC buyable, 3528, 2026-11-30); alternate: none -- no other maker's 16P USB-C receptacle rated 5 A on this land was found (YUWENFA's PTCFW-H22A-003 C54829819 reads the same in the catalogue, but its drawing was not read); buy spares",
    'PZ1.27-2x10P TP':
        "no maker lifecycle published (hanxia; JLC buyable, 1074, 2026-11-30); alternate: A127M05-0B20P51-H10A40 JXTCONN C41427100 (386) -- the 2x10 of the JXTCONN family already fitted at the 30-way ribbon header: 1.27 mm vertical SMD, 1 A; its land to be checked against hanxia's drawing. (The keyed, shrouded BH127VS-20P-H49 C42462829 is another land: a layout change)",
    'PZ1.27-2x8P ZZ':
        "no maker lifecycle published (hanxia; JLC buyable, only 210, 2026-11-30); alternate: PZ1.27-2x8PZZ-L7.2 SHOU HAN C55213912 (1000) -- the same 2x8 1.27 mm straight THT header; its pin length and hole size to be checked against hanxia's drawing",
    'SN74LVC06APWR':
        'Active (ti.com, 2026-11-30); alternate: 74LVC06APW,118 Nexperia C131311 -- the same hex open-drain inverter on the standard TSSOP-14 pinout (only 2 at JLC that day; SN74LVC06APWR-TP TECH PUBLIC C55807806, 2500, is the stocked same-MPN second source)',
    'SN74LVC1G139DCTR':
        "Active (ti.com, 2026-11-30); alternate: none -- no other maker's 1G139 in SM8 at JLC (SN74LVC1G139DCTT C2869544 is the same TI part on the small reel, 0 in stock); buy spares",
    '74LVC1G17W5-7':
        'no maker lifecycle read (Diodes Incorporated; DS35124 Rev. 8-2, April 2021; JLC 10,538, 2026-12-08); alternate: 74LVC1G17GV,125 Nexperia C6076 (4 that day) -- the same Schmitt buffer, same five pins, on the same land, the part fitted until 2026-12-08 (VT+ 1.26-1.71 V at 3.0 V against 1.50-2.00 V here: both hold FLASH_SNS). In stock the same day on the same land: Tech Public C19829593 (903), GTIC GT74LVC1G17S5 C22356925 (2,891), datasheets not read',
    '74LVC1G17GV,125':
        'no maker lifecycle read (Nexperia; product data sheet Rev. 16, 12 July 2024; JLC 2,302, LCSC 2,300, 2026-11-30); alternate: SN74LVC1G17DBVT TI C2862344 (16) / DBVR C7836 -- the same Schmitt buffer, same five pins, SOT-23-5 on the same land, the part fitted until 2026-11-30 (VT+ 1.48-1.92 V at 3.0 V against 1.26-1.71 V here: both hold FLASH_SNS). Deep stock if both run out: UMW C7394021 or Tech Public C19829662, clone datasheets, still to be checked',
    'SN74LVC1G17DBVT':
        'Active (ti.com, 2026-11-30); alternate: 74LVC1G17GV,125 Nexperia C6076 (2262) -- the same Schmitt buffer on the standard 5-pin pinout, SC-74A on the SOT-23-5 land. THIN: C2862344 read 16 that day; SN74LVC1G17DBVR C7836 is the same TI part on the large reel (9)',
    'SN74LVC2G06DBVR':
        "Active (ti.com, 2026-11-30); alternate: 74LVC2G06GV,125 Nexperia C548558 (116) -- the same dual open-drain inverter, SC-74 on the SOT-23-6 land; its pin order still to be checked against TI's",
    'TLV6700DDCR':
        'Active (ti.com, 2026-11-30); alternate: TLV6700QDDCRQ1 TI C2870089 -- the AEC-Q100 grade of the same window comparator, the same SOT-23-THIN 6 (0 at JLC that day)',
    'TPS22918DBVR':
        'Active (ti.com family page, 2026-11-30); alternate: TPS22918TDBVRQ1 TI C2653760 (1914) -- the AEC-Q100 grade of the same 2 A load switch, the same SOT-23-6',
    'TPS259470ARPWR':
        'Active (ti.com, 2026-11-30); alternate: none -- the A (auto-retry) option is the one the design was signed on: TPS259470LRPWR C3662793 latches off instead (0 in stock), and there is no second source; buy spares',
    'TPS552892QWRYQRQ1':
        'Active (ti.com, 2026-11-30); alternate: TPS552892RYQR TI C19272254 (2957) -- the commercial grade of the same 36 V buck-boost in the 21-pin 3x5 VQFN-HR; the wettable-flank land still to be checked against the plain one',
    'TUSB321RWBR':
        'Active (ti.com, 2026-11-30); alternate: TUSB321AIRWBR TI C2674046 (2888) -- the same family in the same X2QFN-12; what the AI option changes still to be compared before it counts',
    # connector board R1 (2026-12-01). Stock is JLC's on that day; no maker's lifecycle page was read for any of them
    'B4B-PH-SM4-TB':
        'no maker lifecycle read (JST; JLC buyable, 1768, 2026-12-01); alternate: B4B-PH-SM4-TBT(LF)(SN) JST C265116 (929) -- the same header on the other reel code; its land is this one',
    'BAT54A':
        'no maker lifecycle read (Hottech; JLC buyable, 155885, 2026-12-01); alternate: LBAT54ALT1G LRC C12743 (233867) -- a common-anode Schottky pair in SOT-23, 30 V; confirm pins 1 / 2 cathodes, 3 anode on its sheet before the swap',
    'BAV70':
        'no maker lifecycle read (CJ; JLC basic part, 489782, 2026-12-01); alternate: BAV70,215 Nexperia C2501 (1161149) -- the part this is a second source of: common-cathode pair, SOT-23',
    'DB2ERC-3.81-4P-BK':
        'no maker lifecycle read (DORABO; JLC buyable, 1650, 2026-12-04); alternate: DB2ERC-3.81-4P-GN DORABO C395698 (17227) -- the same header in green, same drawing and land; MAX MX15EDGRC-3.81-04P C5188159 (7020) is the same 3.81 mm land from a second maker',
    'DB2ERC-2.54-2P-GN':
        'no maker lifecycle read (DORABO; JLC buyable, 9472, with its plug DB2EK-2.54-2P-GN-S C2927483 at 9121, 2026-12-01); alternate: the Cixi Kefa KF2EDGR-2.54 2-way with its KF2EDGK plug -- the generic 2.54 mm pluggable pair, as named for the connector board\'s 4-way; its LCSC code, land and fit to the DORABO plug still to be checked',
    'DB2ERC-2.54-4P-GN':
        'no maker lifecycle read (DORABO; JLC buyable, 29718, with its plug DB2EK-2.54-4P-GN-S C2927485 at 20603, 2026-12-01); alternate: KF2EDGR-2.54-4P Cixi Kefa C577596 (3973) with its plug KF2EDGK-2.54-4P C577528 (414) -- the generic 2.54 mm pluggable pair; its land and its fit to the DORABO plug still to be checked',
    'MA50V220M10x10':
        'no maker lifecycle read (jieerrui; JLC buyable, 30019, 2026-12-01); alternate: RYHV50V220UF10*10 C48970602 (702) -- an SMD polymer 220 uF 50 V in a D10 x 10.5 can; its ripple rating and land still to be checked against C5 / C6',
    'MX15EDGRC-3.5-04P':
        'no maker lifecycle read (MAX; JLC buyable, 5403, 2026-12-01); alternate: KF2EDGR-3.5-4P Cixi Kefa C441173 (8789) -- the generic 3.5 mm 4-way right-angle pluggable header; its land and its fit to the MX15EDGK plug still to be checked',
    'TL431BIDBZR':
        'no maker lifecycle read (TI; JLC buyable, 89408, 2026-12-01); alternate: TL431BQDBZR TI C190245 (13965) -- the same 0.5 % B grade in the same DBZ package and pin order (cathode 1, ref 2, anode 3), rated to 125 C. NOT a TL432 and not another maker\'s SOT-23 431 without reading its pin order: the clamp depends on it',
    'TMC2209-LA-T':
        'no maker lifecycle read (Trinamic / Analog Devices; JLC buyable, 22355, 2026-12-01); alternate: none -- TMC2208-LA-T (C115944, 18374) shares the QFN28 package but has no StallGuard / DIAG output and 570 mohm bridges against 170, and its pins were not compared one by one: a design change, not a swap; buy spares',
    # optical board R2, 2026-12-03 (web read by a sub-agent; maker sites for Diodes, Microchip and Nexperia
    # refused the reader, so those statuses are the distributor's). "unverified" means exactly that.
    'AP7361C-Y5-13':
        'Active (DigiKey, 2026-12-03; Diodes page not readable); alternate: AP7361EA-Y5-13 Diodes -- its datasheet shows SOT89-5 with 1 EN, 2 GND, 3 ADJ, 4 IN, 5 OUT, 0.8 V reference, 1 A, 2.2-6 V in. Same maker, so a fallback for a variant going away, not a second source',
    'DMG1012T-7':
        'Active (DigiKey, 2026-12-03); alternate: DMN2004TK-7 Diodes, SOT-523, 20 V -- gate threshold 0.5-1.0 V, the range the drain divider is set for; weaker (0.54 A, 0.70 ohm at 2.5 V), which a 1.6 mA drain does not notice. ITS PIN NUMBERS WERE NOT READ: compare gate / source / drain against DMG1012T before using it',
    'DMN2300UFB4-7B':
        'Active (DigiKey, 2026-12-03); alternate: PMZ130UNEYL Nexperia, SOT883 (DFN1006-3), 20 V, about 0.22 ohm at 2.5 V, listed by DigiKey as a substitute -- PINOUT UNVERIFIED for it (neither datasheet could be opened) and it is 0.48 mm tall against about 0.4: read both drawings before using it',
    'MCP4725A0T-E/CH':
        'Active (DigiKey US, 2026-12-03; one regional DigiKey page showed Not For New Designs, unconfirmed); alternate: none -- the maker-recommended MCP4726A0T-E/CH is the same SOT-23-6 but has VREF where this has A0 and a different command set (from memory, not a datasheet read), so it is a board and firmware change',
    'TCA9543APWR':
        'ACTIVE (TI product page, 2026-12-03); alternate: PCA9543APW NXP, TSSOP14 -- NXP datasheet pins 1-14: A0, A1, RESET, INT0, SD0, SC0, VSS, INT1, SD1, SC1, INT, SCL, SDA, VDD, the same order. NXP lifecycle not read',
    'VEMD8081':
        'no maker lifecycle published (Vishay); Active (DigiKey, 2026-12-03); alternate: none that is optically equal -- VEMD8080, its predecessor in the same 4.8 x 2.5 mm package, gives about 15 % less current (distributor note); its lands were not compared. The optics were ray-traced for the 8081',
    'VSMB2000X01':
        'no maker lifecycle published (Vishay); Active (DigiKey UK, 2026-12-03); alternate: none -- VSMB2020X01 is the gullwing twin (shines the other way, not a drop-in); the nearest reverse-gullwing 940 nm part, VSMY2940RG, is the same 2.3 x 2.3 x 2.8 body but +-10 deg and 145 mW/sr against +-12 deg and 40, so the drive and the gain calibration change; its lands were not compared',
    'XL9535QF24':
        'no maker lifecycle published (XINLUDA; LCSC shows none, 2026-12-03); alternate: TCA9535RTWR TI, WQFN-24 4 x 4, Active -- P00-P07 on pins 1-8, GND 9, P10-P17 on 10-17, A0 18, SCL 19, SDA 20, VCC 21, INT 22, A1 23, A2 24, pad 2.45 mm against 2.6 here. That is pin for pin the XL9535 order this board is built on (XINLUDA rev 2.4 Table 2, QFN column: quality.pinouts on optical_board)',
}

WAIVE = {
    "M42:C84681": ("CH340C kept while stock lasts (lead, 2026-11-10): 97k in stock against "
                   "about 3 per instrument, and R1 is already built on it. The drop-in for when "
                   "it runs out is CH340B C81010 (quality.alternates)"),
}


def stamp(notes):
    """Put the table and the M42 waivers into a board's notes (before board.json is written)."""
    q = notes.setdefault("quality", {})
    q["alternates"] = dict(ALTERNATES)
    q.setdefault("waive", {}).update(WAIVE)
    return notes
