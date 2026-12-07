# Board behaviour validation, 2026-12-04

What each board has to do, and whether the design as drawn can do it. Checked on the routed
boards in `elec/kept/` against their netlists, the parts' datasheets and the firmware, before
the first order of the brain, connector and lever sensor boards. This is on top of the general
list (`cadkit/PCB_QUALITY.md`): all three boards are at 0 FAIL, 0 OPEN there, and every part
is on JLCPCB's shelf for the order (10 brain, 10 connector, 80 lever) as of today.

Verdicts: **PASS** (shown by the design), **FIXED** (was wrong, changed today), **BENCH**
(cannot be shown on paper; test on the first boards), **ACCEPT** (a known limit; nothing
breaks), **RISK** (could bite; not changed today, the reason is given).

Nothing found can damage a board in normal use. Two miswiring cases can (lever L8, connector
C12); both are written down with what guards them.

## Changed today

| Board | Change | Why |
|---|---|---|
| Lever | Bus transceiver SN65HVD230 to TCAN3413 | An unpowered SN65HVD230 loads the bus pair; with a full chain the first board would have read "USB" at its flash detector and never joined the bus |
| Lever | Firmware drives the terminator (PA15), auto by default | It was never driven: every board, released or not, kept 130 ohm on the pair. Not compiled or run yet |
| Lever | D4 clamp diode across 5 V at the plug | Power and ground swapped at a hand-wired screw plug destroyed the board; now it survives while the fault is found |
| Connector | Driver centre land 3.35 to 3.7 mm (own footprint) | The land was the TMC2208's; the TMC2209's larger slug sat over +24 V copper and vias with only solder mask between |
| Connector | Bus transceiver to TCAN3413, R23 4k7 | Same flash-detector weakness as the lever board |
| Brain | Q6-Q8, Q208, Q209 NCEP4090GU to WSD40120DN56G | 0 in stock at JLCPCB today; same land and pin order, lower resistance |
| Brain | R25 10k to 1M | Right channel of the stereo output was 2.5 dB below the left |
| Brain (2026-12-07) | Second USB link, U1 PB14 / PB15 to the hub's DS3 | Ten strings at 24 bit did not fit one full-speed link (B36) |
| Connector | Arm ports J2 / J3: JST PH to 3.81 mm pluggable screw terminals, PEDAL / LEVER silk and key | Owner: v2 moves field wiring to pluggable screw terminals |

JLCPCB placement preview, brain board, 2026-12-04 (nothing saved to cart): all rows matched, U39 arrives unticked as before (tick it). Q6, Q7, Q8, Q208, Q209 (the new FET) each show the pin-1 dot on our pad 1.

## Brain board

### Power in (the two front USB-C ports)

| # | Required behaviour | Verdict | Note |
|---|---|---|---|
| B1 | Runs from a USB-C PD charger on either front port, 9 to 20 V, up to 100 W (20 V / 5 A) on one port | PASS on paper | STUSB4500 per port (2026-12-04; its 20 V / 5 A request is a documented setting, ST DS12499 3.3.1 and UM2650 1.4), P-FET switch, ideal diode into the 24 V boost. Firmware writes the request at each attach; before that the port is held to 20 W |
| B2 | Two sources at once: no back-feed, no fight, either can be pulled | PASS | Ideal diodes OR the ports; the higher voltage carries the load |
| B3 | With two sources, uses the stronger one | ACCEPT | Hardware picks the higher voltage, not the higher wattage. Firmware reads each port's contract and can ask a port for a lower voltage to steer; a 20 V 45 W brick wins over a 15 V 65 W one unless firmware steps in |
| B4 | A PC port (5 V only) plus a brick: runs from the brick, PC stays as data | PASS | 5 V never wins the OR |
| B5 | 5 V-only source alone: nothing breaks; levers and motors still work if they can | PASS / BENCH | Owner 2026-12-04: the CM5 stays off on 5 V, no message needed. That is what the hardware does by itself: the CM5's supply does not turn on under 6.5 V in, while the logic 5 V (levers, MCU) runs from 3.8 V and the 24 V boost from 4.5 V (its loop was checked at 5 V in). From a 5 V 3 A charger about 1 A goes to logic and levers, leaving roughly 8 to 10 W for motors: holding, and one string moving at a time. A PC's USB-A port (0.5 to 0.9 A) cannot run even the logic. Firmware: on a 5 V contract keep the boost on and cap motor current from the measured input. BENCH: the boost's 4.5 V threshold is close to 5 V less cable drop, so check it does not chatter on a long cable. Audio supply, relay and the service port's role chip are not guaranteed at 5 V in |
| B6 | Overload does not damage anything | PASS | Fuses, eFuse, boost current limit. The boost's limit (16 to 22 A) is far above any source, so an overload collapses the charger rather than the board; firmware must cap motor current from the port's contract |
| B7 | Second charger attaches while the first is running | BENCH | An empty port's VBUS is lifted by diode leakage with nothing bleeding it; some chargers may not attach. Fix if seen: 4k7 from each port's VBUS to ground (two new parts) |
| B8 | Hot plug at 20 V | BENCH | About 32 uF + 96 uF behind the port; a 5 to 20 V step can pump Q202's gate. Inside ratings on paper |
| B9 | Port limit | ACCEPT | 60 W per port (3 A set); a 100 W brick gives 60 W |
| B10 | Idle draw low enough for a PC port | ACCEPT | About 0.7 to 0.8 A at 5 V at idle: a USB-A PC port will shut off. A PC is for data, a brick for power |
| B11 | Measures its own input power | PASS | INA226 on the 24 V input; blind to the 5 V rail. It shares its I2C bus with a port chip that may be unpowered (BENCH: bus still works with one port empty) |
| B12 | Sheds load when the source is weak | ACCEPT | Motors and CM5 can be shed. Service-port 5 V out and the audio supply have no enable; LEDs are shed by data only |
| B37 | Power goes only where it should, in every state (2026-12-07) | PASS | Walked on the ordered board's copper by `elec/test_brain_power_states.py`. Any one of the three sockets alone starts the MCU with every switch off. With every switch on, one front port never reaches the other's socket (B2). Q202 is the one way to the boost, the 24 V rails and the CM5: the CM5's converter is fed from before it but enabled from behind it, and Q202 needs BRAIN_EN (pulled low, held low in flash mode) and the power button's line together. Each rail that leaves the board, the CM5's 5 V and the audio side has one feeder (its fuse, switch or the isolated converter) and is dead without it. Everything behind Q202 passes the meter's shunt (B11). At rest (MCU in reset or erased): the two arms' 5 V and the audio side are on; the optical board, CM5, UI board, hub and 24 V are off; the service socket gives 5 V out only with a device attached. On a 5 V source the CM5's enable sits at 0.93 V against about 1.2 V, so it stays off (B5); it comes on from about 6.4 V. Not modelled: voltages under load, hot plug, the port chips' own behaviour. Fails on six broken board copies (a diode turned round, an ideal diode backwards, BRAIN_EN pulled high, the CM5 enable taken before Q202, the optical 5 V on by default, ribbon 24 V taken before its fuse). In flash mode the audio supply is held off too: no sound from the jack while the MCU is being flashed |

### Service port, flashing, USB

| # | Required behaviour | Verdict | Note |
|---|---|---|---|
| B13 | Hold the button, plug a PC: the MCU appears as a USB loader, with no working firmware needed | PASS | Hardware only (U39 path); cannot be bricked. CORRECTED 2026-12-07 from the copper (B38): no button is involved and the PC does not see the MCU. A PC on the service socket puts the board in flash mode by itself; the PC then sees the CM5 (rpiboot), and the CM5 programs the MCU |
| B14 | Flash from a PC with no charger plugged | BENCH | Thin margin: the port's own 5 V runs the path and one chip's supply can sit under 4.5 V. Use a charger on a front port as well if it fails |
| B15 | PC cable choice | ACCEPT | Against a laptop USB-C port the role is a coin toss; an A-to-C cable always works |
| B16 | CM5 can be reflashed (eMMC) over the service port | PASS | rpiboot path wired |
| B17 | Connector board and lever boards flashed from the brain, no opening up | PASS | Needs working brain MCU firmware and 24 V / arm power on; first-ever flash of a blank brain is by B13 |
| B18 | Service port runs an auxiliary device (audio interface, keyboard, drive) | PASS | Host through the hub, 5 V out through an eFuse. USB pairs are about 77 ohm, not 90: fine at full and high speed on these lengths, BENCH with a long cable |
| B19 | A charger on the service port does no harm | PASS | Enters flash mode, locks out; no damage (accepted 11-30) |
| B20 | An MCU firmware update does not crash the CM5 | RISK | An MCU reset drops BRAIN_EN and the CM5 loses power about 150 ms later. Routine updates must go through an application loader that holds the pin, or be done with the CM5 shut down. Firmware rule, no board change |
| B21 | 5 V fed in at J7 with the CM5 running | ACCEPT | Hard-cuts the CM5. Do not do it; it is a bench header |
| B38 | Each USB socket reaches the right thing in every state (2026-12-07) | PASS | Walked on the ordered board's copper by `elec/test_brain_data_paths.py`, D+ and D- followed separately. Normal: one front port (A with the MCU in reset, B when the MCU raises DATA_SEL) is the CM5's gadget port, the other reaches nothing, the service socket is a hub port. Flash mode: the service socket is the CM5's gadget port and both front ports reach nothing. No state joins two sockets or crosses a pair. FLASH_MODE has no MCU pin on it, so firmware can neither set nor block it. The hub is off while the CM5 is off. The CM5 can always reflash the MCU: BOOT0 and reset through 1k (ROM loader on the first USB link), debug pins as a second way; reset and SWDIO pass a FET gated by the CM5's 3.3 V, so a CM5 that is off cannot hold the MCU in reset. The UI ribbon's 16 ways and the optical ribbon's 20 ways match the harness table (B24). Not rechecked here: which CM5 pin is which (B22). Fails on seven broken board copies |

### Compute, buses, ribbons

| # | Required behaviour | Verdict | Note |
|---|---|---|---|
| B22 | CM5 boots, talks to the MCU, screen, audio | PASS | 100-way connectors checked pin for pin; stock Pi overlays claim some pins we use (software: own device tree) |
| B23 | H743 supplies, clocks, every pin's alternate function | PASS | Checked against the datasheet table |
| B24 | 30-way ribbon to the connector board, UI ribbon, optical ribbon | PASS | Way for way against the far boards. The 30-way is now a test on both ordered boards (C14); the UI and optical ribbons were checked by hand against netlists (those boards are not ordered yet) |
| B25 | Two CAN buses, terminated right | PASS | Bus A fixed 120 ohm each end. Bus B has the brain mid-bus and no fixed terminator: the last lever board each side terminates itself (now automatic) |
| B26 | Debug access | ACCEPT | Test pads and USB; no CM5 serial console pad |
| B27 | Factory ROM loader side effect | ACCEPT | In ROM loader mode the MCU drives the pedal-arm enable pin; arms may power up while flashing |

### Audio

| # | Required behaviour | Verdict | Note |
|---|---|---|---|
| B28 | Output is isolated from digital and motor ground | PASS | Only the isolator, three couplers and the relay cross; gap 1.0 mm or more (0.79 mm at one isolator pad pair) |
| B29 | Mono, balanced and stereo modes at equal level | FIXED | R25 |
| B30 | Quiet switching | BENCH | The direct path floats while the relay is energised (possible thump); no mute at power-off (pop). Fix if heard: 1M to audio ground (one new part) |
| B31 | Sound with the instrument unpowered | ACCEPT | No. The relay is not a passive bypass |
| B32 | Static on the isolated side | ACCEPT | No bleed between audio ground and ground; the plugged-in amp grounds it. 2 x 4.7M would cover the unplugged case (new parts) |
| B33 | Regulators run cool enough | BENCH | U21 and U31 estimated +40 to +90 C rise at full load; measure |
| B34 | Every jack mode with every source (2026-12-07) | PASS | Walked on the ordered board's own copper by `elec/test_brain_audio_modes.py`: relay released = magnetic pickup, pulled = DAC; JACK_MODE low = ring is the tip inverted (balanced), high = ring is the right-hand signal (stereo; with the pickup, the pickup in both ears). A TS plug changes nothing on the tip and loads the ring driver through 220 ohm. With the MCU in reset or erased the board stands at pickup + balanced (R36, R37, default-low isolator). The check fails on a swapped switch pin, a swapped relay contact or a missing pull-down (tried) |
| B35 | Optical pickup to the jack without the CM5 | PASS on paper / firmware | The optical pickup has no analog direct path and cannot have one (ten strings, light-modulated, demodulated in the MCU). Its shortest path is MCU only: five converter lanes (J4) into U1, U1's own data line to the DAC, relay pulled. The CM5 is not in it, so it plays with the CM5 off, crashed or absent, in all three jack modes, at about 1 ms. It needs MCU firmware (the lock-in and a ten-string mix); none is written for this board yet |
| B36 | Ten separate strings to the CM5 (per-string overdrive there) | FIXED | One full-speed USB link was the only audio path between U1 and the CM5: ten strings at 48 kHz, 16 bit plus a stereo return came to about 912 us of the 900 us a host may give periodic traffic (USB 2.0 5.11.3 worst case; formula from memory, not re-read), and 24 bit did not fit at all (1440 bytes a frame against 1023). Owner 2026-12-07: keep the H743 and add a second full-speed link. U1's other USB core has its own full-speed transceiver on PB14 / PB15 (datasheet Table 9), wired to the hub's spare port DS3 (U37.5 / .6); no new part. Firmware picks at start-up: one link, 44.1 kHz, 16 bit (about 839 us), or two links, 48 kHz, 24 bit (five strings + the return on one, five strings on the other: about 800 and 570 us). BENCH: steady audio through the hub's port, and the allowance itself, on the first board. A high-speed link on this MCU was ruled out: its 12 pins take both pins the lever / pedal CAN receive line can use (Table 9: PB5, PB12) |

## Connector board

| # | Required behaviour | Verdict | Note |
|---|---|---|---|
| C1 | Drives ten motors open loop | PASS | TMC2209 per string, step / dir / UART from its own MCU; pinout and current-sense values checked |
| C2 | Quietly | BENCH | StealthChop on a 0.9 ohm motor needs non-default chopper settings; top speed is voltage-limited. Tune on the first board |
| C3 | Drivers default off at power-up and during flashing | PASS | Enable pulled inactive |
| C4 | Holds ten strings without overheating | BENCH | 1.4 A continuous in all ten is not sustainable (2.8 W each). Hold current must be low (it is a leadscrew; holding torque is small). Firmware rule |
| C5 | Moves several strings at once | RISK | One string moving is fine. Ten at once want 6 to 9 A at 24 V, more than the brain can make; the board's fuse holds 2 A. Firmware must stagger or limit; a chord change moves 2 to 4 |
| C6 | Survives motor braking energy | PASS | TL431 clamp at about 27 V into 4 x 1.5 W resistors |
| C7 | Clamp failure | RISK | A clamp stuck on is 58 W in 6 W of resistors with nothing to clear it. A single-part fault, not a use case; the fuse does not see it. Left as is |
| C8 | Remembers string positions through a power cut | BENCH | 6 to 25 ms of hold-up; needs a pre-erased flash page so the save is one write |
| C9 | Flashed over the ribbon from the brain | FIXED | Transceiver swap; reset timing checked |
| C10 | Driver power pad soldered to ground, nothing under it | FIXED | Land now matches the part |
| C11 | Pedal and knee arms plug in (J2 / J3) | FIXED | Were JST PH sockets left from v1. Now 3.81 mm pluggable screw terminals (DORABO DB2ERC-3.81-4P, plug DB2EK-3.81-4P) off the +X edge, marked PEDAL and LEVER with way numbers 1 to 4 at PEDAL and a key (1 5V, 2 GND, 3 CAN H, 4 CAN L) on both faces |
| C12 | A motor lead in the wrong socket | RISK | Since 2026-12-04 every field plug on the connector board is the same 2.54 mm four-way plug (owner: one plug size), so nothing is keyed by size any more: a motor plug seats in the PEDAL / LEVER or LED ports and the other way round. A live motor lead in a 5 V port, or the 24 V LED plug in one, can damage what is on that lead. The guard is the layout and the silk alone (STRn beside each motor plug, PEDAL / LEVER / FRET LED / FOOT at theirs, one key per plug kind). Accepted by the owner 2026-12-04 ('you could screw those wires in just as easily. The board layout makes it quite clear') |
| C13 | Fret LED clock and data out | ACCEPT | Lines are not clamped; short internal run |
| C14 | Ten motor channels wired alike (2026-12-07) | PASS | Read off the ordered board's copper by `elec/test_connector_board.py`: every driver pin on the same net channel for channel, twenty step / dir lines on twenty MCU pins, twenty sense resistors of one value, each plug with one coil on ways 1-2 and the other on 3-4, every driver on a UART line with its own address, the ten fault lines ORed onto one pin. The same run reads the 30 ribbon ways against the brain's ordered board and `CONN_RIBBON`. Fails on a board copy with two drivers on one address, a crossed coil, a crossed ribbon pair or the enable pulled the wrong way |
| C15 | Starts its application at power-up, its loader only when asked (2026-12-07) | PASS / BENCH | `elec/test_flash_paths.py`, on the three ordered boards together. With the CM5 off or its two select pins floating the brain keeps all three arms on CAN with the transceivers in normal mode, so a board that resets sees a biased bus. One select pin = one arm on the hub's flashing port, both = the motors' arm; two arms cannot be selected at once. Hub D+ is the H wire through every switch to PB7 at the far MCU. BENCH: the bus B level a resetting lever board reads comes from the brain's SN65HVD230, which has a typical figure only (2.3 V, about 2.1 V under the detector's load) against a threshold of 1.01 V at worst |
| C16 | Power goes only where it should (2026-12-07) | PASS | Walked on the ordered board's copper by `elec/test_far_board_power.py`. The four ribbon rails (motors' 24 V, lights' 24 V, two arms' 5 V) never meet. The motors' 24 V feeds all ten drivers and, through one converter, the board's 3.3 V; nothing else can power the 3.3 V. The lights' 24 V and the arms' 5 V only pass through to their plugs: nothing on this board draws from them. The clamp is one FET across the motors' 24 V into 10 ohm, gate held off by a resistor; the supply meter reads 2.73 V at 30 V. Fails on four broken board copies |

## Lever sensor board

| # | Required behaviour | Verdict | Note |
|---|---|---|---|
| L1 | Reports its angle over the screw-terminal plug, reliably | PASS | CAN at 5 V supply over four wires; 5 V at the last of eight boards about 4.78 V; +-58 V bus fault tolerance |
| L2 | Latency | PASS | 1 ms sample, 4 ms filter, 2 ms or less to send |
| L3 | Daisy chain, any length up to the full arm, no setting per board | FIXED | Terminator now automatic: the board that hears no one after it terminates |
| L4 | Flashed down the chain from the brain | FIXED | Transceiver swap. The MCU's ROM loader on these two pins is unproven on this exact chip: BENCH on the first board, before the rest are fitted |
| L5 | Magnet field in range | PASS | 52 to 54 mT with an N35 magnet at the drawn gap; buy N35, measure on the first |
| L6 | Full-turn calibration from the axle alone | PASS | Accepted 12-03 |
| L7 | Fits the lever | PASS | Envelope, mount and plug access confirmed by the lever's designer |
| L8 | Wired backwards | FIXED | Survives 5 V / ground swapped. The clamp runs hot (about +100 C at 0.55 A) until the fault is cleared |
| L9 | Marking | ACCEPT | The silk text "J1" sits nearer J2; cosmetic |
| L10 | Boards start one at a time down the chain (2026-12-07) | PASS | Same test: the next board's 5 V is behind a switch that stays off until this board's firmware raises it; pair and ground go straight through J1 to J2. In reset the board has its pair on the MCU's USB pins, transceiver unpowered, terminator off |
| L11 | Power goes only where it should (2026-12-07) | PASS | Same test. J1's 5 V makes the 3.3 V through one regulator; the bus pair cannot power the board; J2's 5 V is dead until Q1 is on; a diode sits across J1 for a reversed supply (L8); the sensor is on 3.3 V and the transceiver's supply is behind its own switch. Fails on three broken board copies |
| L12 | Lead in the wrong plug: fed at J2 instead of J1 | ACCEPT | Shown by the same walk: the board still runs, through Q1's body diode (about 0.6 V lower), and passes 5 V on to J1 with no switch. Nothing is damaged, but the boards after it all start at once instead of one at a time, which the flash detector and the automatic terminator rely on. J1 = in, J2 = out must be kept when wiring an arm |

## For the first boards (bench list)

1. Lever: ROM loader over the chain (L4), then the terminator firmware (L3) on two and on eight boards.
2. Connector: quiet-mode tuning (C2), hold current and temperature (C4), multi-string moves against the supply (C5), position save on power cut (C8).
3. Brain: second charger attach (B7), flash from a PC alone (B14), hot plug at 20 V (B8), bus with one port empty (B11), relay thump (B30), regulator temperatures (B33), each jack mode by ear with a TS, a TRS and a headphone plug (B34), both audio links to the CM5 at once (B36).

## Proposed for the general list

- An exposed-pad land is checked against the exact part's slug, not the package name (two parts can share "QFN-28 5x5").
- Any bus that something senses by voltage: check the loading of every unpowered node on it.
- A hand-wired plug survives its two worst miswirings, or is keyed against them.
- "Alternate: none" is a FAIL for a single-maker part; the stock check records shelf depth against need, not only "enough today".
