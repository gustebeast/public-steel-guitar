# Brain board manual review -- group "build"

Board: brain_board, routed fold20_a_s1 (scratchpad/mV/fold20_a_s1), netlist srcPS45 (2026-11-27).
Design source: the bronner worktree (C:/Users/gus/Sync/Documents/Archive/3D/public-steel-guitar-bronner/elec,
branch agent/bronner-brain), which generated the netlist. Line numbers marked "~" are bronner's.
NOTE FOR THE VERIFIER: the M2/M31 and M4/M13/M25 sections were drafted before the coordinator's correction and
cite some MAIN line numbers for brain_board.py; their electrical conclusions were taken from the srcPS45
netlist and the fold20_a_s1 board (both bronner-generated), so they stand, but translate the cites (bronner:
D25 ~652, D11/D15 ~1073, D14/D16 ~1087, D_esd ~1091, D18 ~1403, D2/D3 ~1911, D4 ~1918, D5 ~1932, D7 ~1944,
stack-up ~2419, copper_oz ~2978, via-in-pad ~2964). One fact to correct in M25: on bronner U36 is the
TPS259470A eFuse with ILIM max 1.39 A (R43 2k74; power_paths V5_PRE L1.2>U36.5 1.4 A), not 1.2 A -- the
V5_PRE limits behind U5 add to ~5.2 A, which strengthens that finding.
Every routed-board judgement depends on fold20_a_s1 and must be re-measured on the board actually ordered.

Summary: 0 SIGN, 18 FINDING (some items mix a finding with a missing decision; see each).

> (from m12_m29_m30_m37_m42.md) # brain board -- M12, M29, M30, M37, M42 (build group, fork)
> 
> Source note for all five: the netlist under review (scratchpad/mV/srcPS45/output_board.net, 2026-11-27) was
> generated from **agent/bronner-brain** (it carries U214 SN74LVC1G139, U215 TLV6700, R239/R245 OVP divider,
> R43 2k74 -- none of which are in main's elec/brain_board.py). So the sourcing tables were read from that
> branch (`git show agent/bronner-brain:elec/fab.py`, `part_alternates.py`, tip 9e92260e5, 2026-11-29), not main.
> With main's elec/fab.py five real rows are uncoded (R43 2k74, R239 649k 0.1 %, R245 10k 0.1 % 0603, U214, U215);
> with the branch's, all are coded. Whoever signs must sign against the branch that is ordered.

### M2 -- Polarised two-pad parts face the right way
VERDICT: FINDING (the electrical half holds and can be signed; the fab half -- which terminal JLC's footprint calls pin 1 -- is recorded for NO polarised part on this board, and the two LEDs are numbered the opposite way by their maker)

SIGNATURE (draft; signable only once the fab findings below are closed):
"Generator: brain.py _diode(k, a) and brain_board.py _d / _fix put K on pad 1 (KiCad D_*/LED_* pad 1 = K; CP_Elec pad 1 = +). Netlist 2026-11-27 and fold20_a_s1 pads agree, every cathode on the right net: TVS K on the rail -- D11/D15 SMBJ22A PA/PB_VBUS_J, D25 SMF6.0A SVC_VBUS, D201 SMF24A VIN_BRAIN, D203 SMCJ26A +24V; Schottky K toward the load -- D14/D16/D24 SS34 VSTBY; D4 1N4148WT K V5_PRE, A RELAY_COIL (Q1 drain); D217 K BST_BST, A BST_VCC; D28 K SVC_ID; D213 K SW_GATE; D221 K EN5; zeners D208 K SW_SENSE, D212 K VIN_BRAIN (Q202 source), D20-D23 anti-series common anode on Px_GCLAMP; LEDs D18 K GND, D218 K CM5_LED_nACT (R227 1k from +3V3D on A); C313/C314 + on +24V; PESD2USB5UX D219/D220/D222 1/2 K on the bus lines, 3 CA GND (Nexperia p.2). Bidirectional, no polarity: D2/D3/D12/D13 LESD5L5.0CT1G (LRC p.2), D5/D7 TPD1E10B06 (TI p.4-5). Datasheet cathode marks: SS34 MDD p.1 band, SMBJ22A Littelfuse p.1, SMCJ26A Brightking p.1, SMF6.0A/SMF24A Jingdao p.1 pinning, BZT52C1xT/BAT54WS Diodes p.1 band, 1N4148WT JSMSEMI p.1 bar, KT-0603R/G KENTO p.2 (green mark = pin 2 = K). Fab pin 1 per part: <ROTATION-CHECK / previewer result>."

FINDINGS:
1. D18 (KT-0603R, C2286) and D218 (KT-0603G, C12624): the MAKER numbers the anode 1 and the cathode 2 (KENTO approval sheet rev A.0 p.2: pin 1 "+", pin 2 bar, the green corner mark at pin 2) -- the opposite of KiCad's LED_0603 (pad 1 = K). Our nets are right (K on GND / CM5_LED_nACT), but this is exactly the 2026-10-06 photodiode trap: if JLC's library follows the maker, a pad-NUMBER fit (fab_frames.derive) would turn both LEDs a half turn and solder them reversed. Neither code has an entry in elec/fab_frames.json. Change: on order day look at D18/D218 in JLC's previewer (cathode mark against our pad 1 = K) and record it -- a `turn` entry in fab_frames if the fit came out 180 deg -- before paying.
2. No fab-side pin-1 record for the other polarised parts either. elec/fab_frames.json (87 entries) holds only C169430|D_SOD-123F (D201, fit by number, err 0.25, rot 0), C248313|D_SOD-523 (D208, rot 0), C917006|D_SOD-523 (D4/D217, rot 0) and C5274293 ("fab library has no footprint"; bidirectional, harmless). A number fit is not orientation evidence (M2 text). No entries at all for C8678 SS34 (D14/D16/D24), C224015 SMBJ22A (D11/D15), C310042 SMCJ26A (D203), C178260 SMF6.0A (D25), C507911 BZT52C12T (D20-D23, D212), C124205 BAT54WS (D28/D213/D221), C3709087 PESD2USB5UX (D219/D220/D222 -- three asymmetric pads, so a fit is unambiguous, but still unmeasured), C53120968 polymer (C313/C314). No fab package exists for brain_board (elec/out/fab has only can_tee), so there is no ROTATION-CHECK.txt for this board yet. Remains for order day: run fab_package (it derives frames and writes ROTATION-CHECK.txt), then for EVERY part listed above read the cathode / + mark the JLC previewer draws against our pad 1 and write the result into this signature.
3. C313/C314 (jieerrui MA50V330M10X12, C53120968): the maker's sheet (Rev 2.0, p.2 Dimensions) draws the chamfered seat plate but labels neither terminal "+" -- the chamfered-corner = + convention is industry practice, not read off this document. Polarity of the 330 uF / 50 V on +24V (reverse = failure) rests on that convention: UNVERIFIED from the datasheet. Check the part's top marking (negative band) against the CP_Elec_10x10.5 silk "+" on the first reel / in JLC's preview.
(Minor, out of scope: the D-series all use KiCad library silk at 0.12 mm line width -- A12 soft FAIL "thinnest silk line 0.120 mm", see M31.)

CHECKED: elec/brain.py:136 `_diode(tag,value,desc,k,a)` ("KiCad diode lands: pad 1 = K"), brain.py:318-839 diode calls; elec/brain_board.py:173 `_d`, :651 D25, :727 D24, :739 D28, :975-985 D20-D23 (`k += z[1]  # pad 1 = K`), :1017-1041 D11/D15/D14/D16, :1346 D18, :1853-1890 D2/D3/D4/D5/D7; netlist srcPS45/output_board.net (via build_work/bom.tsv); fold20_a_s1 .kicad_pcb read in pcbnew (pads 1/2 nets for all 30 D* and C313/C314 identical to the netlist; all on F); KiCad 10 libs D_SOD-523/D_SMA/D_SOD-123F/LED_0603_1608Metric/CP_Elec_10x10.5 (pad 1 = K / +); elec/fab.py LCSC map; elec/fab_frames.json; cadkit/pcbflow/fab_frames.py docstring; elec/out/fab (no brain_board package). Datasheets via tools/datasheet.py: LESD5L5.0CT1G C5274293 p.2 (Bi-Directional TVS curve); 1N4148WT C917006 p.1 ("marking bar indicates the cathode"); SMBJ22A C224015 p.1 (uni-directional, cathode/anode diagram); SS34 C8678 p.1 ("Color band denotes cathode"); KT-0603R C2286 p.2 and KT-0603G C12624 p.2 (drawing rendered: pin 1 +, pin 2 cathode bar + green mark); BZT52C12T-7 C507911 / BZT52C10T-7 C248313 p.1 ("Cathode Band"); SMF6.0A C178260 p.1 (Cathode/Anode top view); BAT54WS-7-F C124205 p.1 ("Cathode Band"); SMCJ26A C310042 p.1 ("Color band denotes cathode"); TPD1E10B06DYARQ1 C3013901 p.4-5 (pin 1 to 2 or 2 to 1, symmetric); PESD2USB5UX C3709087 p.2 pin table; MA50V330M10X12 C53120968 pp.1-2 (rendered; no + label). SMF24A pinning per output_panel.py:3924 pinouts entry (Jingdao p.1: 1 cathode). Sibling M2s read: motor_ctrl.py:1958, output_panel.py:3638/3953 (they defer reel rotation to ROTATION-CHECK; none faced a maker-reversed LED).


### M3 -- The return path matches the supply path
VERDICT: FINDING
SIGNATURE: (none -- see findings)
FINDINGS:
1. PORT RETURNS ARE SIGNAL TRACK (serious; route-generated but caused by the declarations). PA_GND_J / PB_GND_J carry each USB-C port's whole 3.25 A return (J1/J2 A1/A12/B1/B12 + SH -> FL1.2 / FL2.2). On fold20_a_s1 PA_GND_J is 16.6 mm of 0.2 mm F.Cu + 3.4 mm In2 + 8.7 mm In3 at 0.2 mm, no zone, 0 vias (PB_GND_J the same, 2 vias), while the supply side PA_VBUS_J has a 16.4 mm2 F.Cu zone and 1.0-1.1 mm tracks. 0.2 mm 1 oz at 3.25 A is ~4x under the IPC-2152 width the supply side was given. Cause: power_paths has no ground entries and quality.ground_nets only names the nets; nothing sizes them. Change: add PA_GND_J / PB_GND_J power_paths (J*.A1/A12/B1/B12 -> FL*.2, 3.25 A) or give each a F.Cu pour beside PA/PB_VBUS_J's.
2. GROUND PADS JOIN THE PLANES THROUGH ONE 0.3 mm VIA AND A 0.2 mm STUB. F.Cu has no GND pour (zones: GND only on In1/In4/B.Cu), stitch_scope "exposed", 290 GND vias on the board. Measured island-by-island (pad -> own-layer track -> vias): FL1.3 / FL2.3 (the port's 3.25 A after the choke) 1 via each; Q208.1-3 (boost low-side source, 6.54 A RMS) ONE via at (166.44,125.40) for all three pads; C315 (boost output HF cap) 1 via; U205.9 PGND bar (3.9 A switched) NO via within 3.2 mm, joined by one 0.2 mm F.Cu track; U205.2/.5/.17 1 via each; U5.1 1 via, U5 EP 1 via; C201 / D203 / C80 / C86 1 via each. A 0.3 mm via is roughly 1 A (rule of thumb, not computed from JLC plating) -- every one of these necks, which the rule forbids ("does not neck through a single via"). Change: declare ground via arrays (pour_vias / return_vias) at Q208's sources (>=6), U205.9 (>=6 under/beside the bar), FL1.3/FL2.3, C315, C201, D203, U5.1/EP, or add a F.Cu GND pour in POWER_POLY so these pads sit in copper with stitching.
3. What does hold: In1 and In4 are solid GND/AGND planes (12,607 mm2 GND each, no signals, BOARD_NOTES plane_layers), so once a return is IN the planes it is wide; A15 widest return slot 4.24 mm (limit 5.0). The audio return (AGND) is separated by the 1 mm moat and shares nothing with the power returns (A25). The necks are all at the pad-to-plane step.
Route-dependence: every number above is fold20_a_s1's; the cause (no return declarations) is in brain_board.py and will recur on any route until declared. Re-measure on the ordered board.
CHECKED: fold20_a_s1/output_board.board.json quality.power_paths (55 entries), ground_nets, zones; output_board.kicad_pcb in pcbnew 10 read-only (build_work/gndret.py: same-layer BFS pad -> tracks -> vias for J1 J2 J7 J201 J240 J4 FL1 FL2 D11 D15 C94 C95 C80 C86 C201 C218 C230 C315 D203 U205 U5 Q208 U220 U221 U15; netdump.py widths per layer for PA_GND_J/PB_GND_J/PA_VBUS_J/GND/AGND; probe9.py U205.9); quality.json A15/A25; DRC json (GND not in unconnected).


### M4 -- Capacitor values and ratings suit the load
VERDICT: FINDING
SIGNATURE: (none: must-hold rule, four parts fail. What does hold, to reuse once they are fixed:) "Rated volts per cap are A16's pin_volts (elec/volts/brain_board.json, LCSC codes from fab.py's (value, footprint) map); every cap on a 20-24 V net is a 50 V part except C92/C93. U205 (TPS552892, ZHCSRE2A p.5 rec. op.): CIN effective 4.7-22 uF -- C216/C217 10 uF/50 V 1206 + C218 220 nF/50 V, ~9 uF at 20 V in; COUT effective 10-1000 uF -- C221/C222/C231/C232 22 uF/25 V 1206 (C12891) + C230, ~66 uF at 5.2 V; BOOT C220/C323 100 nF (p.4). U220 (LM5122, SNVS954H): out C305-C309 22 uF/50 V X7R 2220 + C313/C314 330 uF/50 V polymer (20 mohm, 3.5 A ripple each) + C315, ceramics first (10.1 p.44); in C292/C293 22 uF/50 V 2220 + C296; BST C299 100 nF. U31 LP2985 (SLVS522O 8.1.3): COUT >= 2.2 uF -- C164 4.7 uF/25 V + C7 10 uF; CIN >= 1 uF -- C162 1 uF/50 V plus C161 4.7 uF/25 V on the same node through FB1. U30 B0509S (YLPTEC A2.1 p.4 table 1): Cin 4.7 / Cout 4.7 at 5/9 V = C160/C161. U21 AP2114H 'stable with 4.7 uF' (p.1): C152 10 uF/25 V. TPS2553 (SLVS841 p.4) 0.1 uF IN: C118/C241/C235/C247. Steps: +24V bulk 110 uF ceramic + 660 uF polymer; C322 10 uF behind F204 (motors), C244 10 uF behind F203 (lights); K1's 5 V coil on V5_PRE with D4."
FINDINGS:
1. C219 (U205 VCC, pin 18): TPS552892 pin table (ZHCSRE2A p.4, pin 18) asks for a ceramic "greater than 4.7 uF" from VCC to AGND; VCC is 5.05-5.45 V (p.6). C219 is 4u7/10V 0603 X5R (C1705 CL10A475KP8NNNC): nominal = the minimum, rated 1.82x the 5.5 V rail, and a 10 V 0603 X5R at 5.2 V keeps roughly half (no Samsung curve read: UNVERIFIED), ~2-2.5 uF. Change: 10 uF/25 V 0805 X5R (C15850 CL21A106KAYNNNE, basic, already on the BOM) or larger; tps552892_cell.py places C219 as an 0603 at (4.85, 2.62) -- the cell's land must grow.
2. C298 (U220 VCC): SNVS954H p.16: 1-47 uF, >= 10x CBST, and "when operating with a VIN voltage less than 6 V, the value of VCC capacitor must be 4.7 uF or greater". This boost starts at 4.49 V (R301 49k9 / R302 18k2, 'on at 4.49 V') and runs from a 5 V PD contract, so the 4.7 uF clause applies. C298 is 4.7 uF/25 V 0805 X5R (C1779): nominal = the minimum, effective below it at ~4.5-7.6 V of bias. Change: 10 uF/25 V 0805 (C15850): 10x CBST (1 uF) holds, inside 47 uF.
3. C92 / C93 (VIN_BUS bulk, 20 V PD rail, 21.0 V steady worst per net_volts): 22 uF/35 V 1210 X5R (C778721 GMK325BJ226MM-P) = 1.75x nominal / 1.67x worst, under the rule's 2x. Change: 22 uF/50 V 2220 (C784103, already on the BOM for C201/C292/C293/C305-309) or 10 uF/50 V 1206 (C13585) x2 each.
4. U5 LMR33640DDDA (1 MHz, VIN up to 21 V). ZHCSKF5C table 9-2 (p.20) 1000 kHz / 5 V row: COUT typical 3x22 uF, MINIMUM 2x22 uF; CIN 10 uF + 220 nF; 9.2.2.5 (p.22): "a minimum of 10 uF of ceramic capacitance is required", rated preferably 2x VIN, plus a 220 nF/50 V X7R at the pins. Board: COUT C5/C6/C64 = 22 uF/16 V asked, fitted C45783 (25 V X5R **0805**) -- at 5.2 V an 0805 22 uF keeps ~40-50 % (UNVERIFIED: no maker curve read), ~27-33 uF effective against TI's minimum row (2x22 uF, which TI derates only 10 %, p.22: ~40 uF). CIN C2/C17 10 uF/50 V 1206 X5R: ~4-5 uF each at 20 V (UNVERIFIED), ~9 uF < 10 uF; HF C3/C18 are 100 nF, TI asks 220 nF. Change: COUT to 22 uF/25 V 1206 (C12891, as U205's) x3; add a third 10 uF/50 V 1206 or a 22 uF/50 V 2220 on VSTBY; C3/C18 to 220 nF/50 V 0603 X7R (C64705, on the BOM as C218).
5. Minor, record only: C80/C84/C86/C90 are written "10uF/35V" but fitted as the 50 V C13585 (fab.py line 303): the board is right, the value string understates it (one spelling, A11/M40). C235/C260/C261/C262/C68 (100 nF 0402) have no A16 pin rating although fab.py maps them to the 50 V C307331. U42 TPS22918: CIN C66 1 uF < CL C160 4.7 uF -- covered by V5_PRE's bulk 3-6 mm away, not by C66.
+24V: 50 V parts at 24 V nominal = 2.08x (1.95x of the 25.70 V steady worst): meets 2x nominal; the open item already records that PSA publishes no DC-bias curve for C305-C309 and one part is to be measured.
CHECKED: build_work/bom.tsv (all 186 C), elec/fab.py lines 270-400 ((value, footprint) -> LCSC + rated V), elec/volts/brain_board.json net_volts/pin_volts (ratio table rated/steady for every cap), LMR33640DDDAR (LCSC C1852154, TI ZHCSKF5C) PDF p.19-23; TPS552892RYQR (C19272254, ZHCSRE2A -- the non-Q1 sheet; the Q1's C22375748 has no PDF on LCSC) PDF p.4-6; LM5122MHX (C77241, SNVS954H) PDF p.6, p.16, p.44; LP2985-50DBVR (C74511, SLVS522O) PDF p.12-13; AP2114H (C150716) PDF p.1; B0509S-1WR3 (C5369463, YLPTEC A2.1) PDF p.4; TPS2553DBVR (C55266, SLVS841) PDF p.4; R301/R302 UVLO; motor_ctrl.py / output_panel.py M4 for style. DC-bias retention figures are estimates (no maker curve fetched).


### M6 -- High-speed buses are matched and have an unbroken reference
VERDICT: FINDING
SIGNATURE: (none)
FINDINGS:
1. The USB pairs fail on this route (quality A3, 19 FAIL): GADGET, FLASH, HUB2 have no copper on their DP rail (DRC unconnected: GADGET_DP U38-U17 and J202-U38, FLASH_DP U37-U209-U210-U213, HUB2_DP U38-U37); USBB DM changes F.Cu/In3.Cu without its mate, 3 layer changes with no GND via within 1.0 mm (2.67-3.04); MCU skew 42.5 mm (budget 8.3), DM 6 vias vs DP 2 (budget 4, equal_vias), a DM layer change 1.31 mm from GND; SVC rails on different layer sets; USBA_J skew 11.86 mm, 1 via vs 0. Passing: USBA 5.52, USBB 0.63, HUBU 1.00, SVC 8.18, USBB_J 7.01 mm skew. Route-dependent: re-check on the ordered board; the declarations (diff_pairs width 0.2 / gap 0.2, max_vias 4, equal_vias, return_via_mm 1.0) are right.
2. No impedance stated. The pairs are drawn 0.2 / 0.2 for 90 ohm, but neither BOARD_NOTES nor order_options names a JLC 6-layer stack-up (only via_covering POFV; copper_oz 1.0 / inner_oz 0.5 at brain_board.py ~2978), and the pairs change between F.Cu (over In1 prepreg) and In2/In3 (In2 and In3 are ADJACENT signal layers, In3 referenced to In4) -- different geometry per layer. Change: pick the JLC 6-layer stack (JLC06161H-xxxx), compute 90 ohm diff for outer and In3 with JLC's calculator, set width/gap per layer, and put "impedance control: USB pairs 90 ohm diff" on the order (also M37's stack-up line). UNVERIFIED: the impedance 0.2/0.2 actually gives on that stack.
3. DECISION NOT RECORDED for the non-USB clocked buses: SAI1 TDM to J4 (SAI_SCK 12.288 MHz + FS + SD1-SD5, U1 PE5 straight to J4.4, no series R -- open_items says "series-terminate the clock at its source (SAI1 SCK pin)", not done), I2S to the isolators (U32 MCK/CK/WS/SDI), the UI SPI (UI_SCLK) and the LED SPIs (SCK/SDT, 68R at R240-R242). None is a match group. Matching is not needed at these rates (12.288 MHz: 81 ns a bit; 100 mm of skew is ~0.6 ns, <1 %), but the rule wants it written: suggested decision text: "SAI/I2S/SPI: no match group -- 12.288 MHz max, 81 ns bit, skew irrelevant; reference: In1/In4 solid planes, A15 measures every cut; clock series-terminated at its driver (M20)". Also the match 'why' strings are stale (USB: "collects no more than two vias" with max_vias 4; "U17 -> J3", "-> J9" are output_panel refs).
CHECKED: fold20_a_s1 board.json match (10 groups) and diff_pairs; quality.json A3 (19 FAIL / 5 ok) and A15; finish.drc.json unconnected_items (20); bronner brain_board.py stack comment (~2419), copper_oz (~2978), SAI_SCK PE5 (~279), J4 ways (~1166), open_items (~2462); order_options in board.json.


### M9 -- The board can be programmed and probed
VERDICT: FINDING
SIGNATURE: (none)
FINDINGS:
1. Programming access exists: TP1 SWDIO, TP2 SWCLK, TP3 NRST, TP4 GND, TP5 +3V3D, TP6 BOOT0 (bronner brain_board.py ~1321), TP207 nRPIBOOT; the normal path is M43's (signed). But M43 says the debug pads are "laid out for a plug-on spring-pin clip"; on fold20_a_s1 they are scattered over 50 mm: TP1 (125.98,111.1), TP2 (127.39,96.2), TP3 (124.89,75.3), TP4/TP5/TP6 (132.38,63.9)/(130.99,61.4)/(126.89,61.1). No clip or Tag-Connect mates that. Change: hold TP1-TP6 as one cluster (a fixed 2.54 or 1.27 grid the probe rule's pogo clip fits) in the placement intent.
2. A33 FAIL: TP6 (BOOT0) has R65 0.69 mm from its pad (wants 0.75). Route/placement-dependent.
3. No rail test pads and no recorded decision: VIN_BRAIN, VIN_BUS, VSTBY, +24V, +5V_BB/+5V_RAW/+5V_CM5, V5_PRE, +5V_OPT, +3V3_UI, CM5_3V3 and the isolated domain's ISO9 / +5V_A / +3V3_A have no labelled pad (only +3V3D on TP5), and docs/board-bringup-diagnostics.md has no brain_board section saying where each is probed instead (it covers motor_ctrl / optical / output_panel / lever). U16 INA226 reads VIN_BUS/VIN_BRAIN in firmware, which needs a running MCU. Change: either add post-route rail pads (bring-up guide's post_route_refs mechanism) or write the brain board's probe table (rail -> the part leg or cap pad to meter it at) into the bring-up doc and sign by decision.
4. Small: TP207's description says "flash the eMMC over J13" -- J7 on this board.
CHECKED: bom.tsv TP rows; pcbnew positions (build_work/tps.py); quality.json A33; docs/board-bringup-diagnostics.md (grep: no brain section); M43 text in board.json manual.


### M10 -- External connections are protected
VERDICT: FINDING
SIGNATURE: (none)
FINDINGS:
1. Panel USB-C data clamps sit BEHIND the common-mode choke. D2/D3 (J1) are on USBA_DP/DM, the U17 side of FL3 (FL3 1/2 = USBA_DP_J/DM_J at J1, 4/3 = USBA_DP/DM); D12/D13 likewise behind FL4. Routed: D2 13.3 mm / D3 11.5 mm from J1, FL3 6.3 mm from J1; FL4 15.1 mm from J2, D12/D13 11.5-13.1 mm past it. The rule wants the clamp nearer the pins than any ferrite. No decision recorded for it (the code adds FL3/FL4 2026-11-13 and copies D2/D3 "under their old names", bronner ~1091/1911). output_panel's signed M10 ("nothing between them and the connector") no longer carries over. Change: move the four clamps to the _J nets at J1/J2 (between the receptacle and FL3/FL4), or record why behind the choke is acceptable.
2. VBUS TVS is further from the pins than the socket's cap. J1: C94 (100 nF, PA_VBUS_J) 3.1 mm from J1.A9, D11 (SMBJ22A) 6.4 mm; J2: C95 3.5 mm, D15 10.2 mm. The generator intends C94/C95 "behind the TVS" (~1078); placement inverted it. Change: placement hold D11/D15 at the VBUS pins ahead of C94/C95. Route/placement-dependent.
3. No ESD part on CC1/CC2 of J1/J2 (AP33772S U13/U14: CC 34 V abs max for a VBUS short but ESD HBM 2 kV only, DS46176 p.5) or of J7 (TUSB321 U35: CC abs max VDD+0.3, HBM 7 kV, ZHCSDT2A p.4). These are the pins a stranger's cable touches. No decision recorded. Change: add a low-cap CC clamp rated for the 21 V contract on J1/J2 (e.g. a TPD2S300-class part or a 24 V-standoff low-C TVS) and a 5.5 V one on J7's CC, or record the decision.
4. Holds, and can be signed as such: J7 VBUS D25 (SMF6.0A) 3.6 mm from J7.A4 ahead of C51 (6.2 mm); J7 data U44 USBLC6-2SC6 flow-through 3.1/5.0 mm from J7.B7/B6, nothing between; J1/J2 VBUS SMBJ22A sized for the AP33772S's 31/34 V (~1066 comment, Littelfuse p.2 29.1 V at a live plug); J5 jack: D5/D7 inside C1/C41 BY DECISION (phantom guard, ~1924-1948: a clamp on the tip would conduct 48 V phantom through 6.81 k; the DC block passes the edge to the clamp), R10/R21 100 k bleed -- as signed on output_panel M10, same parts/values here (checked: C1/C41 2.2uF/100V, R9/R20 220R, D5/D7 TPD1E10B06); J8 pickup: no clamp by decision, as output_panel M10 ("screw terminal inside the enclosure, hand-wired to the pickup"), C37 100 nF C0G into U8's 1 M-biased input (TLV9061 HBM 2.5-4 kV, SBOS839N p.12) -- restate it for this board; J240 bus lines: D219/D220/D222 PESD2USB5UX at the switches' ribbon-side pins (2.8 mm from U209), the field clamps on connector_board (NUP2105L bus A, ESD5B5.0 bus B) -- recorded at brain.py ~1119; J4/J205 internal ribbons to our own boards; LED SPIs SCK/SDT leave through the connector board with 68R at the source and no clamp anywhere -- record it (as pi_cap M10: inside the instrument). Reverse polarity: USB-C keyed; ORing LM74700 U18/U19 + Q6/Q7 and U43/Q8 stop back-feed between ports; U36 TPS259470A blocks reverse current into V5_PRE (SLVSFC9 p6/p9/p21, ~697). Over-current: the PD source limits; R70/R75 5 mR + AP33772S OCP; F201 4 A after VIN_BRAIN. That inlet OCP relies on the source and the AP33772S -- say so in the signature.
CHECKED: bronner brain_board.py ~640-760 (J7, D25, U44, U36, U43), ~919-1100 (J1/J2 loop: FL1-4, D11/D15, C94/C95, D14/D16, D_esd), ~1904-1960 (D2-D7, D203); brain.py ~1110-1130; connector_board.py docstring + clamps (128, 146); output_panel.py 3693 and pi_cap.py 953 manual M10; pcbnew distances (build_work/dist.py); datasheets via tools/datasheet.py: AP33772SDKZ-13(-FA02) C50341643 p.1, p.5; TUSB321RWBR C139392 p.4; TLV9061IDBVR C398358 p.12.


### M11 -- It fits and can be assembled
VERDICT: FINDING
SIGNATURE: (none)
FINDINGS:
1. The board's own mount is not designed: open_items "the mount: one M4 (branner) at x > -124, not yet placed -- reserve its keepout when it is", and ~2313 "ON HOLD until he places it". fold20_a_s1 has no mounting hole; the board is held only by the floor groove, the deck, J5's panel nut and the CM5 (four M2.5 NPTH Edge.Cuts circles at (138.5/171.5, 54.5/102.5)). The rule cannot be signed until the hole exists with its measured head/washer keepout on both faces.
2. The mated-envelope CAD gate was last run on another placement: elec/geom/brain_board.geom.json from W48k (a5811b10e, 2026-11-20) and the flush-panel change (3700aff9e, 2026-11-23); fold20_a_s1 moved parts, and brain_board.pocket.json must be regenerated whenever parts within 19 mm of the panel edge move (open_items). Re-export geom from the ordered board and run the gate (solid(mated=True)) before signing.
3. Checked and fine on fold20_a_s1: no footprint body under the CM5 outline (x 135-175, y 51-106) other than J201/J202; CM5 hole keepouts: F.Cu and B.Cu rule-area zones within 2.4 mm of every hole, no outer copper; inner copper only (In2/In3 tracks 2.1-2.3 mm from the 102.5 hole centre, In1/In4 GND) -- not under a head. All 471 parts on F.Cu. Tight spot for the gate to confirm: J205 (2x8 vertical IDC, (130.15,70.66)) beside the module edge at x 135 -- the plug body and the fingers that seat it.
CHECKED: bronner brain_board.py ~2285-2330, open_items; git log of elec/geom/brain_board.geom.json; pcbnew (build_work/holes.py, cm5.py, tps.py); cm5_mech.py MODULE / cutouts.


### M12 -- The order is right
VERDICT: FINDING (the rule can only be closed on order day; two rows would FAIL it today)
SIGNATURE: (not signable yet)
FINDINGS:
- Tool exists: cadkit/pcbflow/order_check.py (128 lines). `python3.12 cadkit/pcbflow/order_check.py elec/out/brain_board [--builds N]`.
  Needs: `<stem>.net` + `<stem>.board.json` (qty_per_instrument), the project's elec/fab.py (codes via fab_package.code_for),
  and NETWORK access to JLC's parts API (shoppingCart/smtGood/selectSmtComponentList). Writes `<stem>.order.json`.
  quality.py `_ev_order` treats a snapshot older than ORDER_MAX_AGE_DAYS = 7 (quality.py:3770) as no answer, so
  M12 / M30 / M42's automatic halves can only be answered within 7 days of ordering -- by design it is an
  order-day step. The person's residual (quality.py `_ev_m12`) is ROTATION-CHECK.txt's "not corrected" list from
  fab_package, which needs a package (none exists, see M37).
- Dry run today (2026-11-29, read-only: order_check.lookup() on every code, no file written outside scratch,
  build_work/stock.json): 156 BOM groups, 152 coded rows / 143 distinct codes, all four uncoded groups are copper-only
  (NetTie NT*, TestPoint TP1-6/TP207, SolderJumper JP201). No code missing from the catalogue.
  Two rows FAIL `_ev_m12`'s token test (value tokens must be in the catalogue model):
  (a) U220 "LM5122PWPR" -> C77241, catalogue model LM5122MHX/NOPB. Same 20-pin HTSSOP PWP (LM5122MHX/NOPB datasheet,
      LCSC C77241, PDF p.47 orderable table: "LM5122MHX/NOPB ACTIVE HTSSOP PWP 20"). "LM5122PWPR" is not a TI
      orderable, and the near name LM5122ZPWPR is the 24-pin PWP (same table p.47) -- a misread order buys the wrong
      pin count. Change the value to LM5122MHX/NOPB (fab.py key and brain IC_PINOUTS key with it).
  (b) C313/C314 "330uF/50V" -> C53120968 = jieerrui MA50V330M10X12 (10 x 12.5 mm; datasheet LCSC C53120968 p.2-3).
      The CP_Elec footprint is not in fab_package.GENERIC, so the value is token-checked and fails. Either name the
      part (value MA50V330M10X12) or accept the row as generic. Also: the footprint is CP_Elec_10x10.5 but the part
      is 12.5 mm tall -- the CAD height/fit owner (M11) should use 12.5.
- Stock vs 5 builds (order_check default; need = refs x 5): all rows in stock. Thin: AP33772SDKZ-13 C50341643 21 in
  stock for 10 needed (U13/U14) -- 10 builds would take 20 of 21; SN74LVC1G17DBVR C7836 79 (need 5).
- Board name and revision in silk: the routed fold20_a_s1 board carries NO gr_text at all (grep of
  output_board.kicad_pcb and .pg.kicad_pcb: 0 gr_text). The labeller (kicad_silk) must run on the ordered route
  and print name + REV; check then.
- Order-form settings: board.json order_options carries only via_covering = POFV (REQUIRED). ORDER_EVERY_BOARD's
  generic text tells the orderer "via 0.3 mm / (0.4/0.45 mm)" and "PCBA Type should read Economic" -- see M30 for why
  the brain board needs its own tier line, and add layer count 6 / 1.6 mm / outer 1 oz to order_options so ORDER.txt
  states the stack-up for THIS board.
CHECKED: cadkit/pcbflow/order_check.py (whole); quality.py 3765-3975 (_order, _manifest, _ev_m12/_m30/_m37/_m42);
fab_package.py code_for/_parts/GENERIC/ORDER.txt writer (150-320, 575-640); agent/bronner-brain elec/fab.py
(LCSC, PASSIVES, ORDER_EVERY_BOARD 427-452, PART_NOTES); live JLC lookup of all 152 coded rows (build_work/stock.json);
datasheet.py C77241 (p.47, p.49), C53120968 (p.2-3); fold20_a_s1 board.json order_options; grep gr_text on the routed board.


### M13 -- Switching regulators are laid out as the datasheet draws them
VERDICT: FINDING (route-dependent: every copper fact below is fold20_a_s1's router-made copper; cell placements are fixed, so re-check on the ordered board)
SIGNATURE: (none)
FINDINGS:
Method: pcbnew (KiCad 10, read-only) on fold20_a_s1/output_board.kicad_pcb: pad-to-pad bounding-box gaps, F.Cu-only copper islands per net (tracks + pads + zones; F.Cu has NO GND pour -- GND zones are In1/In4/B.Cu only), vias within 2 mm, FB/COMP net lengths per layer. A28 reports all four hot_loops "ok" (land distance only); it does not see that the loops' GND side closes through vias.
1. U5 LMR33640 vs ZHCSKF5C 11.1 items 1-4 + fig 11-2 (p.31/33). OK: C3 0.81/0.81 mm from VIN 2 / PGND 1, VIN side one F.Cu island; C4 BOOT 0.81/0.81, BOOT 1.5 mm F.Cu, no via; C63 0.81 from VCC 6; SW 6.3 mm F.Cu, 0 vias, 16.3 mm2 with pads (A27 4.1 mm). WRONG: (a) the INPUT HOT LOOP HAS VIAS: C3.2 sits on a 0.4 mm2 F.Cu island with one via, U5.1 on a 1.0 mm2 island with one via, the exposed pad on its own 14.5 mm2 island with one via -- the loop closes C3 -> via -> In1 -> via -> PGND; C18 the same. (b) FB divider R11/R12 5.7 mm from FB (pin 5), TI: "as close as possible to the FB pin"; FB runs 7.1 mm F.Cu + 3.8 mm In2 with 2 vias, its track ends inside L1's footprint box (under/along the inductor) and 1.4 mm (centre) from SW copper -- item 4 says away from the SW node. (c) C63's GND pad 6.8 mm from PGND via its own via (item 2: short to VCC AND GND). Cause: the split board's U5 was the RNX in buck_cell.py, which DECLARES its GND copper and via set; the merged U5 is the DDA and has no cell copper. Change: give U5 a cell (buck_cell-style declared F.Cu GND joining C3/C18/C63 ground pads to pin 1 and the EP, vias outboard of the caps), R11/R12 at pin 5 on the side away from L1.
2. U205 TPS552892 vs ZHCSRE2A 8.4.1 items 1-9 + fig 8-13 (p.29-30). OK: C218 (VIN HF) 1.16/1.12 mm across VIN 7 / PGND 9, C230 (VOUT HF) 0.56/1.63 mm across VOUT 11 / PGND 9, both on the PGND bar's F.Cu island, no via in either loop (item 1); BOOT C220 0.61/1.93, C323 1.03/1.07 (item 5); SW5_1 9.6 mm / SW5_2 5.2 mm F.Cu, 0 vias, 17/15 mm2 (item 3, A27 3.9 mm); FB divider R210 1.7 / R211 4.1 mm from FB 14, FB5 F.Cu only, >= 3 mm from both SW nets, not under L202. WRONG: (a) item 2 "multiple GND vias near PGND": the PGND bar's island (4.7 mm2) has ONE via; the next GND vias are 3.2-3.7 mm off on other islands. (b) item 8: compensation R314/C324/C325 sit 12-19 mm from COMP (pin 15); COMP5 runs 20 mm over F.Cu/In2/In3 with 3 vias. (c) items 6/7: C219's GND pad has one via (3-4 asked), AGND 17 is its own 0.4 mm2 island -- PGND and AGND meet only in the planes, not at C219's terminal. Change: comp network into tps552892_cell.py beside pin 15; a via array on the PGND bar (POFV via-in-pad is already ordered).
3. U220 LM5122 + Q208/Q209 vs SNVS954H 10.1 + fig 49 (p.44). OK: VCC C298 0.67/0.67 mm, BST C299 0.73/0.76, VIN filter C297 1.77, CS filter C304 0.58/0.58 ("as physically close as possible"); FB R305 1.7 / R304 2.9 mm, BST_FB >= 6.2 mm from BST_SW and not under L204; BST_SW F.Cu only, 0 vias, 140 mm2 including both FET drain tab and L204's pad. WRONG: (a) primary loop (output caps across the two FETs): C315 1.21 mm from Q209 drain but 3.87 mm from Q208 source; of the 2220s only C309 (1.68 mm) and C306 (2.42) are near, C305/C307/C308 are 9-22 mm off; and the GND side again closes through vias -- C315/C306/C309 ground pads each on their own island with one via, and **Q208's three source pads share a 2.0 mm2 island with ONE 0.3 mm via**, carrying the boost's switched input current (6.54 A RMS, power_paths BST_LMID). (b) HO/LO: A29 FAIL -- BST_HO 14 mm with 2 vias via In2 (cell asks F.Cu, side by side with SW), BST_LO 8 mm with 2 vias. Change: declare F.Cu GND copper in lm5122_cell.py from Q208's sources to C315/C306/C309 grounds with a via array; HO/LO on F.Cu as the cell docstring says. (The single-via source also belongs to M3.)
4. A30 reports BST_CSP_K/BST_CSN_K "a rail has no tracks (open?)" and A1 has hard opens on V5_PRE and +5V_CM5: this route is incomplete, so nothing here can be signed on it.
CHECKED: build_work/probe_m13.py, probe_m13b.py, probe_isl.py (pcbnew on fold20_a_s1, read-only); quality.json A27/A28/A29/A30/A1; LMR33640DDDAR ZHCSKF5C PDF p.31, p.33 (fig 11-2); TPS552892RYQR ZHCSRE2A PDF p.29 (8.4.1), p.30 (fig 8-13); LM5122 SNVS954H PDF p.44 (10.1, fig 49); elec/buck_cell.py (declared GND copper for the RNX), elec/tps552892_cell.py, elec/lm5122_cell.py docstrings; brain_board.py comment "the merged U5 is the DDA HSOIC-8".


### M25 -- Thermal pads carry the heat they must
VERDICT: FINDING
SIGNATURE: (none)
FINDINGS:
Measured on fold20_a_s1 (pcbnew, read-only): pad net, vias inside the pad, F.Cu island area, paste apertures. All zones are thermal-relief (0.5 gap / 0.5 spoke); GND has no F.Cu pour, so ground EPs reach the planes only through their own vias. Losses are estimates where marked; ambient 45 C, as the sibling boards.
1. U5 LMR33640 (worst): EP pad 9 on GND as the sheet says (ZHCSKF5C 11.1 item 6), but ONE 0.3/0.6 via in a 2.95x4.9 pad, and the pad is its own 14.5 mm2 F.Cu island (no ground copper round it). Item 8 asks an ARRAY of heat-sinking vias to the planes; fig 9-3 (p.25) gives 20-44 C/W on 4 layers WITH that, so this board is worse than its worst point. Paste: one aperture, 8.06 of 14.46 mm2 (56 %), not a windowpane. Loss (no 1 MHz curve in the sheet, scaled from 400 kHz: UNVERIFIED): ~1.3 W at 2 A, ~3 W at the 4 A rating, 20 V -> 5 V. At 44 C/W: 2 A -> 102 C; 4 A -> ~177 C, over the 125 C TI sets (p.24). The V5_PRE limits behind U5 add to 5.0 A (U15 1.8, U36 1.2, U206/U211 0.57 each, R98 0.6, U42 0.3). Change: 3x4 (or as many as fit) 0.3 mm filled vias in the EP + F.Cu GND copper round U5 (the cell of M13); and M33 must state V5_PRE's real worst case.
2. U205 TPS552892 (RYQ, no exposed pad): heat leaves by the VIN/VOUT/PGND bars (8.4.1 items 2 and 9). Loss ~1.0 W at 3.85 A (Rds 14/22 mohm buck side + 11 mohm boost HS, ZHCSRE2A p.7; switching estimated) x 27.5 (EVM) - 43.4 (JEDEC) C/W (p.6) = 73-88 C: fine IF the bars have vias; on this route the PGND bar has one (M13). Re-check on the ordered board.
3. U220 LM5122: EP 21 on GND ("must be soldered", SNVS954H p.6), 2 vias, 14.4 mm2 island, paste 4 windows 76 %. Loss <= 0.3 W (VCC LDO at 20 V; Qg not read: UNVERIFIED) x 36 C/W (p.7) = +11 C. OK.
4. Q208 / Q209 NCEP4090GU (Rds 2.75 mohm max at 10 V, RthJC 1.47, p.2): Q208 drain tab in BST_SW's 140 mm2 F.Cu pour, solid (81/84 points filled 0.25 mm outside the pad), no vias by design (switch node); ~0.4 W (0.11 conduction at 6.54 A, D 0.625, 4.1 mohm hot + ~0.3 switching, estimate) -> ~+30 C. Q209 tab on +24V, 22.5 mm2 island, 3 vias, ~0.15 W. Paste 8 windows 52 %. OK -- but Q208's SOURCE leaves through one 0.3 mm via (M13 / M3).
5. U15 TPS2553DBV: R86 15k sets 1.61-1.80 A; SLVS841 p.4 rates continuous IOUT 1.2 A at TJ <= 125 C, 1.5 A only at TJ <= 105 C. At 1.8 A x 135 mohm (max, p.4) = 0.44 W x 160 C/W (high-K DBV, p.3) = +70 C -> 115 C: outside the 1.5 A row. Decide: limit to <= 1.5 A (RILIM up), or measure the optical board and record why 1.8 A is never continuous. (output_panel signed the same U15 at 1.5 A / 0.3 W.)
6. U21 AP2114H SOT-223: tab = VOUT (+3V3D, pin 2), as the generator says; tab island 4.8 mm2 with 1 via, no +3V3D pour. theta-JA 128 C/W (no heatsink, p.7). Input 5.17 V - R98 1.2 R drop: 0.3 A -> 0.45 W -> 103 C; at R98's declared 0.6 A -> 0.69 W -> 133 C, over 125. Change: +3V3D copper on the tab (a pour, vias to an inner +3V3D area) and record the +3V3D worst draw (A26 lists +3V3D U1 as "declared, unmeasured").
7. OK without change: U221 TPS259470 (RPW, no EP): 4 A x 45 mohm max = 0.72 W x 41.7-74.5 C/W (SLVSFC9 p.7-8) = 75-99 C. U36 1.2 A -> 0.07 W. U206/U211/U212 0.57 A -> 0.04 W. Q202 SQD50P06-15L: 6.5 A^2 x 15.5 mohm x 1.5 hot = 0.98 W x 50 C/W (Vishay p.1, 1 in2) = 94 C (Tj 175), tab in a 99 mm2 VIN_SW island with 5 vias. Q4-Q8 at 3.25 A: 43 mW. U31 LP2985 ~0.17 W, U6 AP2112K ~0.1 W. U13/U14 (AP33772S) and U37 (CH334P): EP on GND, 1 via each, paste windowpane 65-66 %, milliwatts (A8).
CHECKED: build_work/probe_m25.py, probe_m25b.py, probe_m25c.py, probe_isl.py (pcbnew, fold20_a_s1 read-only); quality.json A8/A21/A14; LMR33640 ZHCSKF5C PDF p.6, p.24-25, p.31; TPS552892 ZHCSRE2A PDF p.6-7, p.29; LM5122 SNVS954H PDF p.6-7, p.44; NCEP4090GU (C502976) PDF p.1-2; TPS2553DBVR (C55266) PDF p.3-4; AP2114H (C150716) PDF p.7; TPS259470ARPWR (C3662799) PDF p.7-8; SQD50P06-15L (C3281500) PDF p.1; brain_board.py _AMPS_AUDIT; output_panel.py / motor_ctrl.py M25.


### M29 -- The board is buildable by THIS fab
VERDICT: FINDING (measured numbers are inside JLC's multilayer limits; the fab table A12 used is not the 6-layer
service's own read, and four small parts have one pad in a solid pour)
SIGNATURE: (draft once fixed) "Measured fold20_a_s1 under pcbnew: 6 Cu, 1.6 mm, 167.83 x 100.1 mm (edge lines
included; outline_poly 100.0). Narrowest track 0.129 mm (8273), DRC rule min_track 0.127 / min_clearance 0.127,
0 clearance violations in finish.drc.json (424 = silk 409, dangling 15). Vias: 1240, all through (type 4, no
blind/buried/micro), smallest 0.6/0.3 (1212), ring >= 0.150; PTH ring >= 0.175; NPTH >= 0.65; hole-hole 0.25;
against A12's JLC table (track_ml 0.09, via 0.15 min / 0.30 std, via ring 0.05, PTH ring 0.15, NPTH 0.50).
Via-in-pad: 115 vias in 75 parts' lands (A12: 112 in pasted lands, all filled+capped under quality.fab
via_in_pad) -- ORDERED POFV (order_options via_covering), JLC free on 6+ layers per brain_board.py 2906-2914.
JLC capability page re-read <date> for the 6-layer service: <numbers>." 
FINDINGS:
- A12's table (quality.py FAB, line 1190) is "JLCPCB standard 1 oz (capabilities page, read 2026-10-04)": one
  table for 1-2 layer and "multilayer", 56 days old today, read before this board went 6-layer (2026-11-23). It has
  no inner-layer (0.5 oz on JLC's default 6-layer stack-up) line and no POFV/via-in-pad line. The rule asks it be
  re-read "for the service actually being ordered: layer count, copper weight, finish". Re-read JLC's capability page
  for 6-layer (inner copper weight, min track/space on inner 0.5 oz, POFV via sizes and whether 0.3 mm drill is POFV's
  minimum, impedance stack-up if the USB pairs are to be controlled) and record it in quality.fab or the FAB table.
  UNVERIFIED here: no web fetch done; the JLC 6-layer numbers were not read in this review.
- The power copper sizing assumes 1 oz outer and "0.5 oz inner layers" (brain_board.py 93-96 net_layers keeps
  power off the inners) -- consistent only if the order form's stack-up is 1 oz outer / 0.5 oz inner; state it in
  order_options (see M12).
- Tombstone risk (rule's last sentence): of 268 two-pad 0201/0402/0603 parts, 4 have exactly one pad inside a pour
  of its own net while the other is on a track; every zone is FULL (solid) pad connection (pad_connection=2,
  spoke 0.5 unused): C94 100nF/50V 0402 (PA_VBUS_J / PA_GND_J), C95 (PB_VBUS_J / PB_GND_J), C118 100nF 0402
  (V5_PRE / GND), C299 100nF/50V 0402 (BST_BST / BST_SW -- BST_SW is the boost switch node pour). Either set those
  pads to thermal relief (zone connection override on the pour side) or record that JLC DFM review is the check.
  Route-dependent: re-measure on the ordered board.
- Route-dependent caveat: fold20_a_s1 is incomplete (20 unconnected items in finish.drc.json; A1 hard opens on
  V5_PRE and +5V_CM5), so the min track / via counts above can change on the ordered route.
CHECKED: build_work/fabmeas.py under KiCad 10 python (LoadBoard read-only) -> build_work/fabmeas.json;
fold20_a_s1 quality.json A12/A14 rows; finish.drc.json violation types; output_board.kicad_pro design rules;
quality.py 1184-1205 (FAB table); brain_board.py 2361-2369, 2905-2914; memory six-layer-price (2026-11-23 quote).


### M30 -- The assembly order has no surprises
VERDICT: FINDING (tier not declared, an ORDER.txt line contradicts the board, large extended count; order page is order-day)
SIGNATURE: (draft) "All 471 parts on F (0 flipped, pcbnew); green mask (no order_options mask) -> fab_package's
tier test gives Economic unless a 'Standard only' part appears on the page. THT: J1, J2 (USB-C shell legs),
J5 NMJ6HCD2, J7, J8 MX15EDGRC, J205 PZ1.27-2x8P (THT), U30 B0509S-1WR3 -- hand-solder fee lines. 152 coded rows
(fab_package refuses an uncoded one; every row coded on agent/bronner-brain's fab.py), 108 Extended / 44 Basic
(JLC 2026-11-29). 167.8 x 100.0 mm, inside assembly size limits. Order page: <date>, every row selected, none qty
0, no carried-over option, <tier> quoted."
FINDINGS:
- quality.assembly_tier is not set for brain_board (fold20_a_s1 board.json quality has no assembly_tier), so
  `_ev_m30` cannot compare the tier the board needs against the one it was costed at. Set it.
- Economic PCBA on a 6-layer board, POFV vias, and 7 THT parts was never quoted for this board (the 2026-11-23 quote
  was bare PCB: memory six-layer-price, "Fab only; assembly is unchanged"). Whether JLC Economic accepts 6 layers is
  UNVERIFIED here. Price the assembly on the order page once and record the tier.
- ORDER_EVERY_BOARD (branch fab.py 427-452) writes into every ORDER.txt "via 0.3 mm / (0.4/0.45 mm)" and "PCBA Type
  should read Economic ... set it back". For this board the via line is fine only if the POFV line above it wins;
  give brain_board its own order_options lines (tier, POFV, 6 layers / 1.6 mm / 1 oz out 0.5 oz in) so the generic
  text cannot be read as overriding them.
- 108 Extended part lines (of 152; build_work/stock.json) -- at the ~3.09 USD a type seen on motor_ctrl's quote
  (docs/jlcpcb-order-walk.md line 109) that is ~330 USD per order in extended fees alone. Know it before ordering;
  collapsing duplicates (A11's 2k67/2k74 spelling FAIL) and moving passives to Basic codes cuts it.
- PART_NOTES carries C578716 (U10 AD8402) "NEVER accept 'do not place'" -- applies here too (same code on U10).
- Order-day-only: every row ticked, none qty 0, ROTATION-CHECK.txt "not corrected" list in the preview (needs a
  package -- none exists, M37), THT parts sitting on their holes in the preview.
CHECKED: fabmeas.json (flipped_parts [], tht_parts); stock.json library counts; quality.py _ev_m30; fab_package.py
ORDER.txt writer; branch fab.py ORDER_EVERY_BOARD/PART_NOTES; docs/jlcpcb-order-walk.md 20-110; fold20_a_s1
board.json (quality keys, order_options).


### M31 -- Markings survive assembly
VERDICT: FINDING (the routed board fold20_a_s1 carries NO board-level silk at all; the labeller has not been run on it, and the notes do not name the two LEDs)

SIGNATURE: none yet. Draft for when the labelled, ordered board is in hand:
"kicad_silk on the ordered board: 'BRAIN BOARD r1' on the front; TP1-TP6 / TP207 by net (SWD, NRST, BOOT0, nRPIBOOT); JP201 by value (THROW); D18 'LOW PWR', D218 'ACT' (silk_labels); J1/J2/J5/J7/J8 way words or pinout on the plug side, J4 pinout block (silk_pinout), J240/J205 way-1 and last-way numbers; J201/J202 exempt (DF40, CM5 seats one way on its four M2.5 holes). Text 1.0 mm / 0.15 stroke = JLC minimum (A12); polarity marks are the KiCad footprints', outside the bodies, 100 % clear of every mask opening (probe below); A17 0 FAIL; A18 <n> clipped, none a label a person reads."

FINDINGS:
1. No name, revision or label on the routed board. pcbnew on fold20_a_s1: the board has 0 PCB_TEXT on F/B.SilkS (its drawings are 14 Edge.Cuts shapes only), title block empty; every one of the 463 silk texts is a footprint reference (1.0 mm / 0.15 mm). So: no "BRAIN BOARD r1", no TP net names (TP1-TP6 read only "TPn"), no LED meaning, no way words. The finish summary in run.log ("finish: 20 unconnected ...") shows the run stopped with the route incomplete, and kicad_silk (finish.py:893-908, "THE SILKSCREEN GOES ON THE BOARD THAT WON") has not labelled it. Route-dependent: everything below must be re-checked on the board that is ordered, after silk.py + silkfit.
2. The LEDs will not say what they are for even when the labeller runs: kicad_silk names TP* by net and JP* by value, and anything else only through `silk_labels` -- brain_board BOARD_NOTES has `silk_pinout: ["J4"]` and no `silk_labels`. D18 (red, "low power -- use a larger charger") and D218 (green, CM5 activity) need words. Change: add `"silk_labels": {"D18": "LOW PWR", "D218": "ACT"}` (and a name for K1 / JP201 if wanted; JP201 gets its value THROW). D218 at (132.5, 67.6) sits 2.5 mm outside the CM5 module's footprint (x 135-175, y 51-106 from the four M2.5 holes), so a label there is visible with the CM5 fitted; D18 at (93.1, 110.5) is clear of any module.
3. A17 on this board (quality.json): J4 20 ways, J205 16 ways, J240 30 ways and J8 2 ways have no names and no pinout block (soft FAILs), and J8 has nothing marking way 1 (hard FAIL). J4 is listed in silk_pinout so the labeller should cure it; J8 (MX15EDGRC 2-way pickup terminal) and J240 / J205 must be confirmed by A17 after the labeller runs -- J240's pinout is rotation-safe (harness.CONN_RIBBON), but the open_items line for J4/J240 asks to "keep the pin-1 silk".
4. A12 soft FAIL: thinnest silk LINE 0.120 mm (1341 places, e.g. C1) under JLC's 0.15 mm -- these are KiCad library outlines, including every diode cathode bar and LED mark. JLC prints 0.12 lines in practice faintly or not at all; for the polarity marks specifically this matters. Decide: accept with the reason (fab DFM shows it) or have the labeller/finish widen F/B.SilkS footprint lines to 0.15.
5. A18 hard FAIL: 290 of 1806 silk objects clipped by mask or outline (worst: C19's designator 3.12 mm2 past the outline at (69.1, 51.2)). My probe of the polarity marks alone: for all 30 D* and C313/C314, 100 % of each footprint's silk line points lie clear of every pad (+0.05 mask, +0.075 half line) within 12 mm -- so no cathode/+ mark is lost to the mask; the clipped objects are designators.
What already holds: text height 1.0 mm and stroke 0.15 mm, 463 texts, = JLC minimum (A12 ok); every polarised part on F (no back-side marks to mirror); polarity marks are the footprints' own, outside the bodies.

CHECKED: pcbnew (KiCad 10 python, wx.DisableAsserts, LoadBoard read-only) on scratchpad/mV/fold20_a_s1/output_board.kicad_pcb: board drawings by type/layer, title block, every silk text's height/stroke, footprint ref/layer/position for D18/D218/TP*/J*/JP201/K1, CM5 hole positions (138.5/171.5, 54.5/102.5), per-part silk-vs-mask probe (build_work/silk3.py); output_board.quality.json A12/A17/A18 rows; fold20_a_s1/run.log line 168; cadkit/kicad_silk.py docstring (what it labels: name+rev, TP by net, JP by value, silk_labels, way words, silk_pinout); cadkit/pcbflow/finish.py:893-908; elec/brain_board.py BOARD_NOTES (silk_pinout only; no silk_labels/silk_short/silk_rev); elec/cm5_mech.py:34-41 (module 40 x 55); sibling M31s optical.py:4472, motor_ctrl.py:2124.


### M32 -- Connectors are the series the harness uses, and rated for it
VERDICT: FINDING
SIGNATURE: (none)
FINDINGS:
1. Pin order matches the shared constants (checked): J240 ways 1-30 = harness.CONN_RIBBON exactly (+24V_RIB 14-17, +24V_LED 9/11/20/22, +5V_BUSB_PED 8, +5V_BUSB_LEV 23, GND 6/7/10/12/13/18/19/21/24/25, SCK 5, SDT 28, SCK_FOOT 26, SDT_FOOT 27, buses 1-4/29-30), rotation-safe by assertion; J205 = harness.UI_RIBBON 1-16 (way 8 GND, 10 +3V3_UI, 15/16 PWR_SW_UP/DN). Every connector carrying single-ended signals has a ground (J4 7 GND, J205 way 8, J240 12, J8 AGND, J5 sleeve).
2. Contact ratings not read off a maker's sheet: J4 HX PZ1.27-2x10P TP (C41376042) -- its drawing has no current rating (datasheet tool: no match for Current/Rated); +5V_OPT is 1.8 A over ways 1-2, 0.9 A a contact. J240 JXTCONN A127M05 (C41427104) -- no PDF on LCSC; the "1 A per contact" in the description and harness's "derated to 0.8 A" have no cited source; +24V_LED 3 A fuse / 4 = 0.75 A, +24V_RIB 2 A hold / 4 = 0.5 A (1 A a way at F204's 4 A trip). The ribbon's wire gauge (30 AWG per F204's description) is not stated in harness.py. UNVERIFIED until a drawing with a rating is found (maker's site).
3. J4 is unshrouded, unkeyed and NOT rotation-safe: turned 180, way n lands on 21-n, so +5V_OPT (1, 2) meets way 20 GND and way 19 I2C2_SCL. U15's 1.8 A limit survives the short; SCL takes 5 V. M1 territory, but this rule's "housing pin 1 where pad 1 is" relies on silk alone here, and A17 FAILs J4 (no way names, no pinout block). Change: a rotation-safe J4 pinout (as J240) or a polarised 1.27 housing.
4. Left for the person on order day: pad 1 against each maker's drawing from the mating face, and the 1:1 print offered to the real J4/J205/J240/J8/J1/J2/J7 parts -- not done.
CHECKED: harness.py 66-80 (UI_RIBBON), 200-242 (CONN_RIBBON, ribbon_ways, asserts); bom.tsv pad=net for J1 J2 J4 J5 J7 J8 J201 J202 J205 J240; quality.json A17/A32/A26; tools/datasheet.py C41376042 (1 page, no rating), C41427104 (no PDF); open_items J4/J240 entry.


### M37 -- The files sent are the board that was checked
VERDICT: FINDING (not yet answerable -- no package exists, and the routed board is not finished)
SIGNATURE: (signs itself) the process that guarantees it is fab_package's manifest fab/brain_board.fab.json:
kicad-cli refill + DRC on a copy, gerbers and drill from that copy, drill hits = vias + THT pads, gerbonara
independent read of every copper layer and the outline, ORDER.txt stack-up, and board_sha256 = sha256 of the
.kicad_pcb that quality.py reads (quality.py `_manifest`/`_ev_m37`); any flag false is a FAIL, a hash mismatch
says "package this one again".
FINDINGS:
- No package for brain_board: elec/out/fab holds only can_tee/ (2026-09-30); fold20_a_s1 has a .pg_gerb folder
  (power-gate scratch gerbers), not a fab package. quality.json M37: "package the board (fab_package)".
- fold20_a_s1 is not orderable as is (20 unconnected in finish.drc.json; A1 hard opens V5_PRE L1.2>U15.1/U42.1,
  +5V_CM5 U221.6>J201.79/81/83/85; A3 hard pair FAILs). The package must be built from the final route, then
  quality re-run on that same file so the sha matches.
- `stackup_stated` is true merely if ORDER.txt exists (fab_package.py:637); brain_board's ORDER.txt states only POFV
  today. Add 6 layers / thickness / copper weights to order_options so "stack-up stated" is literally true.
CHECKED: quality.py 3784-3815; fab_package.py 575-640, 772-812; ls elec/out/fab; fold20_a_s1 directory listing and
quality.json M37 text.


### M38 -- Nothing is stressed, and everything can be reached
VERDICT: FINDING
SIGNATURE: (none)
FINDINGS:
1. Large ceramics perpendicular to an edge that is held: the bottom edge sits in a floor groove and the top runs under the deck (~2305). Within 8 mm of an edge and PERPENDICULAR to it: C201 22uF/50V 2220 7.0 mm from the bottom edge; C64 22uF/16V 0805 4.2 mm and C5 7.9 mm (bottom); C29 10uF 0805 2.5 mm, C21 4.6, C25 6.2, C27 6.5 (top). Parallel (fine): C6, C20, C17, C308. No screw near any ceramic (the only screws are the CM5's four M2.5, keepout 5.0). Change: turn C201, C64, C29 parallel to their edge, or record that the groove and deck never bend the board.
2. Indicators: D18 (red, "low power -- use a larger charger", the warning "that does not need the screen") and D218 (CM5 activity) are on the component face of a board inside the closed instrument; nothing records where a player sees them (no light pipe, no panel window). Record it or move the warning to the UI board.
3. Reach: TP6 fails A33 (R65 0.69 mm); TP1-TP6 are not one probe site (M9). Plug room for J4/J205/J240 (vertical IDC) and J8 (MX15 plug, 10.6 mm stroke) is the CAD gate's (M11 item 2).
4. Mounting holes: the CM5's four are NPTH with copper kept out on both faces -- isolated deliberately (cm5_mech cutouts); the board's own M4 is not placed (M11).
CHECKED: pcbnew build_work/edgecaps.py (0805+ ceramics, distance/orientation to the outline), tps.py, cm5.py; bronner brain_board.py ~1401-1406 (D18), ~2285-2310; quality.json A33.


### M40 -- The design record says what must not change
VERDICT: FINDING
SIGNATURE: (none)
FINDINGS:
1. Values: every value seen is buyable and fab.py codes them. A11 FAILs '2k67' (R305) beside '2k74' (R43) as "one part, one spelling", but they are two deliberate E96 values with different codes: R305 2k67 1% (C82298) sets the boost's 24.0 V (brain.py ~540: 1.2 x (1 + 50.725/2.67)), R43 2k74 1% (C33360) sets U36's ILIM 1.03/1.22/1.39 A (~719-738). Waive A11 with those two reasons.
2. No part carries "do not substitute". The generator explains the critical choices in comments (SMBJ22A not SMF24A for 29.1 V at a live plug ~1066; PTCFW-H22A-005 48 V receptacle ~925; TPD1E10B06 5.5 V standoff ~1927; C37 C0G ~coupling; R70/R75 5 mR "the AP33772S's OCP is scaled for"; R313 13 mR 1 %; F204 2920L200/60 and F203 JFC1206-1300FS; PESD2USB5UX 0.47 pF deep snapback; LM74700-Q1; U36 TPS259470A for OUT rated to 26 V; Q202 60 V), but the rule asks for the parameter AND "do not substitute" where the part is defined, so a fab's proposed substitution is refused on sight. Change: add "DO NOT SUBSTITUTE: <parameter>" to those descriptions.
3. Live tabs / heatsinks: Q202's tab is named live ("the tab is the switched VIN, electrically live"); no part needs a heatsink per the M25 sections. U13/U14 AP33772SDKZ-13 ordered as the -FA02 code (C50341643) with the reason recorded (open_items: VSEL/GPIO only on FA02, unused) -- fine.
CHECKED: fab.py 46, 70, 171, 221, 231, 258-260, 347, 400; bronner brain_board.py and brain.py greps for "substitut" (0 hits), critical-part comments as cited; quality.json A11.


### M42 -- Every part can be bought, and bought again
VERDICT: FINDING
SIGNATURE: (not signable)
FINDINGS:
- U10 AD8402ARZ10 (C578716): LAST TIME BUY -- part_alternates.py (branch) "LAST TIME BUY (analog.com product page;
  Octopart EOL, 2026-11-10); alternate: none ... A design decision before the next order, not a waiver". 2394 in
  JLC stock today. Needs the decision: buy a lifetime quantity, or redesign (the table rules out MCP42010 / AD5262
  as pin-compatible).
- FL3/FL4 ACM2012-900-2P-T002: TDK marks 'not recommended for new design' (open_items, 20220113); ordered as
  CND-tek T-CND C55213549 (23,420 stock) -- a second maker's same-name part, so the TDK original is NRND and the
  bought one is a clone with no published lifecycle. No ALTERNATES entry.
- AP33772SDKZ-13 (U13/U14) C50341643: 21 in stock (need 10 for 5 builds, 20 for 10); Diodes single source; the
  listing is the -FA02 variant (open_items: VSEL/GPIO only on FA02, unused here). Highest supply risk on the board.
- Low stock (< 1000, 2026-11-29): SN74LVC1G17DBVR C7836 79; BZT52C10T-7 C248313 146; APS1513M100F C49261410 183 (L204,
  COILANK, single maker); PZ1.27-2x8P ZZ C22438123 210 (J205); NMJ6HCD2 C368502 313 (J5, Neutrik); 649k 0.1 % 0603
  C5266147 365 (R239; fab.py notes Yageo's had 6); A127M05-0B30P51-H10A40 C41427104 875 (J240).
- quality.alternates is EMPTY on this board: brain_board.py never calls part_alternates.stamp(notes) (every other
  board does: can_tee 485, fret_led 1513, lever_sensor 1161, motor_ctrl 2463, optical 4951 on the branch). So M42's
  residual can never close. Add the stamp call.
- Even stamped, 43 of 72 parts chosen by number have NO entry in ALTERNATES (build_work: coderows.json vs branch
  part_alternates.py): 330uF/50V MA50V330M10X12, 744273501, A127M05-0B30P51-H10A40, ACM2012-900-2P-T002,
  AP33772SDKZ-13, APS1513M100F, B0509S-1WR3, BAT54WS, BZT52C12T-7, CH334P, DF40C-100DS-0.4V(51), FXL0630-4R7-M,
  ISO7710FDR, ISO7740DBQR, ISO7741DBQR, KT-0603G, KT-0603R, LM5122PWPR, LM74700QDBVRQ1, LMR33640DDDAR,
  LP2985-50DBVR, MX15EDGRC-3.5-02P, NCEP4090GU, NCP15XH103F03RC, PESD2USB5UX, PTCFW-H22A-005, PZ1.27-2x10P TP,
  PZ1.27-2x8P ZZ, SMBJ22A, SMCJ26A, SMF6.0A, SN74LVC06APWR, SN74LVC1G139DCTR, SN74LVC1G17DBVR, SN74LVC2G06DBVR,
  SS34, TLV6700DDCR, TPD1E10B06DYARQ1, TPS22918DBVR, TPS259470ARPWR, TPS552892QWRYQRQ1, TUSB321RWBR, X322512MSB4SI.
  Each needs "<lifecycle> (<source>, <date>); alternate: <part> -- <why>" or "alternate: none -- <why>".
  Single-maker parts to name "none" for explicitly: DF40C (Hirose; the CM5 fixes it), TPS552892-Q1, LM5122,
  AP33772S, CH334P, B0509S-1WR3, APS1513M100F.
- Distinct-code count: 143 distinct codes over 152 rows (6 codes on two rows each: C25741, C307331, C15850, C13585,
  C52923, C1779 -- value/footprint spellings that map to one code; fab_package writes one BOM row per code, check the
  merge). A11 already FAILs '2k67' (R305) vs '2k74' (R43) as one part spelled two ways -- collapse.
- No part the fab marks not-buyable: every one of the 152 lookups returned isBuyComponent=1 today.
CHECKED: live JLC lookup (cadkit order_check.lookup, read-only) of all 152 coded rows -> build_work/stock.json;
agent/bronner-brain part_alternates.py ALTERNATES (header + entries); git grep part_alternates.stamp on the branch;
fold20_a_s1 board.json quality (no 'alternates'); brain_board.py open_items 2401-2415; quality.py _ev_m42.

