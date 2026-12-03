"""The optical board's manual review (cadkit PCB_QUALITY.md, the M rules): each entry is the
evidence, not a tick. optical_board.py puts this into quality["manual"].

Written 2026-12-02 against the generator as it stands. Left OPEN on purpose, and why:
  M2   emitter / photodiode / small-FET rotation against the fab's placement preview (order day)
  M3, M11, M21, M25, M31, M38   read off the ROUTED board and the CAD fit: signed when it is closed
  M12, M29, M30, M37, M42       order-day items (order_check.py, fab_package)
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
