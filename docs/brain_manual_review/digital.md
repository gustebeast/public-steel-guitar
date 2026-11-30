# Brain board manual review -- group "digital"

Source note: the netlist mV/srcPS45/output_board.net (11/27/2026 10:22) matches branch agent/bronner-brain
de3e9eaf1 (worktree C:/Users/gus/Sync/Documents/Archive/3D/public-steel-guitar-bronner, elec/brain_board.py and
elec/brain.py at 2026-11-27 10:22), NOT main's elec/brain_board.py (main still has U36 = TPS2552, U17 mirrored).
Every board fact below was read from that netlist (refs as placed: brain.py parts +200). The code quotes come from the
bronner worktree. Netlist query helper: scratchpad/mrev/dig_tools/nq.py.
CM5 datasheet read: Raspberry Pi RP-008180-DS-8 "Compute Module 5" Release 4, build 19/11/2026 (pip-assets.raspberrypi.com,
the maker's own site; text in scratchpad/mrev/cm5pdf/cm5.txt). Page numbers are PDF pages.

---

### M1 -- Mating connectors agree pin for pin
VERDICT: FINDING (J4). Everything else checks.

SIGNATURE (for the parts that pass; sign only once J4 is fixed):
"J201/J202 (DF40C-100DS) to the CM5: pad n = CM5 pin n / n+100, as cm5_mech / A4. Read in RP-008180-DS-8 Rel 4 Table 4
(pp.19-21): 21 LED_nACT, 26 GPIO19, 28 GPIO13, 31 GPIO12, 37 GPIO7, 39 GPIO8, 40 GPIO9, 41 GPIO25, 54 GPIO4, 78
GPIO_VREF, 84/86 CM5_3.3V, 92 PWR_Button, 93 nRPIBOOT, 103 USB_N, 105 USB_P, 134/136 USB3-0-DP/DM, 163/165 USB3-1-DP/DM.
Netlist: J201.31 CM5_TX (GPIO12 = UART4_TX, Table 1 p.6), .28 CM5_RX (GPIO13 UART4_RX), .41 NRST link, .26 BOOT0 link,
.39/.40 SWCLK/SWDIO, .54/.37 SEL_PED/SEL_LEV, .78/.84/.86 CM5_3V3, .92 CM5_PWR_BUT, .93 CM5_nRPIBOOT; J202.3/.5 GADGET_DM/
DP, .34/.36 MCU_DP/DM, .63/.65 HUBU_DP/DM. J240 = harness.CONN_RIBBON way for way (30/30, palindrome asserted in harness.py:
a turned plug lands every rail on itself); connector_board.py J1 is built from the same tuple. J205 = harness.UI_RIBBON
16/16, ui_board.py and pi_cap.py built from it; unshrouded, pin 1 in silk + INSTALL_NOTES (ui_board M1). J1/J2/J7 USB-C:
PTCFW-H22A-005 / TYPE-C-31-M-12 lands = KiCad pad names (A4). J5/J8 single-party parts (A4)."

FINDINGS:
1. J4 (optical ribbon, 2x10 1.27 mm, unshrouded): its way order is typed ONCE, inline in brain_board.py
   (the `for pin, net in ((1, opt_5v), ...)` block at "J4: the RIBBON to the optical board"), not in harness.py, and the far
   end (the ribbon-fed optical board: "sensors, emitters, TIAs, five TLV320ADC3140s and a quiet LDO") has no generator in
   the repo, so there is nothing to compare way n against. BOARD_NOTES open item only says "The optical board's end mirrors
   J4's pinout". It is also not rotation-safe: turned, way n -> 21-n puts +5V_OPT (1,2) on GND (20) and I2C2_SCL (19),
   SAI_SCK (4) on GND (17). Change: move the order to a harness constant (e.g. harness.OPT_RIBBON) with a check_ways_2row
   assertion, build J4 from it, and either make it a palindrome like CONN_RIBBON or record the marking/cable-length keying
   decision as ui_board/pi_cap did. M1 for J4 cannot be signed until the optical end exists and is built from that constant.
2. (note, J205) a reversed or one-row-offset UI plug lands PWR_SW_UP/DN (pulled up from VIN through R253+R254 4k7, clamped
   by D208 BZT52C10 = up to 10 V) on UI_SW_A/SW_B = CM5 GPIO17/27, whose limit is CM5_3.3V (RP-008180-DS-8 s4.2.1 p.23).
   The recorded keying (silk pin 1, cable length) is the accepted M1 answer; the consequence on THIS board is new (on pi_cap
   it was "3V3 into a GPIO"), worth one line in the decision.

CHECKED: netlist J201/J202/J205/J240/J4 pin->net (nq.py ref); harness.py CONN_RIBBON/UI_RIBBON (+ rotation asserts);
connector_board.py:111-113; ui_board.py:568-579; pi_cap.py:144-158; quality.json A4 records for DF40/PZ1.27/A127M05;
CM5 RP-008180-DS-8 Table 4 pp.19-21, Table 1 (GPIO functions) p.6.

---

### M7 -- IC circuit matches its datasheet application
VERDICT: FINDING (U35's VBUS_DET resistor). The other listed ICs check.

SIGNATURE (after R41 is changed):
"U1 STM32H743IIT6 (DS12110 Rev 10): 14 VDD each 100 nF (C120-C133) + C138 10 uF; VCAP1/2 (81/125) C134/C135 2.2 uF X5R/X7R
0805 (Table 25 p.107: 2.2 uF +-20 %, ESR < 100 mR); VBAT (6) to VDD + C139 100 nF (AN4938); VDDA (39) / VREF+ (38) on +3V3D
with C136 1 uF + C140 100 nF; VDD33USB (114) C137 + C141, VDD50USB not bonded on LQFP176; VSSA (37) GND; PDR_ON (171) VDD;
HSE 25 MHz Y1 + 12 pF C0G; no LSE (PC14/15 open); BOOT0 R7 10k down; NRST R6 10k + C54 100 nF (Fig 23 p.145). TS3USB221
U17/U38 and TS3USB221A U209/U210/U213: VCC +3V3D + 100 nF each (C117, C55, C237, C238, C262); S/OE driven (M8). U35
TUSB321: VDD V5_PRE (4.5-5.5 V) + C48, ID 10k up to VDD, CURRENT_MODE GND, PORT open = DRP, R41 9xxk to VBUS. U37 CH334P:
V5+VDD33 both +3V3D (3.3 V input mode), C52 + C53, 12 MHz Y2, RESET#/PGANG float. U39/U40/U41 LVC parts at 3.3 V + 100 nF
each. U44 USBLC6 VBUS on V5_PRE. U202 TCAN3413 VCC 3.3 (3.0-3.6), VIO 3.3, STB 10k down, C233. U203 SN65HVD230 3.3 V,
Rs 10k = 15 V/us slope (SLOS346 p.2), Vref open, C234. U214 LVC1G139 3.3 V + C261."

FINDINGS:
1. U35 TUSB321 VBUS_DET: R41 = 887k 1 % (878-896 k). TUSB321 datasheet (LCSC C139392, ZHCSDT2A) Electrical
   Characteristics, VBUS_DET IO pins: RVBUS "External resistor between VBUS and VBUS_DET pin 891 / 900 / 909 kOhm"; pin
   table p.3 "One 900-kOhm external resistor required". 887k is below the 891k minimum even at nominal. The code comment
   ("the 900 k the TUSB321 wants (855-920 k)") misstates the window. Change R41 to 900k 1 % (891-909 = the sheet's own
   window) or an E192 898k 0.5 %. (VBUS_DET abs max 4 V; at 5.5 V VBUS a 900k into the pin's internal divider is the
   sheet's design point.)
2. (minor, U37) the CH334 pin table (WCH V2.91, pin descriptions) asks V5 "external 1 uF" and VDD33 "0.1 uF + 10 uF, or
   1 uF"; the board has C52 100 nF on V5 and C53 1 uF on VDD33. Both pins are on +3V3D at the part, so 1.1 uF serves the pair;
   either swap C52 to 1 uF or record that the two pins share one net and one 1 uF.
3. (minor, U202) TCAN3413 has VCC (3) and VIO (5) on opposite sides of the SOIC; one 100 nF (C233) serves both. TI's
   typical application shows a 0.1 uF on each; record or add one.

CHECKED: netlist refs U1 (all 176), U17, U38, U209, U210, U213, U35, U37, U39, U40, U41, U44, U202, U203, U214 and their
caps; ST DS12110 Rev 10 (C89597) p.107 Table 25, p.145 Table 65/Fig 23, Table 9 rows (LQFP176 column) and Fig 9 p.59;
TUSB321 C139392 pin table p.3 + RVBUS row; CH334P C5373042 pin table; TCAN3413 C22445415 (SLLSFS8 Chinese ed.) p.3-5;
SN65HVD230 C12084 p.2; TS3USB221 C130085 p.3/p.12, TS3USB221A C128396 p.3/p.13.

---

### M8 -- Every configuration pin has a defined state
VERDICT: SIGN

SIGNATURE:
"U1: BOOT0 R7 10k down (CM5 GPIO19 via R233 1k raises it), NRST R6 10k up + C54, PDR_ON to VDD. U17: S = DATA_SEL R92
100k down (J1 at rest), OE# = FLASH_MODE (U39 push-pull, same +3V3D). U38: S = FLASH_MODE, OE# GND. U209/U210/U213: OE
GND, S from U214 push-pull; U214 A/B = SEL_PED/SEL_LEV, R228/R229 4k7 down (0.28 V against a 50k CM5 pull-up, under LVC
VIL 0.8 V) = Y0, every switch on CAN. U39 A = FLASH_SNS, R45/R46 + C49 (3.0 V at 5 V VBUS, D28 holds 0.3 V when ID is
low). U40/U41 A = FLASH_MODE; their OD outputs each have a pull (R252, R261, R224, R88 down; R236/R237 100k up; R47 10k up;
RELAY via R5). U35: PORT open = DRP (ZHCSDT2A p.3), CURRENT_MODE GND, ID R42 10k up. U37: RESET#/PGANG float on internal
pull-ups (WCH pin table: 'recommend fully floating when not resetting'). U36 TPS259470A: EN/UVLO R64/R65 + Q20, OVLO GND
(Table 6-1 'do not leave floating'). U202 STB R203 10k down (IIL max 20 uA = 0.2 V < 0.3 VIO); TXD internal pull-up through
U1 reset. U203 Rs R204 10k. U15 EN R88 down (optical off through reset), U206/U211 EN 100k up, U212 EN = IN. U16 A0/A1 GND =
0x40. U13/U14 VSEL floating = 5 V default (DS46176 Table 4, FA02 parts). U34 ISO7710F: low on open input + R37 down."

FINDINGS: none blocking. Note: OPT_EMIT (PB3 = JTDO at reset) floats through U1's reset; the optical end must hold the
emitter gate off (cannot be checked: no optical-end generator, see M1) -- covered meanwhile by +5V_OPT being off through
reset (R88).

CHECKED: netlist nets NRST, MCU_BOOT0, DATA_SEL, FLASH_MODE, FLASH_SNS, SEL_PED/LEV, U2_RS, U3_RS, SVC_EN, SVC_ID, ISO_ON,
OPT_VBUS_EN, EN_PED/EN_LEV, BRAIN_EN, LOW_PWR, CM5_PWRBTN, JACK_MODE; TS3USB221(A) truth table p.12/p.13; TCAN3413 p.5
STB IIL; TPS259470 Table 6-1 p.4; DS46176 Table 4 (p.10); LVC1G139 pin table p.3.

---

### M18 -- No pin driven while its IC is unpowered
VERDICT: FINDING (several; two need a board change)

The governing text: RP-008180-DS-8 s4.2.1 p.23, "Reverse voltage. Don't apply reverse voltage on any pin. This means that when
CM5 is powered-down or off, there must be no external voltage applied to any pin, otherwise CM5 might not power up again."
GPIO_VREF = CM5_3V3 here (J201.78), so the CM5 GPIO bank is unpowered whenever the CM5 is (minimal mode: Q215 holds EN5 low;
and every power-up until U1 raises BRAIN_EN). +3V3D (U1, hub, switches) is up whenever VSTBY is.

FINDINGS:
1. NRST -> CM5 GPIO25 (R232 1k, J201.41). With the CM5 off, R6 10k || U1's RPU 30-50k (DS12110 Table 65 p.145) = ~8k
   from +3V3D drives GPIO25 through 1k: an external voltage on an off CM5 pin, against the sheet. Worse, if the pad clamps
   at ~0.6 V, NRST = 0.6 + 2.7 x 1k / 9k = ~0.9 V, under VIL max 0.3 VDD = 0.99 V (Table 60 p.137): U1 would sit in reset
   with the CM5 off -- the state it must run in to choose the power mode. The "1k: no back-powering" claim (brain.py
   R30-R33, M43 text) does not hold. Change: drive NRST from the CM5 through an Ioff part powered from CM5_3V3 (e.g.
   SN74LVC1G07: A = GPIO25, open-drain Y = NRST; unpowered it neither clamps NRST nor sees voltage on GPIO25), or a 2N7002
   with gate from GPIO25 (+100k gate pull-down; flasher logic then inverted).
2. MCU_TX (PA9 USART1_TX) -> R231 1k -> CM5 GPIO13: an idle-high UART TX puts (3.3-0.6)/1k = ~2.7 mA into an off CM5.
   SWDIO (PA13, internal pull-up after reset) -> R316 1k -> GPIO9: ~70 uA. Change: same Ioff buffer approach for TX, or a
   FIRMWARE_NOTES rule "PA9 analog (Hi-Z) unless CM5_ON (PG5) is high; back to analog when it falls" (SWDIO's reset pull-up
   cannot be firmware-gated -- accept with a recorded number, or buffer it).
3. U37 CH334P is on +3V3D and has no VBUS sense (pin table: V5 is a supply input; "upstream port has a built-in 1.5 kOhm
   pull-up"), so its DPU pull-up holds HUBU_DP (J202.63 = USB3-1-DP) at 3.3 V through 1.5k whenever the board is up and the
   CM5 is off -- hours in minimal mode. Change: power U37 (V5 + VDD33) from CM5_3V3 (the hub is useless without the CM5:
   both its upstream and, in flash mode, the CM5 is powered), or put it behind a load switch on CM5_ON. Mind CM5_3V3's 600 mA
   total (Table 4 pins 84/86) with U212's 0.52 A UI limit beside it.
4. U1 OTG_FS device (PA12 internal D+ pull-up, DS12110 p.202 "Embedded USB_DP pull-up") onto J202.34 USB3-0-DP. VBUS sensing
   is off (FOLD_IO note), so the core pulls up whenever enabled. Needs a FIRMWARE_NOTES rule: OTG_FS soft-disconnected
   (DCTL.SDIS) unless CM5_ON is high. Not recorded anywhere today.
5. I2C2 (R84/R85 4k7 to +3V3D, U16 INA226 always powered) runs over J4 to the optical board's five TLV320ADC3140, whose
   IOVDD comes from +5V_OPT via its LDO -- OFF in minimal mode and through U1 reset (R88). ADC3140 digital input abs max
   -0.3 to IOVDD + 0.3 (C882863 p.6): 3.3 V on SDA/SCL into an unpowered converter is over it, back-feeds its IOVDD (~2 x
   0.6 mA) and clamps the bus, so the INA226 (the minimal-mode power monitor) cannot be read with the optical board off.
   Change: put U16 on another bus (I2C1 with U13: 0x40 vs 0x52) and give J4's I2C2 pull-ups to the optical side's own IOVDD
   (on the optical board), with U1's PF0/PF1 left analog while +5V_OPT is off; or fit a powered-off-tolerant I2C buffer.
6. SAI_SCK/SAI_FS/OPT_EMIT (U1 outputs, J4 ways 4/6/16) into the same unpowered converters/emitter gate: needs a
   FIRMWARE_NOTES rule "SAI1-3 and TIM2_CH2 pins stay analog until OPT_VBUS_EN is high and the optical rail is up (and back
   before it drops)". Not recorded.
7. (ok, record) LED_nACT: D218 anode on +3V3D via R227 into J201.21. Table 4 p.19 gives LED_nACT "5 V tolerant", so this
   is allowed; feeding R227 from CM5_3V3 instead costs nothing and removes the question.

What does hold (evidence for the eventual signature): AP33772S SDA/SCL abs max -0.3 to 7 V absolute (DS46176 p.5), so the
10k pull-ups into an unplugged (unpowered) U13/U14 meet no rail clamp; AP33772S INT 5 V into PD10/PD11 through R123/R124
(3.63 V worst, voltage_check); TS3USB221/221A IOFF +-2 uA at VCC = 0 (SCDS220 p.5, SCDS277 p.5); LVC06A/2G06/1G17 Ioff
partial-power-down (SCAS596N p.1); BOOT0 (R7 down) and SEL_PED/SEL_LEV (4k7 down) sit at 0 V, PWR_Button / nRPIBOOT are
open-drain 2N7002s (Q214, Q217) on CM5-side pull-ups; CM5_ON is CM5_3V3 into U1 (always up when the CM5 is); the audio
domain crosses only through ISO774x/ISO7710; CAN nodes through transceivers; UI ribbon rail is CM5_3V3 via U212 (same
domain as the CM5 GPIOs driving it).

CHECKED: netlist nets NRST, SWDIO, SWCLK, MCU_TX/RX, CM5_TX/RX, CM5_MCU_RST/BOOT, HUBU_DP/DM, MCU_DP/DM, CM5_3V3, CM5_ON,
CM5_LED_nACT, I2C2_SDA/SCL, PDA/PDB_SDA/SCL, J4, U37, U16; brain.py 877-1005 (CM5 wiring, R30-R33 "1k ... no back-powering");
brain_board.py FIRMWARE_NOTES (no sequencing rules present); RP-008180-DS-8 s2.9 p.6, s4.2.1 p.22-23, Table 4; DS12110
Tables 60/65; CH334P pin table + feature list; TLV320ADC3140 C882863 p.6; DS46176 p.5.

---

### M20 -- Buses terminated and pulled once, at the right places
VERDICT: DECISION-NEEDED (I2C2 and the SAI clocks over J4); CAN and the PD buses can be signed.

SIGNATURE (CAN / PD part):
"Bus A is a line, two 120R: R205 (120R 1 % 0603) across CANA_T_H/L at U202, on the transceiver side of U213 so the flash
lane never sees it, and connector_board.py R1 at the far end of its terminal row; nothing else on CANA. Bus B: the brain is
mid-bus between the pedal and lever arms (U203 -> U209/U210), NO terminator here -- CANB_H/L nets carry only U203.7/6,
U209, U210; the two fixed 120R are on the far-end sensor boards (JP1 + R4), the user's decision of 2026-09-22 (bus-b-
termination; motor_ctrl M20 the same). PDA/PDB: one AP33772S each, 10k to +3V3D (R80-R83), once, at the MCU; (3.3-0.4)/3 mA
= 0.97k < 10k; at 400 kHz (AP33772S FSCL max) 300 ns / (0.8473 x ~20 pF) = 17.7k > 10k. USB: pull-ups are inside the PHYs
(H743 OTG_FS, CH334P 1.5k up / 15k down); no external terminations."

FINDINGS:
1. I2C2 = U1 + U16 + five converters at the far end of a 1.27 mm ribbon. Pulled once here (R84/R85 4k7); whether the
   optical end adds pull-ups cannot be checked (no generator). Upper bound: at 400 kHz, 300 ns / (0.8473 x Cb) < 4.7k only
   for Cb < 75 pF -- five converters (~10 pF each), U1, U16 and the ribbon exceed that. Record the I2C2 clock (100 kHz:
   1000 ns / (0.8473 x 150 pF) = 7.9k, inside) and that the optical end carries no pull-up (and see M18 #5, which moves them).
2. SAI_SCK (12.288 MHz BCLK) and SAI_FS go straight from U1.4 / U1.3 to J4.4 / J4.6 (2-node nets), no series resistor at
   the driver, into a ribbon fanning to five converters. M20 asks for a source series R where the run can ring; decide and
   record (e.g. 33R at U1 for SCK/FS/OPT_EMIT, or why the ribbon run does not need one). The I2S_MCK/CK/WS leg to the audio
   converters is buffered by U32 (short runs) -- record too.

CHECKED: netlist nets CANA_T_H/L, CANA_H/L, CANB_H/L, PED_H/L, LEV_H/L, R205, PDA/PDB SDA/SCL, I2C2 SDA/SCL, SAI_SCK, SAI_FS;
connector_board.py lines 15-16, 125-126; memory bus-b-termination; motor_ctrl.py M20; DS46176 FSCL row p.6.

---

### M23 -- USB is complete
VERDICT: FINDING (R41, hub back-feed, and the routed pairs); one decision missing (panel-port ESD position).

FINDINGS:
1. J7 / U35: R41 887k outside the TUSB321's 891-909 k RVBUS (M7 #1).
2. U37's upstream pull-up back-feeds the CM5's USB3-1-DP while the CM5 is off (M18 #3); U1's OTG_FS pull-up the same
   unless firmware gates it (M18 #4).
3. Panel ports J1/J2: the data clamps D2/D3 (USBA) and D12/D13 (USBB, LESD5L5.0CT1G) sit on USBx_DP/DM, i.e. on the BOARD
   side of FL3/FL4 (ACM2012 choke), and return to GND, while the VBUS TVS (D11/D15 SMBJ22A) is ahead of the power choke on
   Px_GND_J. M23: "The ESD clamp is at the connector, before anything else." Either move the data clamps to USBx_DP_J/DM_J
   (connector side, returned to Px_GND_J with the TVS) or record why behind the choke (the choke's impedance in the strike
   path is the usual argument) -- not recorded now.
4. On the placed board the quality run has hard A3 FAILs on every USB pair (fold20_a_s1 quality.json): GADGET_DP, FLASH_DP,
   HUB2_DP "carry no copper at all"; MCU_DM 6 vias (budget 4) vs MCU_DP 2, rails on different layer sets; USBB_DP/DM layer
   change without mate and without a GND via within 1 mm; SVC and USBA_J layer mismatches. M23's via / layer-change clause
   cannot be signed on this route.

What holds: J1/J2 sinks, Rd 5k1 on each CC (R73/R74, R78/R79) as DS46176 typical application; data to U17, not to the
AP33772S DP/DN; VBUS never driven out (LM74700 U18/U19 ideal diodes behind each port). J7: TUSB321 DRP (Rd unpowered, so a
PC powers a dead board), U44 USBLC6 flow-through at J7 ahead of U38, D25 SMF6.0A on SVC_VBUS; we source (U36) only while ID
is low, and U43 (EN = ID) is off then, so our 5 V never reaches VIN_BUS; C51 + R44 bleeder. D+ pull-ups internal (H743 OTG_FS,
CH334P), no series R (embedded PHYs). Clocks: OTG_FS 48 MHz from the 25 MHz HSE crystal through the PLL; hub 12 MHz crystal
Y2 (CH334P uses 12 MHz; CH334X 24). Data-role logic: U17 S = DATA_SEL (J1 at rest), U17 OE# and U38 S = FLASH_MODE (one owner
of the CM5 OTG pair at a time), U214 one-hot onto U209/U210/U213 (SCES602E function table: exactly one Y low).

CHECKED: netlist J1/J2/J7, FL3/FL4, D2/D3/D12/D13, U17, U38, U35, U36, U43, U44, U37, U214; quality.json A3 rows;
TUSB321 RVBUS row; CH334P pin table and feature list; DS46176 p.3 typical application (Rd 5.1k).

---

### M26 -- Signals named by direction land on the opposite direction
VERDICT: SIGN

SIGNATURE:
"UART: CM5 GPIO12 = UART4_TX (RP-008180-DS-8 Table 1 p.6; J201.31, Table 4) -> CM5_TX -> R230 -> MCU_RX -> U1.121 PA10
USART1_RX; U1.120 PA9 USART1_TX -> MCU_TX -> R231 -> CM5_RX -> J201.28 GPIO13 UART4_RX (DS12110 Table 9 LQFP176 rows).
CAN: U1.128 PH13 FDCAN1_TX -> U202.1 TXD; U202.4 RXD -> U1.129 PH14 FDCAN1_RX; U1.93 PB13 FDCAN2_TX -> U203.1 D; U203.4 R ->
U1.92 PB12 FDCAN2_RX (SLLSFS8 p.3, SLOS346 pin table). SWD: GPIO8 -> R315 -> PA14 SWCLK, GPIO9 <-> R316 <-> PA13 SWDIO. SPI
(pot, through U33 ISO7740 INB/C/D -> OUTB/C/D): PE11 POT_CS -> U10.7 CS, PE12 POT_SCK -> U10.9 CLK, PE14 POT_SDI -> U10.8
SDI. I2S: PF6 SAI4_SD_B -> U33 INA -> OUTA -> U3.14 DIN; U2.9 DOUT -> U32.11 IND (side-2 input) -> U32.6 OUTD -> PB2
SAI4_SD_A; PF7/PF8/PF9 MCLK/SCK/FS_B -> U32 INA-INC -> U2/U3 SCKI/SCK, BCK, LRCK. Optical lanes: SAI_SD1-5 are converter
outputs into PE6 SAI1_SD_A, PE3 SAI1_SD_B, PA0 SAI2_SD_B, PI6 SAI2_SD_A, PD1 SAI3_SD_A; SAI_SCK PE5 / SAI_FS PE4 out. I2C
pins: PB6/PB7 I2C1 SCL/SDA, PH7/PH8 I2C3 SCL/SDA, PF1/PF0 I2C2 SCL/SDA, each to the slave's like-named pin."

FINDINGS: none.

CHECKED: netlist nets listed; DS12110 Table 9 alternate-function rows for PA9/PA10/PH13/PH14/PB12/PB13/PB6/PB7/PH7/PF0/PF1/
PF6-PF9/PB2/PA0/PI6/PD1/PE3-PE6; RP-008180-DS-8 Table 1 and Table 4; ISO774x pinout per quality A4 (SLLSEP4K Table 4-1).

---

### M27 -- Nothing else loads a strap, boot or debug pin
VERDICT: FINDING (NRST's CM5 leg; one check to record)

FINDINGS:
1. NRST carries C54, R6, TP3 and R232 1k to CM5 GPIO25 -- an intentional controller, but with the CM5 off it is a pull
   toward a dead pad and can hold U1 in reset (~0.9 V vs VIL 0.99 V; M18 #1). Same fix as M18 #1.
2. (record) U1's ROM loader, once BOOT0 is raised, listens on more than USART1: optical.py's M27 already notes I2C2 PF0/PF1
   (0x4E? there; here U16 is at 0x40 -- no clash). Read ST AN2606's STM32H74x table for the loader's FDCAN1 (PH13/PH14 =
   bus A here, with the connector board's CH32V203 on it), SPI (SPI4 on PE11-PE14 = POT_CS/SCK, EN_PED_MCU, POT_SDI here)
   and USB (PA11/PA12 = the CM5 link) and record that none of them can take the loader away from the CM5's USART1 path.
   I have not read AN2606 (UNVERIFIED which pins the H74x loader uses).

What holds: BOOT0 = R7, R233 (CM5 GPIO19), TP6 only. SWDIO/SWCLK = TP1/TP2 and R316/R315 (the CM5 as SWD host) only; PA13/
PA14 used for nothing else; PB3 (JTDO) reused as OPT_EMIT is outside SWD. CM5 nRPIBOOT (J201.93) = Q217 drain + TP207 only;
PWR_Button = Q214 only. CH334P RESET#/PGANG: nothing (open). TUSB321 PORT open, CURRENT_MODE GND only. U214 A/B: R228/R229
and the CM5 GPIO4/7 only.

CHECKED: netlist NRST, MCU_BOOT0, SWDIO, SWCLK, CM5_nRPIBOOT, CM5_PWR_BUT, U37.13/14, U35.3/4, SEL_PED/SEL_LEV; optical.py
M27 text.

---

### M28 -- The pinout is that of the EXACT part placed
VERDICT: SIGN

SIGNATURE:
"Read against the maker's sheet for the LCSC code in fab.py, pad by pad against the netlist: STM32H743IIT6 C89597 (DS12110
Rev 10 Fig 9 p.59 + Table 9 LQFP176 column: 6 VBAT, 14/22/48/61/71/90/102/113/126/135/148/158 VSS, 15/23/36/49/62/72/82/91/
103/127/136/149/159/172 VDD, 29/30 PH0/PH1, 31 NRST, 37 VSSA, 38 VREF+, 39 VDDA, 81/125 VCAP, 114 VDD33USB, 120-123 PA9-PA12,
124 PA13, 137 PA14, 128/129 PH13/14, 166 BOOT0, 171 PDR_ON). TS3USB221RSER C130085 (SCDS220I p.3) and TS3USB221ARSER C128396
(SCDS277 p.3): 1 1D+ 2 1D- 3 2D+ 4 2D- 5 GND 6 OE 7 D- 8 D+ 9 S 10 VCC; U17/U38/U209/U213 straight, U210 both pairs on the
'-'/'+' swap consistently (LEV_H = D- carries FLASH_DP and CANB_H). TUSB321RWBR C139392 p.3. SN74LVC1G17DBVR C7836 (SCES351V
p.3: 1 NC 2 A 3 GND 4 Y 5 VCC). SN74LVC06APWR C7807 (SCAS596N p.1 PW). SN74LVC2G06DBVR C402162 (SCES307J p.3). TCAN3413
(SLLSFS8 p.3: 1 TXD 2 GND 3 VCC 4 RXD 5 VIO 6 CANL 7 CANH 8 STB). SN74LVC1G139DCTR C2653260 p.3 (Y0 = 7 open). CH334P C5373042,
SN65HVD230DR, USBLC6-2SC6 C7519: as quality A4 (read 2026-11-18/26)."

FINDINGS (notes, not blocking):
1. quality.json A4 for TS3USB221RSER still says "pairs crossed consistently" for U17 -- stale since de3e9eaf1 put U17 on the
   datasheet order; refresh the record.
2. fab.py codes AP33772SDKZ-13 as C50341643, which the datasheet tool returns as AP33772SDKZ-13-FA02 (DS46176 Rev 8-2): the
   FA02 adds GPIO (7) and VSEL (11) functions. Pinout identical; VSEL floating = 5 V default (Table 4) and GPIO's power-on
   register is all 0 (Table 14: OE 0, IE 0, no pulls), so both are benign -- but say in M28 which variant is ordered.
3. My own extraction of the CH334P QFN16 figure was garbled (Chinese PDF text); the U37 pinout rests on the 2026-11-18 A4
   read. A person should look at WCH V2.91 Figure 1-1 once.

CHECKED: as listed; netlist refs for each part; quality.json A4 records (scratchpad/mrev/dig_tools/a4.txt).

---

### M34 -- Levels and polarities right at both ends
VERDICT: FINDING (one datasheet conflict to resolve)

FINDINGS:
1. AP33772S I2C at 3.3 V: R80-R83 pull SDA/SCL to +3V3D. DS46176 (C50341643) Recommended Operating Conditions lists
   "VSCL, VSDA Input Voltage at SCL, SDA Pins 4.37 / 5.33 V", while the EC table gives VI2C_HI min 1.4 V / VI2C_LO max 0.4 V
   and "VI2CO SDA, SCL power supply range 4.85 V". Logically 3.3 V clears 1.4 V, but the ROC row read literally excludes a
   3.3 V bus. Resolve from Diodes' EVB/user guide (what rail its MCU header pulls to) or Diodes support, and record; if 5 V
   is really required a level shifter per bus is the change.
2. CM5 NRST leg polarity is fine; its LEVEL with the CM5 off is not (M18 #1).

What holds (signature text once #1 is recorded):
"All logic is 3.3 V CMOS both ends: U1 (VDD 3.3), U17/U38/U209/U210/U213 control at 3.3 V, U214/U39/U40/U41 VCC 3.3, U202
VIO 3.3 / U203 VCC 3.3, CM5 GPIO bank at 3.3 (GPIO_VREF = CM5_3V3), U16 3.3. 5 V into 3.3 V only where tolerated: AP33772S INT
via R123/R124 (3.63 V max into FT PD10/PD11), FLASH_SNS 3.0 V into the 5.5 V-tolerant LVC1G17. Active levels read in both
sheets: TS3USB221 OE# low = on (U17 off in flash: FLASH_MODE high; U38/U209/U210/U213 OE GND), S low = 1D (U17: J1; arms:
FLASH on 1D = S low from the '139's active-low Y); TPS2553 EN active high (U15 R88 down, U206/U211 100k up, U212 to IN);
TPS22918 ON high (R47 up, U41 clamps low in flash); TPS259470 EN/UVLO high (ID low = attached as source -> Q20 off -> EN
1.79 V); LM74700 U43 EN on ID (off while sourcing); TCAN3413 STB high = standby, held low; CM5 PWR_Button and nRPIBOOT
active low via open-drain Q214/Q217; LOW_PWR high -> Q215 holds EN5 low; BRAIN_EN high -> Q210. Every OD output has a pull-up
(INA_ALERT_N R91, OPT_FAULT_N R87, BUSB_FAULT_N R238, PWR_BTN R117, SVC_ID R42, U40/U41 lines). Diff pairs P to P: USB as
M28 (every hop D+ to D+ to the CM5's _P/DP pin); CAN H to H through U213/U209/U210 to J240 ways 3/1/29."

CHECKED: netlist nets above; DS46176 ROC/EC rows p.5-6; TS3USB221(A) truth tables; TPS259470 Table 6-1; TCAN3413 p.3/p.5;
TUSB321 ID description; RP-008180-DS-8 Table 4 (GPIO_VREF, PWR_Button 10k to 5 V, nRPIBOOT 10k to CM5_3.3V).

---

### M39 -- Unused pins treated as the datasheet says
VERDICT: SIGN

SIGNATURE:
"Quality 'unconnected' record read pin by pin. U1: 83 unused GPIO with no pad; RM0433 reset state is analog mode, and firmware
keeps them analog (ST AN4899's low-power treatment), as optical.py M39; no spare brought out (SWD + USART1 + the CM5 reach the
part); PC14/PC15 (LSE) open. U35 TUSB321: OUT1/OUT2/DIR/VCONN_FAULT are open-drain outputs, left open; PORT open = DRP by
the pin table. U37 CH334P: DS3/DS4 (pins 3-6) open, downstream ports with internal 15k pull-downs; RESET#/PGANG open on
internal pull-ups. U39 pin 1 is NC (SCES351V). U203 Vref is an output, open (SLOS346). U214 Y0 output open. U36/U221
TPS259470: FLT, AUXOFF open-drain outputs open, DVDT/ITIMER open = fastest / default (Table 6-1 permits). U33.7 / U34.7
are NC per SLLSEP4K / SLLSER9E. U13/U14 AP33772S: FLIP and LED (outputs) open; DP/DN unused (moisture sensing); NC pins
2/10/14/21 open; GPIO (FA02) powers up input-disabled, output-disabled, no pull (DS46176 Table 14: register 00h); VSEL
floating = 5 V (Table 4). J1/J2/J7 SBU A8/B8 open (USB 2.0). U5/U205/U212 PG/FAULT/CC/CDC open-drain or flag outputs open."

FINDINGS: none.

CHECKED: scratchpad/mrev/dig_tools/unc.txt (board.json quality.unconnected); netlist *_NC_* nets for U1, U13, U14, U35, U36,
U37, U39, U203, U214; DS46176 Tables 4 and 14; TPS259470 Table 6-1; TUSB321 pin table.
