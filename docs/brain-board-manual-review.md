# Brain board manual quality review (cadkit PCB_QUALITY.md M1-M43), 2026-11-29

Reviewed against the fold's netlist (agent/bronner-brain de3e9eaf1, generated 2026-11-27) and the routed
fold20_a_s1 board. Full evidence per item: `docs/brain_manual_review/{power,analog,digital,build}.md`.
Findings marked "route" were judged on fold20_a_s1 and must be re-checked on the board that is ordered.

**Signed (elec/brain_manual.py): M8, M14, M22, M26, M28, M39** (+ M43, signed before).
Everything else stays OPEN: 30 findings, 6 decisions to record.

⚠ **M43 (signed earlier) says "an unpowered CM5 cannot be back-fed" through R232/R233 1k. M18 contradicts it**: R6 + U1's
NRST pull-up drive the off CM5's GPIO25 through R232, and NRST can then sit near 0.9 V. Re-sign M43 when the M18 fix lands.

## Board changes the evidence asks for (must-hold rules)

| item | change | checked by bronner |
|---|---|---|
| M7/M23 | R41 887k -> 900k 1 % (TUSB321 RVBUS 891-909 k, LCSC C139392 PDF p.4; the comment's "855-920 k" is wrong) | yes, datasheet p.4 |
| M7 | 1 uF (50 V) from PA_VCC and PB_VCC to GND at U13.24 / U14.24 -- "A 1μF cap is required" (AP33772S LCSC C50341643 Table 1); neither net has any cap today | yes, pin table + parts.json |
| M7/M4 | C219 (U205 VCC) 4.7 uF 10 V 0603 -> 10 uF 0805 25 V; C298 (U220 VCC) under its minimum | no |
| M24 | Y2 X322512MSB4SI (C9002) is a 20 pF part; the CH334P gives ~12 pF -> X322512MOB4SI (C70565, 12 pF, already the alternate) | no |
| M16 | Q202 soft start C249 22 nF / R250 22k: ~33 V/ms into >= 790 uF = ~26 A inrush vs a 3.25 A PD contract -> ~470 nF, check SOA | no |
| M18/M27 | CM5 pins while it is off (RP-008180-DS-8 4.2.1): NRST via R232 into GPIO25 can sit ~0.9 V (U1 held in reset in minimal mode) -> Ioff open-drain buffer; MCU_TX 2.7 mA into the off CM5; U37 hub on +3V3D holds the CM5's D+ up -> power U37 from CM5_3V3; U1 D+ pull-up needs a firmware rule | no |
| M18 | I2C2 (pulled to +3V3D, INA226 on it) crosses J4 into five unpowered TLV320ADC3140s -> move the INA226 or isolate J4's I2C; SAI clocks / OPT_EMIT need a sequencing rule | no |
| M5 | +5V_A declared +-2.5 % (LP2985 non-A is +-4 %); VIN_BRAIN declared 37.4 V over L202's 30 V; F201 opens only at 10 A, which a PD source cannot supply | signed 2026-11-29 (brain_manual M5) |
| M19 | Q4/Q5 gates from PWR_EN (<= ~4 V, below the 4.5 V Rds spec point); Q202 -4.1 V at 5 V in (R250 18k gives -4.5 V) | no |
| M1/M32 | J4 unshrouded, not rotation-safe (a turned plug puts +5V_OPT on GND), way order typed only in brain_board.py, not harness.py | no |
| M2 | D18/D218 (KENTO) number the anode pin 1 -- fab orientation unrecorded for every polarised part | signed 2026-11-29 (brain_manual M2) |
| M42/M12 | U220 value "LM5122PWPR" is not a real MPN (C77241 = LM5122MHX/NOPB); U10 AD8402 last-time-buy; FL3/FL4 NRND clone; U13/U14 21 in stock vs 10 | MPN yes |
| M35 | ES0392 (STM32H743 errata) not read for this board's use: OTG_FS PHY + ROM DFU, ADC1, FDCAN1/2, USART1, I2C1-3, SAI4 (optical's M35 excluded the PHY and ADCs) | signed 2026-11-29 (brain_manual M35) |
| M7 | U10 track loads C39/C42: high-pass 17.5 Hz not 1.6 Hz, DAC 1.86 Vpp not ~3 -> 10 uF or fix the record | no |

## Route-dependent (re-check on the ordered board)

M3 USB-C ground returns as 0.2 mm track, one via per ground pad, Q208 6.54 A on one via; M13 hot loops through
vias, U5 FB under L1; M25 U5 > 125 C at 4 A, U15 ~115 C, U21 ~133 C; M21 PCM1808 VREF caps 3.5 / 16.9 mm,
PCM5102A LDOO caps 9.4 mm; M24 Y1/Y2 crystal routing on In3, I2S beside OSC; M6 A3 pair FAILs, no stack-up
impedance stated; M10 panel USB data clamps behind the CMCs, C94/C95 before the TVS, no CC ESD; M9 SWD pads
spread over 50 mm, no rail test pads.

## Decisions to record (decide rules)

M17 FB1 damping (Q ~8 near 150 kHz est.); M20 I2C2 rate / pull-ups across J4, SAI clock series R; M36 one
far-end short vs U5's 3.9 A limit; M41 PWR_BTN firmware debounce or 100 nF on BTN_OUT_G; M23 ESD behind the
CMCs; M40 "do not substitute" parts. Plus M11 (board M4 mount, CAD fit on the current placement), M29-M31,
M37, M38 (see build.md).

## Update 2026-11-29 (later): what was fixed, signed and recorded

| item | outcome | commit |
|---|---|---|
| M7/M23 R41 | 900k 0.1 % 1206 (C871499): no E96 1 % value stays in 891-909k | 6dcbaab20 |
| M7 U13/U14 VCC | C330/C331 2.2 uF 50 V 0805 at pin 24 (~1 uF at 20 V bias) | 6dcbaab20 |
| M42 U220 | value LM5122MHX/NOPB (C77241) | 6dcbaab20 |
| M18 CM5 back-feed | CONFIRMED (CM5 datasheet 4.2.1 p.23): BSS138 pass gates Q230/Q231 on GPIO25/GPIO9, hub U37 behind U45 (ON = CM5_3V3), R227 on CM5_3V3, firmware rule for PA9/PA10/OTG D+; M43 re-signed | 1328cef67 |
| M18 I2C2 / optical | CONFIRMED (ADC3140 7.1, IOVDD + 0.3): U16 to I2C1, R84/R85 removed, J4 contract (optical side pulls up to its IOVDD), firmware rule | 061497bb4 |
| M16 Q202 inrush | CONFIRMED (~814 uF, 33 V/ms, ~27 A): C249 470 nF (~1.3 A, inside the SOA) | e14f8298c |
| M24 Y2 | CONFIRMED (CL ~11-13 pF from 16 pF/pin in series + stray): X322512MOB4SI C70565, 12 pF | e14f8298c |
| M4/M7 C219/C298 | CONFIRMED (nominal = minimum, under it at bias): 10 uF 25 V 0805 | e14f8298c |
| M18 | SIGNED (brain_manual.py), with Q230/Q231 orientation vs DS30144 | 99b2be778 |
| M2 D18/D218 | KENTO numbers the anode pin 1, KiCad pad 1 is the cathode: PART_NOTES for C12624 / C2286 (green cathode corner on pad 1). M2 stays OPEN for the other polarised parts | 99b2be778 |
| M35 ES0392 | Rev 16 read; the rev-V items in what this board uses are in FIRMWARE_NOTES (FDCAN 2.24.3/4, USART 2.20.3/4, I2C 2.19.3/4/9, ADC injected/dual, TIM 2.16.2, OTG 2.25.6/7, backup domain 2.2.32). M35 stays OPEN for the non-ST parts (AD8402, AP33772S, AP211x, USBLC6, CH334P, B0509S, CM5) | this commit |
| M35 non-ST | No maker errata exists for AD8402, AP33772S, AP2112K, AP2114H, USBLC6, CH334P or B0509S, so their datasheets were read for usage limits; all are met (AD8402 RS reset, B0509S 10 % load and 1000 uF cap limit, CH334P crystal). CM5's RP1 errata covers only analogue audio on GPIO18/19, and GPIO19 is used here as a digital line. M35 SIGNED | this commit |
| M2 rest | Every polarised part was checked net by net against its datasheet marking: cathode bands, PESD2USB5UX pin 3 common anode, MA50V330 chamfer = +, and two bidirectional parts. M2 SIGNED | this commit |
| M5 ratings | +5V_A at +-4 % (SLVS522O p.5); VIN_BRAIN at the port clamp's 29.1 V (R112 4 mR behind VIN_BUS), which keeps L202 inside VW 30 V; ISO9_RAW read off YLPTEC (10.6 V worst); F201's text says it does not catch a hard short; ratings added for R41, Q230/Q231 and Y2; volts/brain_board.json re-declared: FAIL 0, UNVERIFIED 0. M5 SIGNED | this commit |
| M19 Q202 | REFUTED: Vishay 69098 p.3 output curves draw 4-10 V as one ohmic bundle past 60 A, so -4.1 V at a 5 V input is fully on at 3 A. R250 stays 22k. | this commit |
| M19 Q4/Q5 | PWR_EN level unpublished (only PWR_EN - VCC <= 4 V abs). NCEP4090GU is ohmic at 3.5 V typical and needs >= 4.2 V at the worst Vth. Now a first-board measurement in the bring-up list (PA_GATE - PA_VOUT at 3 A). M19 stays OPEN until it is measured | this commit |
| M1/M32 J4 | NOT KEYED, by record: no keyed part in the HX PZ1.27 family; a turned plug hurts the optical side only; BH127VS-20P-H49 (C42462829) is the keyed option if wanted | this commit |
| M12/M42 U13/U14, M19 Q4/Q5 | 2026-11-30 (owner): the port chip is the HUSB238_002DD (C7471904, 10,703 on the fab's shelf) and the port switch a P-FET, DMP4015SPS-13 (C155290, 2,503), driven by the chip's open-drain GATE through 5k1 against 49k9 with a 12 V zener. The shunts, their Kelvin ties, the NTCs, the INT lines and both LEDs are gone; the CM5 activity line is pad TP208. Every signed item that named the AP33772S, PWR_EN, R70 / R75 or D18 / D218 was rewritten against the new parts (brain_manual.py: M8, M18, M39, M35, M2, M5, M7, M9, M10, M16, M25, M34, M19, M4, M29, M31, M40, M42, M38). First-board checks: board-bringup-diagnostics.md, 'PD sinks (HUSB238) first-board checks' | this commit |
| M5/M12/M42 U13/U14, D11/D15, A1 ports | 2026-12-04 (owner: 100 W input, decided from documents, no bench test): the port chip is the STUSB4500QTR (C2678061, 5,401 at the fab that day), wired to ST DS12499 fig. 9: VDD behind 10R with 2.2 uF, VSYS behind its own 10R with 100 nF, 1 uF on each regulator pin, VBUS sensed and discharged through 1k / 470R / 4k7, the same P-FET switch on VBUS_EN_SNK. The clamp is the 1500 W SMCJ22A (EIC Semicon C3015346, 2,375; Littelfuse's C2760752 has no footprint at the fab): 27.8 V at 4.3 A, under the 28 V the chip stands; a 600 W SMBJ22A reaches 29.1 V and is NOT a substitute. The Pi writes the 20 V 5 A request at each boot (volatile registers, nothing burnt into the chip); until it reads the contract back the budget is 20 W. Every port path is audited at 5 A: power check 0 FAIL on the kept board; port B's socket land is a declared neck (0.6 mm land, three plated holes, bottom pour). Voltage check FAIL 0, SUSPECT 0, UNVERIFIED 0 | this commit |

Cost, steps 1+2, per instrument at qty 10: about +$0.62 in parts, plus two new extended types (BSS138-7-F, C70565) at about $0.30 each. A basic N-FET was checked first: JLC's only two basic SOT-23 N-FETs are the 2N7002 (Vth up to 2.5 V) and the AO3400A (Ciss 630 pF, which would slow M43's SWD flash path to about 30 kHz).
