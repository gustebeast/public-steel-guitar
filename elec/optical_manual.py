"""The optical board's manual review (cadkit PCB_QUALITY.md, the M rules): each entry is the
evidence, not a tick. optical_board.py puts this into quality["manual"].

Written 2026-12-02 against the generator; the layout and order-day entries (ROUTED below) were
added 2026-12-03 from run ob185 (0 unconnected, 0 violations, quality 0 FAIL) and a walk of the fab's
order page with that run's package, up to the quote, nothing saved to the cart.
Datasheet figures were read with tools/datasheet.py (LCSC code -> the fab's own PDF), page given."""

MANUAL = {
    "M1": "one joint: J4, a straight 20-way 1.27 mm IDC ribbon to the brain board's J4, wire n = way n. "
          "Both ends are built from the one constant harness.OPT_RIBBON (this file's J4 loop; "
          "brain_board.py _j4_net), so way for way: 1, 2 +5 V; 3, 5, 7, 10, 13, 15, 17, 20 GND; 4 SAI_SCK; "
          "6 SAI_FS; 8, 9, 11, 12, 14 SAI_SD1-5; 16 OPT_EMIT; 18 I2C2_SDA; 19 I2C2_SCL. The header is "
          "an unshrouded pin header (a shrouded one is 5.7 mm tall and the trench has 2.5), so the "
          "ribbon CAN be pressed on turned round, way n onto way 21 - n. THAT IS NOT SURVIVABLE BY "
          "DESIGN ON THIS BOARD: the brain's 5 V lands on this board's ground and its ground ways on "
          "this board's signals, so the converters' input diodes would carry whatever the brain's "
          "switch allows (1.6-1.8 A limit, brain_board.py U15) until it trips. What stands against it: "
          "way 1 marked on both boards, the ribbon's stripe in INSTALL_NOTES, and the brain raising "
          "+5V_OPT only when firmware asks. Accepted for a ribbon fitted once, inside the instrument",
    "M4": "U8 / U9 TPS7A2033 (C2862740 p.5 note 3: 0.47 uF effective minimum, 200 uF maximum, ESR "
          "under 100 mohm): U8 has C5 1 uF at the pin plus 51 uF of converter IOVDD capacitors on the rail, "
          "U9 has C7 1 uF + C8 10 uF at the pin plus 6 uF more; inputs C4 / C6 1 uF and C3 10 uF behind "
          "R64. U4 AP7361C (C507885 p.1: stable with 2.2 uF or more of ceramic; p.10: 1 uF at IN): C9 "
          "10 uF in, three 22 uF / 10 V out -- about 20 uF left at 4.6 V of bias. THE LOAD THAT STEPS is "
          "the emitter row, 0.64 A gated at 48 kHz: 10 us of it takes 6.4 uC, 0.3 V of droop on 20 uF, "
          "the same every cycle (it is part of the waveform the lock-in sees; C0603 note in the "
          "generator). Ratings: A16 checks every capacitor pin by pin (0 FAIL); the rail's three are the "
          "10 V part because the 6.3 V one stood at 82 % of its rating",
    "M5": "voltage is A16's (elec/voltage_check.py: 0 FAIL, 0 SUSPECT, 0 UNVERIFIED; its FAULT lines are "
          "single-fault notes with reasons). Current and heat: ballasts 51R on 0.5 W 1206: 70 mA and "
          "0.25 W at the rail's worst-case maximum with the gate stuck on. Emitters VSMB2000X01: 100 mA "
          "continuous, 160 mW (C5137034 p.1) against 70 mA and about 90 mW. R64 2R2 0603: 0.175 A, 67 mW of "
          "100 mW. Row switch Q1: 0.64 A in 0.24 ohm (C154728 p.2, at the 2.5 V figure, driven from 3.3 V) "
          "= 98 mW of 500 mW. Enable switches AO3400A: 64 mA in 48 mohm. U9: (5.0 - 0.39 - 3.3) x 0.165 A "
          "= 0.22 W; U8 under 0.1 W. U4 IS THE HOT PART: (5 V - rail) x current peaks mid-range -- rail "
          "3.2 V, 0.36 A, 0.65 W with the gate held on (the steady mode), half that when gated. The maker's "
          "150 C/W is for the bare minimum pad (C507885 p.6 note 9): on that figure 0.65 W is +98 C. Here "
          "the tab sits on the ground pour with vias to the plane, so the real figure is lower, but it is "
          "NOT measured: bench item -- hold the steady mode at mid-rail and measure the tab; if it runs "
          "over 100 C firmware keeps steady mode to rails above 4.0 V or below 2.4 V (0.4 W)",
    "M6": "nothing here is over 50 MHz: the fastest line is the converters' bit clock, 12.288 MHz at most "
          "(4 channels x 32 bits x 96 kHz), from the brain through its 33R source resistor (brain R332 / "
          "R333) down the ribbon, each signal wire beside a ground wire. On this board the clocks and data "
          "run over the unbroken In1 ground plane; A15 measures each signal's return for cuts",
    "M7": "U4: V = 0.8 x (1 + 30k / 8k2) + (0.8 - Vdac) x 30k / 27k = 4.62 - 1.11 Vdac, inside the part's "
          "0.8-5.0 V adjustable range (C507885 p.1) and under VIN - dropout at the top (360 mV at 1 A, "
          "3.3 V out, p.1: at 0.64 A and a 4.75 V input the top of the range sags a little, which costs "
          "emitter current, nothing else). ADJ leak 0.5 uA max into 6.4k of divider: 3 mV. EN from the "
          "expander with 100k to ground (VIH 1.0 V, p.5). U8 / U9: fixed 3.3 V, EN tied (U8 to its input, "
          "U9 to the logic rail so analog follows logic). Converters: SBAS993B Figure 165's circuit, "
          "single-ended inputs per Figure 31 (IN-M to ground through the same 1 uF as IN-P), AREG / DREG "
          "10 uF, VREF 1 uF, exposed pad to ground. Amplifiers: transimpedance, 47k with 10 pF (339 kHz), "
          "photodiode at zero bias on MID 0.33 V. MID buffer isolated from its 10 uF by 100R, feedback "
          "taken before the resistor. Bus switch: RESET to VCC (SCPS206 pin table), interrupts unused. "
          "DAC: VDD 3.3 V inside its 2.7-5.5 V (C144198 p.3), output into 27k",
    "M8": "address straps, all tied directly: U3 A0-A2 ground (0x20); U5 A0 ground (0x60); U6 A0 / A1 "
          "ground (0x70), RESET to +3V3D; converters' ADDR1 / ADDR0 to ground or IOVDD by position "
          "(0x4C-0x4F; U14, beside the switch, alone on its second branch). SHDNZ: 10k to +3V3D with 1 uF, "
          "releases 10 ms after the rail (SBAS993B Fig 169). Emitter enables: 10k to ground each. Rail "
          "enable: 100k to ground. Row gate: 100k to ground. I2C2 and both branches: 4k7 to +3V3D. The "
          "expander's ports are high-impedance inputs at reset (C5444301 p.14: the XL9535, unlike the "
          "XL9555, has no pull-up), so every pull-down above holds its line until firmware writes",
    "M9": "no processor on this board. Pads: TP21 V_LED, TP22 MID, TP23 GND, TP24 3V3A, TP25 3V3D. Every "
          "amplifier output is digitised whole and read over the brain's USB, the project's rule for "
          "signals (a pad or USB); a scope tip also lands on each Rf's output land",
    "M10": "decision: no clamp parts. The one connector is the ribbon to the brain board, inside the "
           "instrument: no hand or outside cable reaches it in use. Its 5 V is the brain's limited "
           "switch (TPS2553, 1.61-1.80 A, brain_board.py U15), and reverse insertion is M1's case",
    "M15": "TPS7A20 (U8, U9): ceramic-stable, ESR under 100 mohm, effective capacitance 0.47-200 uF "
           "(C2862740 p.5). At the pin: 1 uF 0402 at 3.3 V keeps about 0.6 uF; the rail adds 51 uF (logic) "
           "and 16 uF (analog), both under 200. Headroom: 5.0 V in less 0.39 V in R64 leaves 1.3 V; at "
           "the ribbon's worst 4.75 V, 1.0 V -- far over the part's dropout. AP7361C (U4): stable with "
           "ceramics of 2.2 uF up, no ESR floor (C507885 p.1); 20 uF effective. Its headroom is the "
           "rail's top end only (M7)",
    "M16": "decision: no damping part. This board is not hot-plugged in use: the ribbon is fitted with "
           "the instrument off, and the brain holds +5V_OPT off until firmware raises OPT_VBUS_EN "
           "(brain FIRMWARE_NOTES), then turns it on through a current-limited switch with its own "
           "10 uF either side. WHAT IS NOT COVERED: pressing the ribbon on with the rail already up. "
           "Two ceramics joined through 0.3 m of ribbon can ring past 5 V, and the lowest absolute "
           "maximum on the net is 6.0 V (TPS7A20, behind R64's 2R2, which damps its side) and 6.5 V "
           "(AP7361C, directly on it). INSTALL_NOTES says power off; a bench check of the ring is cheap",
    "M18": "the only other domain is the brain board. Its contract for this ribbon (brain_board.py "
           "J4_CONTRACT): every signal is 3.3 V logic, the I2C pull-ups are HERE and to this board's own "
           "3.3 V, and the brain keeps SAI_SCK / SAI_FS / OPT_EMIT and the I2C pins un-driven until "
           "+5V_OPT is up -- so nothing drives a pin of an unpowered part. The other way round, the "
           "converters' data outputs only exist while this board is powered, and it is powered by the "
           "brain",
    "M19": "Q1 DMN2300UFB4, gate from the brain's 3.3 V output through 100R: 0.24 ohm max at 2.5 V "
           "(C154728 p.2), threshold 0.45-0.95 V; 100k holds it off in reset or with the ribbon out. "
           "Q11-Q20 AO3400A, gates from the expander at 3.3 V: under 48 mohm at 2.5 V (C20917 p.1), "
           "threshold 0.65-1.45 V; 10k each holds them off until the port is written. Qd (twenty "
           "DMG1012T) are followers in a slow loop, not switches: gate at 0.6 of the amplifier's output, "
           "under 2 V, against +-6 V (C20512 p.2); the 0.6 divider is what keeps them off indoors "
           "(generator, THE SUNLIGHT DRAIN). No gate on the board sees more than 3.45 V",
    "M20": "I2C2: one pull-up pair, here (4k7 to +3V3D), none on the brain (J4_CONTRACT). Lower bound "
           "(3.3 - 0.4) / 3 mA = 0.97k; upper bound for 100 kHz, 1000 ns / (0.8473 x C): about 100 pF of "
           "ribbon, five device pins and track gives 400 ns, so 4k7 holds standard mode and NOT fast mode "
           "(300 ns) -- the brain's notes run this bus at 100 kHz. Each branch behind the switch has its "
           "own 4k7 pair and 50 mm or 5 mm of track. The audio clocks are source-terminated at the brain "
           "(33R). No CAN",
    "M22": "ten TLV9062, both halves of every one in use; one TLV9061 as the MID buffer. Inputs sit at MID, "
           "0.33 V, inside the common-mode range (V- - 0.1 to V+ + 0.1, C398356 p.15). Outputs rest at "
           "0.33 V and rise with light to 2.68 V at the design's worst case (2.35 V above MID of the 2.9 V "
           "available, generator at the 47k note): clear of both rails. Loads: 47k of feedback, the drain's "
           "500k divider and the converter's input behind 1 uF. The buffer drives 10 uF only through "
           "100R with its feedback taken before the resistor",
    "M26": "SAI_SD1-5: each a converter's SDOUT (pin 21, an output) to a brain SAI data INPUT (J4_CONTRACT: "
           "'the five data lanes are driven by the optical board's converters'). SAI_SCK / SAI_FS: brain "
           "outputs to every converter's BCLK / FSYNC, which firmware leaves in the target mode they "
           "reset in. OPT_EMIT: brain timer output to Q1's gate. I2C is two-way by nature",
    "M27": "the strap nets carry nothing but the strap: each address pin is tied straight to ground or "
           "+3V3D (M8) and those are rails. No boot, reset or debug pin exists on this board; SHDNZ has "
           "its pull-up, its capacitor, the five converters and one expander port, which is an input "
           "until firmware makes it an output",
    "M28": "quality.pinouts gives the maker's document and page for each multi-pin part, by the exact "
           "part number in the bill of materials; A4 checks the netlist against it. Read as images, not "
           "from memory: the photodiode (Vishay 80218 p.3), the emitter (81930 p.4), both small FETs, "
           "the AP7361C in SOT89-5 (its tab is ground, and it sits on ground). Two footprints are this "
           "project's own drawings from those pages (Steel:Vishay_VEMD8081_4.8x2.5mm, "
           "Steel:Vishay_VSMB2000_ReverseGullwing_Hole2.3mm)",
    "M33": "+5 V from the brain, limited to 1.61 A at least: emitters 0.64 A at the rail's maximum with "
           "every string on and the gate held, analog 0.165 A in full sun (0.133 indoors), logic 0.05 A: "
           "0.86 A, 53 % of the limit. U4 (1 A): 0.64 A, 64 % -- over the 50 % first-board margin, at a "
           "setting firmware chooses; U9 (300 mA): 0.165 A, 55 %; U8 (300 mA): 0.05 A. Ribbon: the 5 V is "
           "on two ways and returns on eight, 0.43 A a way against 1 A for 28 AWG ribbon. These are the "
           "amps in power_paths",
    "M34": "everything on the ribbon and on the board is 3.3 V logic on one rail. Polarities, read in "
           "each part's datasheet: SHDNZ active low (pulled high = run); the bus switch's RESET active "
           "low (tied high); U4 / U8 / U9 EN active high; the expander's outputs high = emitter on / rail "
           "on, matching N-FET gates and the EN pin; OPT_EMIT high = row on. No differential pair",
    "M35": "no processor, PHY or codec with an errata sheet was found: a web search on 2026-12-02 for the "
           "TLV320ADC3140 (the converter, the one complex part here) returned only its datasheet SBAS993B "
           "and the application note SBAA381B, no errata document; the same search for the MCP4725 "
           "returned a 2022 document-only change notice (datasheet renumbered, product unchanged). The "
           "search was of the open web, not of each maker's product page; the XL9535, TCA9543A and the "
           "three regulators were not searched. R1 ran five of these converters in the same circuit "
           "and branner's bench report puts its noise floor in the light-driven stage, 'not the converters' "
           "(docs/optical-r1-bench-findings.md, on branner's branch)",
    "M36": "no supply leaves this board: its only connector is the one power arrives on",
    "M39": "open by design and named in quality.unconnected: the expander's four spare ports and its "
           "open-drain INT; the bus switch's open-drain INT (its INT0 / INT1 INPUTS are tied to +3V3D); "
           "each converter's MICBIAS (an output, off at reset) and GPIO1; the regulators' NC pins. THE "
           "FOUR SPARE PORTS AND THE FIVE GPIO1 ARE FLOATING INPUTS from power-up until firmware makes "
           "them outputs driven low (FIRMWARE_NOTES): a few microamps of extra supply current for that "
           "time, no function at risk. Accepted rather than nine more resistors on this board",
    "M40": "every value is a stock one (E24 / E96: 2R2, 51R, 100R, 470R, 1k, 4k7, 8k2, 9k09, 10k, 27k, 30k, "
           "47k, 100k, 200k, 300k). DO NOT SUBSTITUTE, each said at its part in the generator: the "
           "photodiode VEMD8081 and emitter VSMB2000X01 (the optics were ray-traced for them); the drain "
           "FET DMG1012T (its 0.5-1.0 V threshold sets the 0.6 divider); the ballasts' 0.5 W rating; the "
           "rail capacitors' 10 V rating; the feedback capacitors' C0G; R64 as a resistor, not a bead "
           "(it resonated with the capacitors at the carrier). Soldermask black is functional (order_options)",
    "M43": "no firmware on this board: it works as it arrives. The one stored setting, the DAC's power-up "
           "code in its EEPROM, is written over I2C by the brain, which is flashed over its own USB",
}

# ── ROUTED: read off run ob185 and the fab's order page, 2026-12-03 ──────────────────────────────
MANUAL.update({
    "M2": "the only polarised two-land parts are the ten emitters and the twenty photodiodes (no diode, "
          "electrolytic or tantalum here). EMITTERS VSMB2000X01: our pad 1 is the cathode (LED_K, Vishay "
          "81930 p.4), at board +Y of each body. The fab's own symbol for C5137034 names pin 1 'C' and pin 2 "
          "'A', and its footprint draws '-' and the corner mark at pad 1, '+' at pad 2 (JLCEDA library, read "
          "2026-12-03). ON THE FIRST UPLOAD THE PREVIEW SHOWED '+' ON OUR CATHODE PAD, all ten a half turn "
          "out, and the expander U3 with its dot across from pad 1: a back-side part placed at 90 / 270 "
          "comes out reversed (the fab counts a back-side angle the other way; elec/fab.py FAB_TURN, and the "
          "fault is in pcbflow/fab_frames.apply). Corrected and uploaded again: '-' and the corner mark now "
          "stand on our pad 1 on the emitters looked at (D6-D10; one frame serves all ten) and U3's dot is at "
          "our pad 1. PHOTODIODES VEMD8081: the fab's pin-1 dot is at the -X -Y corner land, which is our "
          "pad 1 (cathode, the summing node); our pad 5, the one anode land on MID, is the +X land of the +Y "
          "row, diagonal to it (seen on PD1A-PD7B; one frame serves all twenty). The three-land FETs are in "
          "M30. NOT read: either part's tape orientation -- the fab's engineer checks placement before the "
          "run (Confirm Parts Placement: Yes)",
    "M3": "In1 is one unbroken ground piece of 1532 mm2 under a board of 1845 mm2 (the rest is the ten "
          "plated holes and the edge pull-back); no signal runs on it. Supply in on J4 ways 1 and 2, return "
          "on its eight ground ways: each ground land is in the back ground pour for 43-100 % of its edge "
          "(solid, no spokes) with a 0.2 mm track besides, and that pour drops into In1 through 128 ground "
          "vias in all. THE 0.64 A EMITTER LOOP: rail from U4.5 on In2 / In3 (0.39 mm, power gate 0 FAIL) "
          "through the ballasts and emitters to LED_ROW and Q1; Q1's source land has one 0.2 mm via in it "
          "AND sits in the front ground pour for 51 % of its edge, so the return is not one barrel. U4's "
          "ground tab has four vias in the land and three more within 1.5 mm. The converters' and "
          "amplifiers' returns are M21's. A15: ok (six signals cross the In6 supply plane's edge on In5 and "
          "are declared, return_slot_ok, each with its length). The emitter return and the converters' "
          "ground share In1; what keeps the 48 kHz row current out of the reference is geometry -- Q1, U4 "
          "and the ribbon are all at the +Y end, 10 mm and more beyond the nearest converter (U14 at y 29.7) "
          "-- and the lock-in: the row current IS the carrier. Not measured on a board: bench item, the "
          "carrier's level on a shorted input",
    "M11": "elec/cad_geom_check.py optical_board, 2026-12-03: 335 of 335 routed parts where the CAD draws "
           "them (J4 included, with src.deck_v2_region's socket), 11 of 11 silk labels, no cutout. Outline "
           "16.26 x 113.5, no mounting hole: the board is trapped by the printed parts (branner's seat; "
           "the comb src/optical_comb.py stands on it by 0.40 mm feet, which builds against this geom). "
           "The ten 2.3 mm holes are plated emitter holes on ground, not fixings. Copper stands 0.43 mm in "
           "from the -X edge and 0.30 from +X (asked 0.30); the nearest land to an edge is 0.46. J4 is on "
           "the underside at the +Y end and is plugged before the board goes down into its seat (ribbon "
           "first, INSTALL_NOTES). Every part is placed by the fab: 35 of 35 rows matched, none by hand. "
           "OPEN WITH BRANNER, not with this board: the underside posts go in the ten 3.85 mm gaps between "
           "each amplifier and the next Cd, in board x -8.13..-4.97 (branner 2026-12-03: theirs to place)",
    "M21": "TLV320ADC3140 (SBAS993B: AVSS and VSS tied at the part, thermal pad to VSS and the ground "
           "plane): on each of U14-U18 pins 4, 15, 16 and the 2.7 mm pad are all GND, the pad has two vias "
           "into In1, and In1 is solid under 85-88 % of each body (the rest is via clearance, no slot). No "
           "split anywhere: one ground. AREG, VREF and DREG each have their capacitor 1.1-1.3 mm from the "
           "pin (Cs*3, Cs*5, Cs*6, pad centre to pad centre), the same on all five. The inputs come from the "
           "amplifiers on the same face over In1. No inductor and no switching converter is on this board; "
           "the one fast current is the emitter row at the +Y end (M3), and the bit clock crosses to the "
           "converters on inner layers over In1",
    "M25": "exposed pads: U14-U18 (WQFN-24, 2.7 mm, on GND as SBAS993B asks) two 0.2 mm vias each -- the "
           "pad's corner sites are taken by the pin escapes, A8 ok; about 0.12 W a converter, 32.6 C/W "
           "junction to air (SBAS993B thermal table), +4 C. U3 (QFN-24, 2.6 mm, GND) two vias, microwatts. "
           "Paste on all six is the footprint's own windowpane (KiCad's Texas_RTW / QFN-24 split apertures). "
           "Pour connections are solid, not spoked. U4 AP7361C (SOT-89-5): the tab is pin 2, GROUND "
           "(C507885 pin table), on a 5.2 x 2.0 ground land with FOUR 0.2 mm vias in it (laid by hand "
           "2026-12-03, tools/prelay/eco/redo.py; filled and capped, order_options) and three more beside "
           "it. Worst dissipation is mid-rail, 3.2 V at 0.36 A: 0.65 W with the gate held on, 0.33 W in "
           "normal 50 % gating. On the maker's 150 C/W for the bare minimum pad that is +98 C / +49 C; with "
           "the tab on vias into a plane it is lower but NOT measured (M5's bench item stands: hold steady "
           "mode at mid-rail, measure the tab). The part shuts down at its own thermal limit, so a stuck "
           "gate costs light, not the board. A14: ok",
    "M29": "A12 on run ob185 against the fab's table: narrowest track 0.150 mm, 541 vias (529 at 0.2 mm hole "
           "/ 0.45 pad, 12 at 0.3 / 0.6), all through, filled and capped. THE FAB'S ORDER PAGE, 2026-12-03, "
           "is the capability read for THIS service: it took the gerbers as 8 layers, 16.26 x 113.5 mm, "
           "under 'Advanced PCB/PCBA', 1 oz outer / 0.5 oz inner, FR4 TG155, and offered the 0.2 mm via "
           "(0.3 / 0.35 minimum land; ours is 0.45) with its 4-wire test, epoxy filled and capped at no "
           "charge. Finish ENIG: HASL is not offered on this stack. TOMBSTONING: 128 of the 241 small "
           "two-land parts have one land on ground, and the outer pours join lands solid, without spokes. "
           "Accepted: the outer ground is 104 small islands (1481 mm2 over both faces), not a plane -- the "
           "planes are inside, reached through vias -- so a land in the pour has a few square millimetres "
           "more copper than its twin, not a heat sink; R1 was built the same way by the same fab without a "
           "lifted part",
    "M30": "the fab's order page walked 2026-12-03 with run ob185's package, to the quote; nothing saved "
           "to the cart. Standard PCBA (the page greys Economic out), both sides, 10 boards, edge rails "
           "added by the fab (panel 70.26 x 113.5). BOM: 35 of 35 rows matched to the code sent; eleven "
           "arrived unticked at quantity 0, the eleven ORDER.txt names, and were ticked; none left at 0, "
           "none 'do not place', no shortfall. Carried over from no earlier board, but THE PAGE'S OWN "
           "DEFAULTS ARE WRONG FOR THIS BOARD and are now in order_options: green mask (want black), OSP "
           "(want ENIG), via 0.3 mm (want 0.2), tented was not offered (filled and capped came selected). "
           "PREVIEW, pad 1 from pcbnew against the fab's dot: U4, U5, U6, U8, U9, U11 dot on pad 1; Q1 dot "
           "on the gate land, our pad 1; Q11, Q12 (AO3400A) dot on pad 1 with the lone drain land toward -X; "
           "Qd1A, Qd1B (DMG1012T) dot on the gate, toward -X; U14-U18 dot on pad 1; U3 and the ten emitters "
           "right after the back-side correction (M2). J4 and the ten TLV9062 have no model in the preview "
           "(a placeholder square over the lands): J4 is a plain header, the same either way round; THE TEN "
           "AMPLIFIERS' ROTATION WAS NOT SEEN -- they are back-side parts at 180, the angle the converters "
           "came out right at, and the fab's engineer confirms placement before the run. QUOTE for 10: "
           "boards $201.08 (engineering $99.00, black mask $33.10, 0.2 mm via $18.52 and its Kelvin test "
           "$17.60, ENIG $18.61, board $13.20), assembly $533.16 (parts $390.86 of which the five "
           "converters $173.05 and the photodiodes $105.22; setup $51.50, stencil $16.54, feeder loading "
           "$54.25, placement $19.49), total $734.24 before shipping: $73.42 a board",
    "M31": "on run ob185 designators are on the Fab layer and the silk carries: 'OPTICAL BOARD r2' (name "
           "and revision) on the underside; a designator beside each IC a person might probe (U3, U6, U11, "
           "U14-U18); 'J4' and a '1' at its way 1; 1.5 mm text, 0.3 mm stroke; A18 ok (every silk object "
           "prints as drawn; the two overlap warnings left are U6's and C6's outlines under their own "
           "bodies). Pin-1 and polarity marks are the footprints' own, outside the bodies. DECIDED NOT TO "
           "LABEL: the five test pads -- the board is 16 mm wide and each pad sits 1.8 mm from a feedback "
           "resistor, with no site for a word. Their order is fixed and written where a person looks for it "
           "(M9 and INSTALL_NOTES): from the +Y end, V_LED, MID, GND, 3V3A, 3V3D. No LED, button or switch "
           "is on this board; the one connector is the ribbon, keyed by its way-1 mark",
    "M32": "J4 is KiCad's PinHeader_2x10_P1.27mm_Vertical_SMD for HX PZ1.27-2x10P TP (C41376042): the "
           "pass measures 1.27 mm pitch and eight ground ways beside the eleven signals; 0.43 A a way "
           "against 1 A. The maker numbers nothing on a plain header (quality.pinouts), so pad 1 is ours to "
           "name and is the same way as the brain's J4 by construction (M1). IN PLACE OF A PAPER PRINT: the "
           "fab's own footprint for this exact part was laid over ours pad by pad (elec/fab_frames.json, "
           "read 2026-11-30): 20 of 20 lands, worst 0.05 mm apart. A 1:1 print was NOT made and no header "
           "is on the bench; the brain board carries the same land pattern for the same family",
    "M38": "no break-off tab on the board itself (the fab's rails are on the short ends and are milled "
           "off), no V-score, no screw. No ceramic of 0805 or larger anywhere; the largest are 0603, and "
           "the nearest land to an edge is 0.46 mm in (Cd*, 0402, lying along the edge). The board is held "
           "along its length by the seat and the comb, not clamped at points. J4: plugged from below "
           "before the board is seated, the ribbon leaving toward -X (branner's trench). Test pads: five "
           "1.0 mm pads on the top face in a line at x -6.08, 18.7 mm apart, each 1.84 mm from the nearest "
           "land (A33 ok, five of five); they are under the comb's lid, so probing is with the comb lifted "
           "off, which needs no tool. No indicator on this board (owner: test pads or USB)",
    "M42": "order_check.py 2026-12-03: 35 codes, all sold by the fab today and in stock for ten boards "
           "(the 9k09 moved to C11549, 38,549 on the shelf; C274897 had two). Lifecycle and alternates for "
           "the eight parts chosen by number are in elec/part_alternates.py, each with its source. Value "
           "count looked at: the one odd neighbour is 9k09 beside 8k2 / 10k, which is the rail divider's "
           "E96 value and stays",
})

# M11 IS OPEN AGAIN (2026-12-03). The board grew 5.5 past each end for its two locating holes (quality
# A35: elec/optical_board.py MOUNT_EXT) and the sign-off above describes the 113.5 board that lay loose
# on the plinth. Checked on the grown board so far: cad_geom_check 335 of 335 parts, 13 of 13 labels,
# the two cutouts match; the lid (src/optical_comb.py) builds on it with its tab and ear. NOT yet in
# the model: the plinth's two pins, the lip over the tab and the insert boss under the ear (brenner).
# Sign it again when those are drawn and the overlap gate has seen board, lid and plinth together.
MANUAL.pop("M11", None)

