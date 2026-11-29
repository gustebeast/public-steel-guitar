# brain board -- manual review, group "analog" (M7 audio ICs, M21, M22, M24, M35, M41)

Board as checked: netlist scratchpad/mV/srcPS45/output_board.net (2026-11-27), routed board
scratchpad/mV/fold20_a_s1/output_board.kicad_pcb (6 layers: F, In1, In2, In3, In4, B). Parsed with
scratchpad/mrev/an/{net,pcb,region,xing,cov,xtal,xtal2}.py (read-only). Datasheets through
tools/datasheet.py; maker errata pages through ti.com product pages (WebFetch, 2026-11-29).

DESIGN SOURCE (coordinator's correction): all generator evidence re-checked in the bronner worktree,
public-steel-guitar-bronner/elec at de3e9eaf1 (copies: scratchpad/mrev/an/src/). The worktree HEAD is now
9e92260e5, and `git diff de3e9eaf1 HEAD -- elec/brain_board.py elec/brain.py` is empty. Every cited point
reads the same there: C39/C42/R14/R16/R24/C24/C19/C20/C30-C33 values and descriptions (bronner brain_board.py
2177-2251), Y1/C15/C16 (1351-1359), Y2 X322512MSB4SI with "~16 pF" (846, 859-860), U10's stale PA5 text (1730),
U32-U34 (492-506), K1/Q1 (1782-1821), PE8 PWR_BTN (312), C49 (784); brain.py power button R50/R51/C48/R55/C50/
R57/R58 (412-452); part_alternates.py 169-170 and fab.py 169/315 likewise unchanged. Line numbers in this file
are bronner's. The main-vs-bronner differences (U36 TPS2552, U17 pins) touch none of this group's items.

---

### M7 -- IC circuit matches its datasheet application (U2, U3, U7-U9, U11, U10, U12, U32-U34, K1/Q1)
VERDICT: FINDING (two small ones; the pin-level circuit of every listed IC matches its sheet)

SIGNATURE (once F1/F2 are fixed or recorded):
"U2 PCM1808 (SLES177A p.14 Table 2, p.19 Fig 26): MD1=MD0=FMT=AGND = slave, 256/384/512 fS autodetect, I2S;
SCKI = I2S_MCK_ISO (256 fS); VINL+VINR on ADC_IN through C24 1 uF (2 x 60k: 5.3 Hz); VCC/VDD/VREF each 0.1 +
10 uF (C13/C21, C22/C23, C19/C20); AGND+DGND one net. U3 PCM5102A (SLAS859C p.26 Fig 33): FLT/DEMP/FMT low,
XSMT to AVDD (p.16 allows), SCK = MCK, CAPP-CAPM 2.2 uF C32, VNEG 2.2 uF C33, LDOO 0.1 + 10 uF, 470R/2.2nF out
filter (R13/C34, R23/C45), load 20 k vs 1 k min (p.6). U7/U8/U9 followers, U11 inverter R26=R27 10k 0.1 %
about VMID; SOT-23 1 OUT 2 V- 3 IN+ 4 IN- 5 V+ (SBOS839). U12 TS5A3159 (SCDS174C p.3/p.4): 1 NO RING_GAIN,
3 NC INV_OUT, 4 COM U9, 6 IN JACK_MODE_ISO, VIH 2.4 V at 5 V. U10 AD8402 (Rev E p.4/p.12): SHDN to VDD, RS
R38/C62 POR, VIH 2.4 V vs 3.3 V isolator outputs. U32/U33 ISO7741/7740 (ZHCSF48F p.7) and U34 ISO7710F
(ZHCSFQ7B p.3) pin for pin, EN1/EN2 tied high, 0.1 uF per VCC 1.3-2.0 mm. K1 G6K-2F-Y DC5 237 ohm 21 mA,
must-operate 4.0 V vs V5_PRE >= 4.8 V; Q1 AO3400A 48 mohm max at Vgs 2.5 V (gate ~3.2 V), R36 off in reset, D4
K to V5_PRE."

FINDINGS:
- F1 (record wrong, value probably wrong). C39 (1 uF, AUDIO_SEL -> OUT_BUF_IN) and C42 (1 uF, RING_SEL ->
  RING_BUF_IN) are described "1.6 Hz into R16" / "C39's mirror", but U10's track A1-B1 (and A2-B2) is
  RAB = 8-12 k (AD8402 Rev E p.4, the -10 part) from that node to VMID, in parallel with R16 / R22 (100 k).
  The load is 100k || 10k = 9.1 k (7.4-10.7 k): corner 1/(2 pi 1 uF 9.1k) = 17.5 Hz (15-21.5 Hz), -0.30 dB and
  15 deg lead at C2 65 Hz (-0.45 dB worst). This is the 16 Hz corner the C38 note (2026-10-06) rejected, now on
  both throws and both legs. Change C39 and C42 to 10 uF 0805 (1.75 Hz) or correct both descriptions. Same
  values in output_panel R2 (copied).
- F2 (record wrong). The same shunt makes the DAC attenuator R13+R14 (10.47 k) into R15 || 9.1 k = 4.76 k:
  0.313, so 2.1 Vrms (5.94 Vpp) arrives as 1.86 Vpp at OUT_BUF_IN, not the "~3 Vpp" R14's description gives
  (ring leg R23/R24/R25 identical, so the legs still match). Correct the R14/R24 descriptions (or retune if
  3 Vpp was the target -- note M22: 3 Vpp would reach TLV9061's input-pair transition).
- Stale text, no effect: U10's comment still says CS "rests at 3.0 V ... inside the MCU pin's 3.6 V -- PA5"
  and "POT_SCK / POT_SDI ... floating"; CS/SCK/SDI are now ISO7740 push-pull outputs (U33.13/12/11), which
  default HIGH with side 1 unpowered (non-F part) -- deselected. R39/R40 are now redundant but harmless.

CHECKED: netlist pins of U2, U3, U6-U12, U32-U34, K1, Q1, D4, R5, R36 (scratchpad/mrev/an/q.py);
PCM1808 C55513 (SLES177A) p.3, p.4 (0.6 VCC Vpp, 60 k), p.14, p.19-20; PCM5102A C107671 (SLAS859C/ZHCSA60C)
p.5, p.6, p.16, p.26, p.28; TLV9061 C398358 (SBOS839I) p.15, p.24; TS5A3159 C46388 (SCDS174C) p.3-4; AD8402
C652775 (Rev E) p.4, p.6; ISO7741 C913840 p.7; ISO7710F C2865544 p.3-4; G6K C47190 p.3; AO3400A C20917 p.1-2;
cap-to-pin distances on fold20_a_s1.

---

### M21 -- converters and their analog inputs have a quiet ground
VERDICT: FINDING (ground structure is right; reference/regulator capacitors are not at their pins)

SIGNATURE (after the fix):
"AGND is its own net with no copper to GND: crossings only in U30 (DC-DC), U32-U34 (isolators) and K1's
coil-contact gap (coil pads y 96.35, contacts <= 93.15, moat y 94-95). AGND pours on In1, In4 and B.Cu over the
whole audio L (x 24.6-86, y 50-76 plus x 52-86, y 76-94), 1 mm keep-out moat round it; every track and via
inside it is an audio-section net (none of GND's). U2 AGND/DGND (pins 2, 5) and U3 AGND/CPGND/DGND (3, 9, 19)
are the one AGND net over that unbroken plane (TI SLES177A p.19: join under the package). No analog/I2S
crossing without a plane between, except JACK_MODE_ISO (static) at 90 / 45 deg on In2/In3. Inductors L1, L202,
L204 >= 45 mm from U8/U2; Y1 20 mm from U32. VREF: C19/C20 at U2.1; LDOO/CAPP/VNEG caps at U3's pins."

FINDINGS:
- F1 (must fix in placement). ADC reference decoupling is not at the pin. TI SLES177A p.20: "0.1-uF ceramic and
  10-uF ... between VREF and AGND ... as close as possible to the VREF pin". On fold20_a_s1 U2.1 (ADC_VREF) is
  at (74.32, 52.65); C19 100 nF at (70.28, 51.2) is 3.5 mm of 0.2 mm F.Cu away, and C20 10 uF at (56.59, 52.2)
  is 16.9 mm along the same track, which passes 0.40 mm from I2S_CK_ISO (BCK) near (70, 51.5). Place C19 at
  pin 1 / pin 2 (VREF/AGND are adjacent pins) and C20 beside it; pin these placements for the router.
- F2 (should fix). PCM5102A on-chip rails: DAC_LDOO (U3.18) to C30 0.1 uF 9.4 mm and C31 10 uF ~9.4 mm (TI
  p.28 asks 0.1 uF decoupling on LDOO; Fig 33 draws it at the pin); CAPP-CAPM flying cap C32 4.8 mm; VNEG C33
  5.4 mm. Move C30/C31 to pins 18/19 and C32/C33 to pins 2-5 (charge-pump loop).
- Note (accepted, not a finding): ADC_IN (U8 -> C24 -> U2.13/14) runs 29.8 mm, 5.9 mm of it on In2 1.05 mm from
  I2S_CK_ISO; it is driven from U8's output through C24 (low impedance), over the In1 AGND plane. PICKUP_IN
  (1 M node) is 22.2 mm across F/In2/In3 because R8 sits 19 mm from U8 -- worth pinning R8 at U8.3 in the
  next placement.

CHECKED: AGND zones and keep-out outline in output_board.kicad_pcb; region.py (parts/tracks/vias inside the AGND
outline), cov.py (AGND fill 75-92 % under U2/U3/U7-U12 pad areas, via antipads only), xing.py (In2/In3
crossings, same-layer gaps < 1 mm), ADC_VREF/ADC_IN/PICKUP_IN segment lists; PCM1808 SLES177A p.19-20;
PCM5102A p.26, p.28; inductor/crystal positions.

---

### M22 -- every op-amp section inside its limits (U7, U8, U9, U11 TLV9061)
VERDICT: SIGN (decision recorded below; bronner please copy the U8 -> ADC decision into the generator at C24)

SIGNATURE:
"Four single TLV9061 on +5V_A, all used: U7/U8/U9 followers, U11 unity inverter about VMID (R17/R18 100k,
C40 10 uF). Input range (SBOS839I p.15): V- -0.1 to V+ +0.1; the input-pair transition is V+ -1.2 to -1.0 V
(p.24), 3.8-4.0 V here. Signals: DAC at OUT_BUF_IN/RING_BUF_IN 1.86 Vpp (R13+R14 into R15 || R16 || RAB),
1.57-3.43 V, below it; U11's inputs sit at VMID always. The pickup (U8) is unity gain: peaks above ~1.1 V
cross the transition (CMRR 103 -> 87 dB typ) -- accepted, the ADC clips at 1.5 V peak (0.6 VCC Vpp) anyway.
Output swing 20 mV from the rails at 10 k; the jack loads are >= 10 k through 220 R, a TS-shorted ring is
220 R AC (6.8 mA). GBW 10 MHz, 55 deg at G=+1, SR 6.5 V/us vs 0.19 V/us needed. Capacitive loads: U7/U9 drive
the cable and C1/C41 through R9/R20 220 R. U8 drives C24 into the PCM1808 with no series R, by decision: its
input is 60 k with an on-chip 1.3 MHz anti-alias filter (SLES177A p.4, p.19), not a bare sampling cap, and
TI's Fig 26 drives VINL/VINR through the 1 uF alone; C38's far side is R15 || 9.1 k or open (relay energised).
U11 drives R27 + U12 + U9's input (pF)."

FINDINGS: none beyond M7 F1/F2 (wrong corner and level in the record), which this signature uses corrected.

CHECKED: TLV9061 SBOS839I p.12 (6 V abs, continuous short), p.15, p.24; PCM1808 SLES177A p.4, p.19; AD8402 Rev
E p.4 (RAB 8-12 k); netlist of VMID, OUT_BUF_IN, TIP_GAIN, BUF_OUT, INV_IN_N/INV_OUT, RING_*, PICKUP_*,
ADC_IN, DIRECT_AC, AUDIO_SEL; output_panel.py M22 (same chain, signed) -- it did not cover the U8 -> ADC
isolation or the transition region.

---

### M24 -- crystal load capacitors vs CL (Y1, Y2)
VERDICT: FINDING (Y2 is the wrong load-capacitance part; Y1's values are right but its layout is not)

SIGNATURE (after the fixes):
"Y1 TAXM25M4RDBCCT2T (Yajingxin sheet, LCSC C403946, p.4): CL 10 pF, ESR 30 ohm max, C0 3 pF max, 100 uW max.
C15 = C16 = 12 pF C0G (C1547, 0402CG120J500NT): (12 + 5..7 stray) / 2 = 8.5-9.5 pF, inside 2 x (10 - 2..5).
gm_crit = 4 x 30 x (2 pi 25 MHz)^2 x (3 + 10 pF)^2 = 0.50 mA/V vs Gmcritmax 1.5 mA/V (DS12110 Rev 10 p.126
Table 44): x3. Y2 <12 pF part> on the CH334P, no external caps: WCH's reference circuits (CH334/CH335 V2.91
p.26-28) draw the 12 MHz crystal with none and p.1 says the oscillator has built-in capacitors; ~16 pF a side
-> 8 in series + ~4 = 12 pF (output_panel M24). Layout: <as re-measured>."

FINDINGS:
- F1 (must fix, part number). Y2 = X322512MSB4SI, LCSC C9002: the fab catalogue reads "YSX321SL 12MHZ ...
  20PF +-10PPM" (C9002 record, componentModelEn X322512MSB4SI). The CH334P's own capacitors give ~12 pF (the
  basis of output_panel's signed M24 and of this generator's "CL from the CH334's own ~16 pF"), so a 20 pF
  crystal runs fast (tens of ppm -- inside USB HS +-500 ppm, but the must-hold comparison fails). Change Y2 to
  X322512MOB4SI (YXC, C70565, 12 pF, 80 ohm, same YSX321SL land; already part_alternates.py's named alternate,
  133k stock) or TAXM12M4RFBCCT2T (C133337, output_panel's Y2). Also: the "~16 pF" figure is not in the CH334
  datasheet text (only "内置电容", p.1); cite output_panel's source or mark it as WCH's informal figure.
- F2 (layout, this routed board). Y1: OSC_IN reaches the crystal by a 7 mm detour through two vias on In3
  (vias 105.04,79.0 and 104.94,81.95) while C15's track goes straight to U1.29 -- so on OSC_IN the cap is beyond
  the IC pin, not behind the crystal; OSC_IN total 15.9 mm. I2S_WS (0.37 mm) and I2S_CK (0.50 mm) run beside the
  OSC tracks on F.Cu; I2S_WS, SAI_FS, SAI_SD1/4/5 (In2), NRST, SAI_SD2 (In3), I2S_MCK, I2S_SDO (B.Cu) cross the
  crystal's pad area under the In1 GND plane. A9 already notes the layer change. Fix:
  place C15 at Y1.1 and C16 at Y1.3 with the crystal between them and U1, both on F.Cu, and keep-out
  F.Cu/In2 under Y1 and its two tracks.
- F3 (layout). Y2: HUB_XI 7.3 mm and HUB_XO 8.3 mm each change to In3 and back (4 vias); SEL_PED on F.Cu and
  In3 and SEL_LEV on In3 pass within the crystal's pad area; +3V3D F.Cu 0.47 mm beside. Move Y2 next to U37
  pins 1-2 (now 6 mm away) on F.Cu with a keep-out.

CHECKED: TAXM25M4RDBCCT2T C403946 p.4; DS12110 Rev 10 p.126 Table 44; YXC YSX321SL family sheet (C9002 PDF,
p.1 -- CL "10pF, 20pF, or specify", no per-PN value) and the JLCPCB catalogue records for C9002, C70565,
C133337, C403946 (via tools/datasheet.py lookup); CH334P C5373042 (V2.91) p.1, p.4, p.26-28; output_panel.py
M24 and its Y2 note (line ~1760); part_alternates.py TAXM12M4RFBCCT2T entry; fab.py 12pF code; xtal.py /
xtal2.py on fold20_a_s1 (pads, tracks, vias, neighbours on every layer).

---

### M35 -- errata read (every IC)
VERDICT: FINDING (the one that matters most, ES0392 for U1, has not been read against THIS board's use)

FINDINGS:
- F1 (must do). U1 STM32H743IIT6: optical.py's M35 read ES0392 rev 15 (2026-10-05) for the OPTICAL board and
  signed "Not used here: the internal OTG PHYs (2.2.13 drive limit, pull-up drift) ... the MCU's ADCs ...".
  This board uses exactly those: OTG_FS on PA11/PA12 with the internal PHY (device to the CM5, and the ROM DFU
  loader path, M43), ADC1 on PA4/PA5 (SENSE_24V/SENSE_5V), plus FDCAN1/FDCAN2, USART1 (PA9/PA10, the ROM loader
  port), I2C1/2/3, SAI4 (A sync-RX + B master-TX with MCLK) -- none of which the optical read covered beyond
  SAI1-3 and I2C2. The optical sign cannot be reused. Someone must open ES0392 (current rev) by hand and read the
  OTG_FS/internal-PHY, ADC, FDCAN, USART, I2C, SAI and system sections against these pins. st.com refused every
  scripted fetch today (curl and WebFetch timed out), as it did for research/review/mcu_optical_stm32h743*.md;
  rev 13 (web.archive) and rev 15 copies were read there for SAI/OTG_HS/system only.
- Makers' pages checked 2026-11-29 (ti.com product page, Technical documentation list): NO errata document for
  PCM1808 (ds Rev B), PCM5102A (Rev C), TLV9061 (Rev N), TS5A3159 (Rev D), ISO7741 page = ISO7740/7741/7742
  (Rev K), ISO7710 (Rev E), LMR33640 (Rev C), TPS2553 (Rev G), INA226 (Rev C), TS3USB221 (Rev M), LM74700-Q1
  (Rev G), LP2985 (Rev S), TUSB321 (Rev C), TPS25947 family page (Rev C; TPS259470A not listed by name),
  TCAN3413 (Rev A), SN65HVD230 (Rev O), TPS552892-Q1 (2023-04), LM5122 (Rev H), TPS22918 (Rev C), TLV6700
  (Rev B), TS3USB221A (Rev C), SN74LVC1G139 (Rev E), SN74LVC1G17, SN74LVC06A, SN74LVC2G06 (none).
  So no TI erratum affects this board. (TPS2553's FAULT deglitch note from pi_cap M35 now applies: U15's FAULT
  is used on OPT_FAULT_N -- the sheet's deglitch is behaviour, not an erratum.)
- UNVERIFIED (fetch refused or not attempted): AD8402 (analog.com timed out), AP33772S (diodes.com 403), AP2112K
  / AP2114H (Diodes, not fetched), USBLC6-2SC6 (st.com timed out), CH334P (WCH: output_panel M35 says datasheet
  only, product page not found; WCH's general statement "no errata sheet" from the CH32 signs), B0509S-1WR3
  (YLPTEC, a module, no errata practice known), CM5 (Raspberry Pi publishes datasheet + product briefs; not
  checked). These need one look by hand before signing.

SIGNATURE (draft, once F1 is done): "read <date>. U1: ES0392 rev <n>, every entry, against THIS board's use
(OTG_FS internal PHY device + DFU, ADC1 INP18/19, FDCAN1/2, USART1, I2C1-3, SAI4 A/B with MCLK, SAI1-3): <items
and firmware notes>. TI: product pages list no errata for <the 25 above> (2026-11-29). <ADI/Diodes/ST/WCH/RPi
results>."

CHECKED: optical.py M35 (line 4208), output_panel.py / motor_ctrl.py / pi_cap.py / lever_sensor.py M35;
research/review/mcu_optical_stm32h743_r2.md (N6) and _r3.md; bronner brain_board.py MCU_IO / FOLD_IO (lines 286-360);
ti.com product pages listed above.

---

### M41 -- switches and buttons debounced on purpose
VERDICT: DECISION-NEEDED

The board's mechanical contacts: the power button (a latching 2P2T on the UI station, off-board, arriving on
J205 ways 15/16 -> JP201 -> SW_SENSE). The jack's switch lugs (J5 TN/RN/SN) are tied to AGND and read by
nothing; FLASH_MODE is a plug sense, already filtered (R45/R46 60 k x C49 1 uF = 60 ms).

FINDINGS:
- Power path: debounced in hardware -- R255 10 k / C250 100 nF (1 ms) into Q203's gate, then Q202's gate network
  (C248 1 uF on R251 100 k / R250 22 k: ~18 ms on, 0.1 s off) (bronner brain.py Q2/R50/R51/C48/R55/C50, lines 396-434, +200 here).
- MCU path: PWR_BTN (U1.69, PE8) comes from SW_SENSE through R257 10 k into Q212's gate (R258 100 k) -- no RC,
  so every bounce of the switch reaches the MCU, and the generator says nothing about firmware debouncing it
  or whether PE8 is an EXTI / wake source. Decide and record one of: (a) "PWR_BTN is polled and debounced in
  firmware (latching switch, e.g. 20 ms stable), never an interrupt or wake", in the MCU_IO comment for PE8;
  or (b) a hardware RC: 100 nF from BTN_OUT_G to GND (with R257 10 k: 1 ms, R258 100 k keeps 91 % of the
  level), required if PE8 is ever used to interrupt or wake.

SIGNATURE (draft): "one contact: the power button (latching 2P2T, off-board, J205 15/16). Its power path is
debounced in hardware: R255 10k / C250 100 nF (1 ms) at Q203, then Q202's gate (C248 1 uF: ~18 ms on, 0.1 s off).
PWR_BTN to U1 PE8 via Q212: <polled and debounced in firmware, 20 ms, not an interrupt | RC R257/Cxxx 1 ms>.
FLASH_MODE (a plug sense, not a switch) is filtered 60 ms by R45/R46 + C49. J5's switch lugs are grounded and
not read."

CHECKED: netlist search for SW*/button/switch/debounce parts; nets SW_SENSE, SW_GATE, BTN_OUT_G, PWR_BTN,
PWR_SW_UP/DN, FLASH_SNS; bronner brain.py 396-455; bronner brain_board.py line 312 (PE8 comment) and C49 line 784 (the only "debounc" hits in either file).
