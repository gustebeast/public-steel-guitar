# Installation notes

Raw material for the eventual **installation document**. Record here every step an
assembler needs that the CAD can't show — an order, a compound, a setting, a check.
The final document will be written from these notes, so each note says what to do,
where it applies, which part names it touches (as `build.py` / the assembly names
them), and **why**. The why is what lets the final document be reordered or trimmed
safely.

Group notes by subassembly. Add to the end of a group; don't renumber old notes.

Sections headed **— v1, historical** describe the v1 belt-drive instrument (git tag
`v1-instrument`): its levers, pedals, legs, belt clamps and harness are not in the current
model (lead, 2026-11-17). They stay as the record until their redesigns replace them.

---

## Knee levers and foot pedals (feel cartridges) — v1, historical

Every knee lever and foot pedal carries two identical cartridges: MAIN and
HALF-STOP. Hardware per cartridge: one Ø10 × 30 die spring, two M4 heat-set
inserts, two M4 × 10 button-head screws (TENSION and POSITION), and two M3 DIN 9021
washers (the spring seat, and the position stop in the housing). Everything here
turns on the 2.5 mm hex key. See `BOM.md` and
`knee_lever.py` (`feel_dummies`).

### KL-1 — Threadlock the POSITION screws

- **Where:** `<lane>_position_screw`, the upper of the two screws in each
  cartridge's back wall. Both lanes (`main_`, `half_stop_`), on every knee lever
  and pedal.
- **What:** a reusable, **plastic-safe** thread locker: **Vibra-Tite VC-3**, or an
  equivalent pre-applied nylon-patch screw. Apply it to the screw's threads,
  then thread the screw into the cartridge's insert **before** the cartridge goes
  into its housing pocket (see KL-3). The head faces out of the cartridge's back
  face.
- **Why:** this screw is the cartridge's X stop: how far its head stands off the
  cartridge sets where the follower meets the lever, which is the rest bias on MAIN
  and the engagement angle on HALF-STOP. The HALF-STOP cartridge carries **no load
  at rest**, because its follower is off the lobe until 15°. So nothing clamps its
  position screw, and vibration can walk it and slowly move the engagement point.
  VC-3 resists that while staying adjustable: the 2.5 hex key still turns it
  through the key way in the housing's back face.
- **Don't** use an anaerobic threadlocker (the Loctite 2xx family) here. The
  insert is brass, but any liquid that wicks onto the printed PETG-GF / PCTG can
  stress-craze it.
- **Not needed** on the TENSION screw: the spring loads it permanently, and that
  friction holds it.

### KL-3 — Cartridge order: washer, position screw, cartridge, then the tension screw

- **Where:** each feel cartridge and its housing pocket, every knee lever and pedal.
- **Do, in this order:**
  1. **Position washer first.** Push the 2.5 key in through the small (Ø3.4) key way
     in the housing's back face until it shows in the pocket, hang the washer on it,
     and draw the key back: the washer rides it down into the recess at the back of
     the pocket. It cannot be fitted once the cartridge is in.
  2. **Position screw into the cartridge**, upper insert, head out (KL-1). Leave the
     head about 1.6 mm off the cartridge's back face for a first setting. Its head
     is too big for the key way, so it also has to be in before the cartridge.
  3. **Slide the cartridge in** from the front until the position head lands on the
     washer.
  4. **Tension screw last**, from behind, through the large (Ø8.4) way in the back
     face into the lower insert. Run it in until its end just meets the spring's
     seat washer; that is zero preload.
- **Why:** the position head sits in a recess in the housing's rear wall with the
  washer under it, so both are trapped by the cartridge. The tension screw is the
  only one of the four parts that can go in, or come out, with the lever assembled.
- **Range:** the tension screw has **4.2 mm** of travel, from its end flush with the
  cartridge wall to its head down on the cartridge. Stop when the head lands; forcing
  it further only strips the insert.

### KL-4 — The axle stack: +Y bearing pressed, spring and −Y bearing slid in, screw fully tight

- **Where:** the horizontal knee levers (LKL, LKR, RKL, RKR; the vertical lever and the pedals
  are still the old stack: KL-4b). `kl_bearing_0/1`, the
  **preload spring** (McMaster 9714K29 wave disc spring, Ø11.7 × Ø15.4, the thin wavy steel
  ring), the two printed spacers — **`kl_spacer_sprung_n` (3.6 thick) on −Y,
  `kl_spacer_sprung` (2.0) on +Y** — `kl_axle_sprung`, and the M4 × 10 button + **Ø9**
  washer in the axle's −Y tip.
- **Do:**
  1. Press the **+Y** 688 in from the housing's +Y face until its outer race stops on the
     printed shoulder inside the seat (a light press). The inner race must still turn with
     a finger.
  2. Drop the **spring** into the **−Y** seat, flat against the shoulder at its bottom.
  3. Slide the **−Y** 688 in after it, by hand, until it rests on the spring. This seat is a
     SLIDING fit on purpose — do not press it home; the spring has to be able to move it.
  4. Put the lever in its room. Hold the 3.6 spacer against its −Y face and the 2.0 spacer
     against its +Y face, centred on the axle hole.
  5. Slide the axle in from +Y, through the +Y bearing, spacer, lever, spacer and −Y
     bearing, until its land is home on the +Y inner race.
  6. Washer on the screw, drive it into the axle's −Y tip, **holding the lever arm**, not
     the magnet cap. The first fit forms the thread. **Tighten it fully** (firm with the
     2.5 key held by its short arm): as it comes tight it pulls the −Y bearing in against
     the spring, and that is all it does to the bearings.
- **Check:** the lever swings freely with **no Y play at all** — push it ±Y and it should
  not move. The −Y bearing ends flush with the housing's −Y face, give or take the stack's
  print error.
- **Why:** the screw clamps land, inner races, spacers and lever into one turning unit. The
  spring pushes the −Y outer race outboard, which holds that unit hard against the +Y
  shoulder: zero play, at about 9 N of preload the spring sets — however tight the screw is.
  Print error in the stack (±0.15) only changes how far the spring is squeezed. The +Y
  bearing is the hard stop, so the magnet's air gap does not depend on the print. A hard
  +Y shove on the lever can squeeze the spring and move the lever toward the board by at
  most 0.6 (the air gap is 1.5); it springs straight back.
- **Don't** swap the two spacers (they only fit one way round anyway: the 3.6 one reaches
  through two shoulders), leave the spring out (the lever then floats ~0.8 in Y), or use a
  larger washer: anything over Ø9.6 reaches the bearing's shield and rubs.

### KL-4b — The OLD axle stack (vertical lever and pedals): bearings to their shoulders, spacers in, screw clamps the races

- **Where:** the vertical lever and the pedals, until they take KL-4's spring. `kl_bearing_0/1`,
  the two printed `kl_spacer`s, `kl_axle`, and the M4 × 10 button + **Ø9** washer in the
  axle's −Y tip.
- **Do:**
  1. Press each 688 in from the housing's OUTSIDE face until its outer race stops on the
     printed shoulder inside the seat. The shoulder only holds the outer race; the inner
     race must still turn with a finger.
  2. Put the lever in its room. Hold a spacer against each of its flat faces, centred
     on the axle hole (they sit inside the shoulder openings, against the inner races).
  3. Slide the axle in from +Y, through the +Y bearing, spacer, lever, spacer and −Y
     bearing, until its land is home on the +Y inner race.
  4. Washer on the screw, drive it into the axle's −Y tip. **Hold the lever arm**, not
     the magnet cap, to take the torque. The first fit forms the thread: firm, steady
     turns, and stop when the washer is tight on the −Y inner race.
- **Check:** the lever swings freely (the races turn, nothing rubs) and has no Y play
  you can feel. If it stiffens as the screw comes tight, a spacer is off-centre or a
  bearing is not home on its shoulder.
- **Why:** the screw clamps land, inner races, spacers and lever into one turning unit,
  and the two shoulders hold that unit in Y, so neither the lever nor a bearing can walk
  (and the magnet can't reach the board). The housing is not in the clamp, so a tight
  screw cannot preload the bearings. It replaces the M2 grub that used to go through
  the lever's hub.
- **Don't** substitute a larger washer: anything over Ø9.6 reaches the bearing's
  shield and rubs.

## Belt clamps: put each one together insert, screw, then B — v1, historical

- **Where:** every belt-tension clamp (`belt_tensioner_half_a` / `_b`), before it goes on a belt.
- **Do:** 1. drop the M3 insert into half B's side pocket (the U in its +y face), from the side,
  by hand -- it is not heat-set. 2. Drop the M3 x 12 socket head into half A from A's TOP face:
  head into the window, shank into the seat's slot. 3. Slide B onto A along the rails until the screw's tip meets B's bore, and start the
  thread with the 2.5 ball end through the key bore.
- **Why:** the screw is 15 long and A's window 6.4, so it cannot be fed in along its axis; it
  drops in sideways. Once B is on, B's rail covers the slot and A's rail covers the insert's
  pocket, so each half's rail is what keeps the other's part in.

## Belt clamps: splice each one with the nut ON THE CEILING, 5 mm off the pulley — v1, historical

- **Where:** every string's belt-tension clamp (`belt_tensioner_*`), all ten belts.
- **Do:** run the string's nut UP until it stops against the endplate ceiling (the hard top
  stop, and the restringing position). Then splice the clamp onto the belt **5 mm from the
  pulley it has just been travelling toward**, and within **two teeth (4 mm)** of that
  mark: the belt is cut to a tooth count, so count teeth rather than measure. From there the nut's whole travel carries the
  clamp away from that pulley and stops it about 5 mm short of the other one on string 10.
- **Why:** the clamp is part of the belt and moves 14 mm for every 1 mm of nut travel. The
  nut's travel (8.35 mm, ceiling to floor) has the clamp on the SHORTEST belt (string 10)
  use 116.9 of the 131.8 mm it has between pulleys (the clamp is 51.2 long). A clamp
  spliced two teeth past its mark still ends 6 mm short of the far pulley on string 10. The 5 mm gap at this end is yours to set, and where the clamp sits is set here, by hand. Splice it at the wrong end, or
  with the nut somewhere in mid-travel, and it reaches a pulley before the nut reaches its stop.
- **Strings 1-8 are forgiving** (their belts are longer; string 9 has about 15 mm per end),
  but use the same rule everywhere so there is one procedure.
- **Restringing:** always wrap a new string with the nut on the ceiling. Pull it as tight by
  hand as you can: every tenth of open tension taken up by hand is 0.4 mm of travel kept
  for raising pitch. A string wrapped slack and left to break in reaches about 3.4 semitones
  above open; re-wrapped after break-in it reaches 4 with room over.
- **Which run, and which end:** odd strings (near row, the high belt plane) take the clamp on
  the **upper** run of the belt, 5 mm off the **screw** pulley; even strings (far row) on the
  **lower** run, 5 mm off the **motor** pulley. That is the same rule as above, spelled out:
  with the nut on the ceiling those are the pulleys each clamp has been travelling toward.
  The assembly model is drawn in exactly this state. **Check it on the first string:** run
  the nut down a little and the clamp must move AWAY from the pulley it was set beside. If
  it moves toward it, stop: the clamp belongs at the other end of that run.
- **This assumes a RIGHT-HAND leadscrew**, which is the stock part and what the BOM asks for.
  A left-hand screw reverses every belt: odd strings would start at the motor end and even
  strings at the screw end, and strings 2, 4, 6 and 8 would then sit inside the 16-20 mm
  beside their screw pulleys where the clamp meets the next string's pulley. The model
  follows `dimensions.SCREW_HAND`; if the hand ever changes, change it there, rebuild, and
  re-run `tools/clamp_range.py` before trusting any of this.
- **Why the run and the end matter:** neighbouring clamps pass close near the screws, and a
  clamp on the wrong run, or started from the wrong end, can meet its neighbour or a
  neighbour's pulley (`tools/clamp_range.py`, `docs/belt-clamp-travel.md`).
- **Which way round:** the belt's teeth face the INSIDE of its loop and the clamp's ribs are
  on that side, so the key channel in half A ends up on the OUTSIDE of the loop. If the
  channel faces into the loop, the clamp is upside down.
- **Fitting it:** push one cut end of the belt SIDEWAYS into half A's slot until it is in
  past the slot's mouth and against the slot's inner end, teeth between the ribs. Do the
  same with the other end in half B: its slot opens on the opposite face. Drop the M3
  insert into the side pocket in half B. Slide the halves together end to end: each half's
  channel rail runs over the other half's slot mouth and hooks its two lips, which is what
  keeps the belt in and the slot from opening. Then run the M3 × 12 in through half A.
- **Tensioning:** the screw's head faces the belt, so use the BALL END of the 2.5 mm key,
  laid down the channel in the back of half A at about 25° to the belt. The halves start
  4 mm apart and each turn closes them 0.5 mm. If they meet before the belt is tight,
  move one end of the belt one tooth (2 mm) further into its slot and start again.
- **Cut length:** each belt is cut to a count of WHOLE TEETH, and the build prints the ten counts
  (`src.build.geometry_report`, from `belt_tensioner.belt_fit`): 574, 553, 485, 464, 395,
  374, 306, 285, 216, 196 teeth for strings 1 to 10 (391.4 mm for string 10). Cut each end
  FLUSH BESIDE its last tooth, in the land, not through the tooth (2026-11-05: a whole end
  tooth grips better, and it is the easier cut). Clamps printed before 2026-11-05 were drawn
  for a cut through the end tooth; reprint them with the belts. At that count the halves stand 2 to 4 mm apart with the belt tight, which leaves
  the screw at least 2 mm more to close. ⚠ The counts are the model's: neither the pitch
  line under tension nor the choice of the longer of the two counts that fit has been
  tried on a bench.

## Leadscrew nuts: LOOK at the top edge of each string ear hole

- **Where:** every H-nut (`nut_*`), the ear the string passes through (the ear WITHOUT the
  guide rod), top face.
- **Do:** run a fingernail round that hole's top edge. If it is smooth, do nothing. Only if
  it catches (a raised burr from drilling) knock the burr off with a twist of a larger drill
  bit held in the fingers. This is an inspection, not a machining step.
- **Why:** the ball end seats centred under a Ø3.5 hole and the string leans 9-13° toward the
  bridge bearing, so a string heavier than about .030 bears on the hole's top rim on the
  bearing side. That is an ordinary break point (every ball-end anchor has one), but a burr
  there would cut a wound string.

## Guide rods go in BEFORE the optical pickup board

- **Do:** seat all five near-row guide rods (strings 1, 3, 5, 7, 9) in their endplate
  bores before the optical board is fitted.
- **Why:** the board is an O rather than a C -- its sensing strip runs +X across the
  endplate block to give the digital nets a path that does not cross the analog strip --
  and that band passes straight over the near-row bores. The rods are Ø3.5 x 29.8 stock
  needle rollers and stand 5.75 mm short of the board when seated (z 6.45 against 12.20).
  Press every rod down until it stops on its socket floor, then drop one printed ROD PLUG
  (Ø3.2 x 5.6) down each bore on top of it -- all ten bores, both rows. The plug fills the bore
  to 0.15 under the board, so the board is what holds the rod down. A plug that stands
  proud of the endplate means its rod is not home: the board will not seat on it.
- **Ream the nut ears first:** run a 9/64" reamer (McMaster 2995A116) through BOTH ears of
  all ten H-nuts, by hand in a tap wrench, and blow the brass out. As bought the ears are
  Ø3.5 (measured 2026-10-16) -- line-to-line on a 3.490-3.500 roller, i.e. it binds or
  stick-slips. Reamed (3.572-3.576) the roller must slide through under its own weight
  with no felt play; that 0.07-0.09 clearance is 0.6-0.75 cent of backlash, which the
  firmware can take out. Ream both ears so no nut can go in the wrong way round.
- **The alternative was measured and is worse.** Ø3.9 access holes in the band let the
  rods go in afterwards, and they neck it to 1.40 mm at five points -- about three traces
  past each rod. Fitting the rods first buys the band its full 5.35 mm for its whole
  length, which is most of the reason the band exists.
- **Not an issue for the far row** (strings 2, 4, 6, 8, 10, at x +20.0): the board does
  not reach them.

## Motors: wire the screw terminals on the bench, with a 2.0 mm flat blade (2026-10-20)

The SERVO42D's power and CAN go into its OWN screw terminals, not a plug: the green 6-way on
one side of the driver (V+, GND) and the green 5-way on the other (CANH, CANL). Wires enter
from the SIDE of each block and the slotted screws are turned from the BACK. A 2.0 x 0.4 mm
flat blade fits the screw wells; a wider blade does not reach the screw. This is the one job
on the instrument the 2.5 mm key does not do (see BOM, Tools).

* Ferrule every stripped end before it goes in, and tug each one after tightening.
* The blue 4-way on the top edge carries the motor's own coil lead and comes wired from the
  factory: leave it alone. If it has been undone, the order from -X to +X (from behind,
  left to right) is red, black, blue, green.
* Fold each wire flat against the block at a right angle, right where its insulation ends
  (bare wire in the terminal, the bend at the insulation), so nothing stands past the motor's
  square. 22 AWG folds this way cleanly (user, 2026-10-20).
* Wire the motor on the bench, then lower it into its bay with the wires on. Beside each
  green block the bay's side wall is cut down below the block -- both sides and the back
  wall stand 11.2 -- so the folded wires clear it (docs/servo42d-fit.md).
* Then its tee: the seat has a 45 deg lip over the board's FAR end (the end away from the
  ear). Tilt the board, slide that edge under the lip, lay the ear down onto the post and run
  the M4 x 10 in through the ear. Dropped in flat it will not go; out, it comes ear-first.
  The lip is what stops the board's far end lifting off the motor (coupon, user 2026-10-20).
* **The tee's soldered tails must never touch the motor's metal faceplate** (user, 2026-11-03:
  they shorted every pin on a bench seat). The seat now holds the board 2.4 mm further +Y, so
  the tail row stands about 1.8 mm off the faceplate. Before the M4 goes in, look along the
  board's underside at the faceplate: you should see air between the solder and the metal. If
  a joint has a big blob, trim or reflow it smaller rather than forcing the board down. On a
  seat printed before this change, a strip of Kapton tape over the faceplate's top edge is the
  stop-gap.

## Motors: cut each shaft to length BEFORE its pulley goes on (2026-10-29)

The SERVO42D's shaft comes 21.5 mm long off the faceplate. The instrument uses it only to the
pulley's outer face (`components.MOTOR_SHAFT_CUT_L`, 11.5: the end of the flat plus the 8 mm
pulley), and the motors sit closer to their belts for it. Cut every motor once, on the bench, with the printed jig
(`tools/motor_shaft_saw_jig.step`), one Quick-Grip and the 6927A16 hacksaw blade. It works like
the leadscrew saw jig, with no cap: the motor is square, so the clamp's soft pad goes straight on
it. Nothing screws into the motor.

1. Set the jig on the table near the edge, so the clamp's lower jaw reaches under it.
2. Drop the motor into the jig's bay: driver cover down, shaft onto the cradle. It is the
   chassis bay's own shape, so it goes in only one way.
3. Push the motor forward until its faceplate sits on the lip. The cut is measured from that
   lip.
4. Clamp the Quick-Grip's pad on the motor's top (the driver's cover) and its other jaw under the
   table, and squeeze. The stack is motor, jig, table.
5. Saw down the slot. It has a wall on both sides of the blade, and its motor-side face is the
   cut line, so the stub can only come out long, never short. Nothing holds the shaft from
   turning but the motor's detent: if it turns under the blade, hold the offcut end past the
   slot with a finger.
6. Before unclamping, pick every filing off the slot, the cradle and the stub's end with a
   magnet, and off the faceplate round the boss -- the jig no longer covers it.
7. Undo the clamp, lift the motor out.
8. File the cut end back to `MOTOR_SHAFT_CUT_L` (11.5) and square -- once the pulley is on, the end is
   flush with the pulley's outer face -- then add a small 45° chamfer all round, so the
   pulley's bore starts on it without shaving plastic. Wipe the stub and check the faceplate
   round the boss for filings.
9. Drop in the next motor (step 2). The jig stays where it is; only the clamp comes off.

## Motors: push each pulley on to the end of the shaft's flat (2026-10-28) — v1, historical

* The pulley's bore is a D the whole way through: line its flat up with the shaft's flat and
  push it on until it stops. It stops where the shaft's flat ends and the round part starts,
  and that is its place -- no shim, no gauge. The cut shaft's end is then flush with the
  pulley's outer face; if it stands proud, file it flush.
* The pulley is symmetric (a sharp 45° flange each side, no hub), so it goes on either way
  round -- only the D has to line up.
* It seats where the flat starts, 3.5 mm off the faceplate (the bought shaft's flat is 18 mm
  of its 21.5, dimensions.MOTOR_SHAFT_FLAT_L), its sharp flange edge 1.5 off the motor's boss. If a motor's flat differs, the pulley's place moves
  with it: measure it and the pulley gets re-drawn.

## Motor tees: ONE switch ON, nine OFF — v1, historical

Every motor tee carries a 120 ohm terminator behind a small slide switch marked TERM
(SW1, in the strip behind the connectors). The boards arrive with it OFF. Slide it to ON
on **one** tee only: the last one on the trunk, furthest along the cable from the motor
board. A toothpick or a small screwdriver moves it; the switch body prints ON at the end
that closes it. No solder, and it can be reached with every plug in.

Check before the first power-up: 60 ohm between CAN_H and CAN_L on any tee's tails with
the power off. 120 means no tee is ON; 40 means two are, or a motor's own terminator
jumper is fitted (leave those off).

## Control boards first power-up (motor_ctrl, output_panel, lever sensors)

Companion: `docs/board-bringup-diagnostics.md` (what each step can and cannot tell you, and
the tools — all listed in `BOM.md` Tools). **No LEDs are used for diagnosis on any board.**
Like the optical board, the chain is serial: work in order, one new thing per step.

0. **Probe wiring, once per board.** WCH-LinkE in RISC-V mode. Four SOLDERED tails:
   SWDIO to TP1, SWCLK to TP2, GND to TP4, **reset to TP3, always**. Nothing on the
   LinkE's 5V pin, ever; nothing from its 3V3 pin to TP5 while 24 V is on (TP5 is for the
   meter). Ohm +3V3 to GND on both assembled `motor_ctrl` boards first.
1. **First power, one board at a time, down the instrument's own chain** (user,
   2026-10-13: no bench supply): the brick into `output_panel` J6, then `optical` from
   the panel's J9, `motor_ctrl` from its J10, the lever boards from `motor_ctrl` J6.
   Order, power-off meter checks and what is risked: `docs/bench-order.md`, "Power
   without a bench supply". The rest of this step is the bench-supply way, which is
   optional and safer (one XHP-4 pigtail: way 1 24 V, way 2 GND, ways 3 and 4 empty,
   polarity metered, into `motor_ctrl` J1 or `output_panel` J7).
   **`motor_ctrl` starts at 8 to 12 V, limit 50 mA** (only 3V3 exists; flash here), then
   24.0 V, then 5.02 V checked on a 10 ohm load on J5 with the limit raised to 0.3 A,
   **before the Pi is plugged in.** `output_panel` at 24.0 V, limit 250 mA. If its
   start stalled or sagged, or it was switched off and straight on again, switch off for
   2 s and start again before judging the sound: the gain pot takes its mid-scale setting
   only from a clean power-up, and can otherwise sit silent. The
   steps and the readings are in `docs/board-bringup-diagnostics.md`, "First power,
   staged". Do this for every first-article board, before it ever meets the instrument.
2. **`motor_ctrl` alone.** WCH-LinkE attaches → flash → the board enumerates on the Pi's USB.
   (The console on day one is SDI printf over the two debug wires. The first firmware
   waits 2 s at the top of `main()` and never drives PB2.)
   Its CAN error counters should read "no acknowledge" on both buses. That is CORRECT: nothing
   else is on a bus yet.
3. **Add one CAN node at a time.** The counters go clean when the first node acknowledges.
   After each addition, power off and measure **60 Ω between CAN_H and CAN_L** on that bus —
   120 Ω means one terminator is missing or the bus is open, 40 Ω means a third is fitted.
4. **`output_panel`.** Before any firmware: its hub enumerates on a PC through J3, and the
   direct path J8 to the jack plays. (No relay K1 on the board means no sound in any
   mode: bridge K1 pads 2-3 and 6-7 to go on.) Plug J4 with the power off; only the
   optical board goes there. Then the USB tree as the Pi sees it (hub, then MCU, then the optical
   board behind it). Then the audio loopback: the TS lead from the output jack back into the
   pickup terminal tests ADC, Pi, DAC, relay and buffer in one measurement.
   If the loopback is silent, meter the output panel's rails at the parts that already sit on
   them — no test pads exist for these: `+5V` at **FB1 pin 2**, `DAC_VNEG` at **C33 pin 1**
   (expect −3.3 V; if it is missing the DAC is silent with every digital signal correct),
   `DAC_LDOO` at **C30 pin 1** (1.8 V), `ADC_VREF` at **C19 pin 1** (2.5 V).
5. **Lever and pedal sensors.** Each board reports its ID; the magnet field status is in
   range; moving a lever moves its own ID and no other. A sensor that never answers on I2C:
   check its `MODE` strap (R5) is to +3V3 — to ground it is in ABZ mode and silent.

## Optical board first power-up (bring-up order)

The board's diagnostic chain is **strictly serial**: power, MCU, I2C, converter framing,
analog, emitters, USB. A fault at any stage hides everything past it, so **work these in
order** and do not skip ahead -- a "dead analog channel" at stage 5 is meaningless if
stage 4 never framed. `docs/optical-bringup-diagnostics.md` is the companion: what the
board can and cannot observe, and the pads that would widen it.

### The pads, and what each one is for

| pad | net | what it answers |
|---|---|---|
| `TP1` `TP2` `TP3` `TP4` `TP5` | SWDIO, SWCLK, NRST, GND, +3V3D | the debugger |
| `TP6` `TP7` | I2C2 SDA, I2C2 SCL | **the ROM bootloader, when SWD will not attach** |
| `TP8` | BOOT0 | selects that bootloader; hold it at +3V3D through reset |
| `TP9` `TP10` `TP11` | +24V, +5V, +3V3A | a meter on each rail, without probing a 0402 |
| `TP12` | PA2, USART2_TX | the debug serial output (3.3 V, transmit only), 3 mm west of the MCU |

All twelve are bare copper: no paste, no component, and not in the BOM or the
pick-and-place. `TP6`/`TP7`/`TP12` are 1.0 mm, the rest 1.5 mm.

**There is a second way in, and it was on the board before the pads were.** There is no
DFU -- the ROM bootloader's USB is on OTG_FS and this board uses OTG_HS through the PHY --
but AN2606 Rev 61 Table 113 puts the H74x bootloader's **I2C2 interface on PF1 (SCL) and
PF0 (SDA)**, which is exactly the bus this board already runs to all five converters.

- Pull **`TP8` (BOOT0) to +3V3D** (the nearest is **C106 pad 1, 2.6 mm east of TP8**: a
  3 mm wire or a solder blob. TP5 is 31 mm away) and reset. The ROM bootloader
  then listens on every interface it has, I2C2 among them.
- Talk to it at **slave address `0b1001110` (0x4E)**, 7-bit, up to 400 kHz. **The
  converters are at `0b1001100` (0x4C)**, so they cannot answer for the bootloader and it
  cannot answer for them -- nothing has to be disconnected first.
- The protocol is **AN4221** (I2C protocol used in the STM32 bootloader), not the AN3155
  USART one. A Pi is the obvious master and this instrument already has one; an
  STLINK-V3 in bridge mode is the bench alternative.
- **Take BOOT0 back to GND afterwards.** R30 is a 10k pull-down, so removing the jumper is
  enough -- but a jumper left on means a board that never runs its own firmware again.

⚠ **This is untested silicon-side.** The pins, the address and the protocol are read out of
AN2606/AN4221 and the board is confirmed to wire PF0/PF1 to nothing but the converter bus
and these pads. Nobody has yet driven this bootloader on this board, so prove it on the
first article while SWD still works -- not on the board whose SWD has failed.

### 0. Before applying power

- **Measure each rail to GND with a meter, board unpowered:** `+24V`, `+5V`, `+3V3D`,
  `+3V3A`. A near-zero reading is an assembly short; find it now rather than with 24 V
  behind it.
- **Look for R44** (the 2512 beside J2). Unplaced, nothing comes up.
- **First power is 6.0 V at a 0.3 A limit, not 24 V**: TP10 must read 5.0 V before the
  supply goes any higher (a dry joint in the buck's feedback would otherwise put 24 V on
  the 5 V rail). Then 24.0 V: **limit 100 mA with the MCU erased, 250 mA once it is
  flashed.** Never feed the board through TP10 or TP5. The four steps are in
  `docs/optical-bringup-diagnostics.md`, "First power at 6 V, not 24 V".

### 1. Power tree

Apply 24 V at `J2`. Then confirm, in order: `+5V` out of the buck (U13), then `+3V3D` and
`+3V3A` out of the LDOs, then `PHY_1V8`.

**`TP9` is +24V, `TP10` is +5V, `TP11` is +3V3A** -- put the meter there rather than on a
0402. There is no pad on `+3V3D` because `TP5` already is one, and none on `MID`, which is
the reference all twenty TIAs sit on.

> **What is still blind here.** There is no status LED, and the buck's `PG` (power-good)
> pin stays unconnected -- not by choice: pad 8 is mid-row on the VQFN-HR between the
> buck's own +24V pads, and no track of any width escapes it legally (measured; see the
> `BUCK_PG_NC` note in `elec/optical.py`). And because the MCU's own ADCs were dropped and
> all 20 converter inputs are photodiodes, **a running MCU still cannot measure one of its
> own rails** -- the pads are for a meter, not for firmware.

### 2. Is the MCU alive?

Attach SWD on `TP1`/`TP2`/`TP4`. **Use connect-under-reset via `TP3`** -- PA13/PA14 are
ordinary GPIO after reset, so any firmware that reconfigures them takes SWD away, and
under-reset is the only way back. If it will not attach: check the crystal (`OSC_IN`/
`OSC_OUT`), the `VCAP1`/`VCAP2` core-regulator capacitors, and that `NRST` is released.

### 3. I2C to the converters

All five converters answer at **one address, `1001100`**, on I2C2 (`PF0` SDA, `PF1` SCL)
-- the same bus `TP6`/`TP7` land on, so a scope or a Pi can sit on it without soldering.

> **Read this before you interpret a NACK.** The five open-drain ACKs are wired together,
> so an ACK means *at least one* part answered and a NACK means *at least one* is missing
> -- **there is no way to tell which** from the bus alone.

**But a converter CAN now be taken off the bus, one at a time.** `SHDNZ` is no longer tied
hard high: each converter has its own 10k pull-up, `Rs11`..`Rs51` (U14..U18 in order), sitting
about 2 mm from pin 14 in its own cell.

- **Ground pad 1 of `Rs<k>1`** -- the pad on the converter side, not the rail side -- and that
  converter alone goes into shutdown and lets go of `SDA`/`SCL`.
- So the stuck-bus case is diagnosable by elimination: ground them one at a time until the bus
  comes back, and the one that freed it is the fault. Five tries, worst case.
- **This is a solder-iron action, not a probe action.** The land is 0.54 x 0.64 mm in a dense
  cell -- tack a wire to it. It is deliberately not a 1.5 mm pad: a pad of its own would have
  needed 4 mm of extra copper per cell inside the analog strip, and keeping copper out of there
  is the whole reason the pull-up is per-cell instead of one shared shutdown net.
- ⚠ **The firmware rule is unchanged.** A 10k pull-up leaves the part out of shutdown as IOVDD
  rises, exactly as the hard tie did, so firmware must still issue the software reset (P0_R1
  `SW_RESET`) over the I2C broadcast once both rails are up, before configuring.

### 4. Converter framing (the stage that names a part)

Bring up SAI with `SAI_SCK` (BCLK) and `SAI_FS` (FSYNC) running, and check the DMA is
moving TDM frames.

**This is where per-device visibility finally exists:** each converter drives its own
`SDOUT` into its own line, `SAI_SD1`..`SD5`. **A silent slot names its converter** --
U14 to U18 in order. That is the one localization the board gives for free, and it is why
stage 3's ambiguity is survivable.

### 5. Analog at rest -- the converters are the instrument

With framing up, read **per-channel DC on all 20 channels with the emitters off**. Each
should sit at `MID` plus the photodiode's dark current through `Rf`. No probe is needed and
none should be used: the converters are 24-bit voltmeters already wired to every node worth
measuring.

- at or near a rail -> that TIA's input is open, or `Rf` is wrong
- exactly at `MID`, unmoving -> dead or shorted photodiode
- all four channels of one quad wrong -> that converter or its `+3V3A` feed, not the sensors

**This also reads `MID` indirectly**, as the common rest level of all 20 channels -- which is
why no test pad goes on `MID`. It is the reference all 20 TIAs sit on, so anything coupled
into it lands on **every channel at once**, and calibration cannot tell it from signal.

**Record these 20 values.** They are both the diagnostic baseline and the at-rest
calibration the lock-in needs.

### 6. Emitters -- the one end-to-end test

`LED_GATE` (PB3, through Q1 to `LED_ROW`) switches **all ten emitters together**. Toggle it
and watch the 20 channels from stage 5 move:

- **all 20 shift** -> the whole chain works, sensor to converter
- **all 20 unchanged** -> emitter side: Q1, `LED_ROW`, the current set. Not the sensors
- **one quad unchanged** -> that converter or its supply
- **one channel unchanged** -> that photodiode or its TIA

The emitters are infrared, so there is nothing to see by eye. A phone camera **may** show
them as a faint violet glow -- front cameras more often than rear ones, which filter IR
harder -- so treat it as a quick hint, never as evidence they are off.

### 7. USB to the Pi

Enumerate over `J1`. The path is 20 channels -> 5 converters -> SAI TDM -> H743 -> ULPI PHY
-> USB-C, carrying the audio plus MIDI from on-chip pitch detection. If it does not
enumerate, SWD is the only way to inspect it, and the only way to reflash.

## The Pi: what it must be told, and two checks before 5 V (2026-10-07)

`/boot/firmware/config.txt`, before the cap goes on (set the Pi up on its own supply,
with SSH or a screen: with the cap on there is no serial console):

```
[all]
dtparam=spi=on                      # SPI0, fret lights: GPIO10, GPIO11
dtoverlay=spi1-1cs                  # SPI1, display: GPIO20, GPIO21, CS on GPIO18
dtoverlay=spi5-1cs                  # SPI5, foot lights: GPIO14, GPIO15
dtoverlay=dwc2,dr_mode=peripheral   # the USB-C port is the gadget port
dtparam=ant2                        # CM5: Wi-Fi on the EXTERNAL antenna (U.FL), see below
```

**The CM5's Wi-Fi uses the external antenna (2026-11-23).** `dtparam=ant2` is read once at boot
and cannot change while running. Without it, the CM5 uses its on-module PCB antenna (`ant1`),
and that antenna is boxed in here: it faces the drive's steel leadscrews and stainless
springs, the steel wall bar is 9.5 mm behind it, and it sits over the brain board. That
fails all three of Raspberry Pi's placement rules (CM5 datasheet RP-008180-DS-8, 4.1.2).
The antenna is the Raspberry Pi Antenna Kit **SC0480**, certified for the CM5; a different
antenna would need the instrument's own radio certification.

1. Plug the cable's U.FL onto the CM5's U.FL socket (the module's corner beside the RF can)
   **before** the brain board goes in. A U.FL is good for only a few dozen matings, so
   plug it once and leave it.
2. NOTHING POKES OUT (user, 2026-11-23): the antenna lives inside, on the body floor in the -Y
   bay beside motor 8, lying along -X at (y -74, z -100) -- clear of every steel part by 15 mm and
   of board copper by 67, its way out the plastic floor and the -Y wall's band below the wall bar.
   Put the toothed washer on the cable's SMA and pass it -X through the D-hole in the floor's
   antenna boss (x ~ -236), from the +X side. The flat on the thread stops it turning.
3. On the boss's -X side: the flat washer, then the hex nut, snug. Screw the antenna's RP-SMA on
   STRAIGHT (not turned 90 deg) so it lies along -X, and press its tip into the floor's saddle clip.
   Dress the cable's slack down the CM5 side of the brain board.

**Must NOT appear:** `enable_uart=1`, `dtoverlay=disable-bt`, `dtoverlay=miniuart-bt`
(all three put a UART on GPIO14 / 15, the foot lights' pins), `dtoverlay=spi1-2cs` or
`-3cs` (a second chip select lands on a UI switch, a third on the display's reset on an R2 cap),
`dtoverlay=w1-gpio` (GPIO4 is the display's DC line on an R1 cap). Take `console=serial0,115200` out of `cmdline.txt`.

**If a console is ever needed with the cap on**, it borrows the foot lights' pins, so
for as long as it is wanted: the foot-light lead off J6, `dtoverlay=spi5-1cs` out,
`enable_uart=1` in. GPIO14 (TXD) is J6 way 4 and GPIO15 (RXD) is J6 way 3, each through
68 ohm, ground on way 2. **Never way 1: that is 24 V.** Afterwards put all three back.

**Then remove the Pi's own USB-C supply for good.** With the 5 V lead from the motor board
plugged into the cap, a supply (or a PC) on the Pi's USB-C feeds the whole 24 V trunk
backwards at about 4.3 V. The one lead that belongs in that port is the C-to-C from the
output panel's J2, whose VBUS goes nowhere. Tag the port; do not tape it. The cap says so
on the face you can see.

**Seating check, before 5 V.** The 40-way socket is not keyed. One row off puts 5 V on
the Pi's 3V3 rail. Look for a bare header pin at either end and along either side: there
must be none. Then meter: cap tail 6 to the Pi's USB shell reads 0 ohm; cap tail 1 to
tail 2 does not.

## The flat Pi: lead in first, drop it in, one M3 through its own hole (2026-10-29)

The Pi is held by **one M3 × 12 socket head through its own mounting hole** (the +X, −Y one:
the hole nearest the USB/Ethernet end on the HDMI side), into a heat-set M3 insert in the
chassis boss under it. It is the belt clamps' screw, insert and key (2.5 mm hex): no new
SKU. The printed spacer bar that used to bridge out to an M4 beside the board is gone, and
so is the printed ring that used to sit under the screw's head (2026-11-05): the head sits
on the Pi itself and the screw's tip hangs in a clearance hole under the insert.

1. **Heat-set the M3 insert into the boss first**, from the top, before anything else is in
   the bay (McMaster 94459A130; its pocket is 4.8, so it drops in before it is melted home).
   Flush with the boss's top: the Pi's underside rests on it.
2. **Lower the Pi straight down into its cradle.** The corner pads and the boss carry it, 13.6 mm off the floor: its +X
   end stands over motor 3's bay back wall and 0.5 off that motor's driver, so it goes in
   **before string 3's motor** if that motor is in the way of your hands, or with it in
   place if not — nothing of the Pi touches it.
4. **Drive the M3 × 12 through the Pi's hole into the insert, head straight on the board.**
   The Pi's hole is 2.7 mm and the screw is M3: **it is a forced thread and tight by
   design — do not ream the hole.** The crests cut about 0.15 mm into the hole's plated
   barrel (user, on the bench, 2026-10-29). There is no ring under the head any more: the
   screw goes 6.1 mm past the insert into a 3.4 mm clearance hole that runs to the floor,
   so it cannot bottom out, and only the insert holds it.
5. Do not overtighten: the head bears on the Pi's own Ø6 keep-out pad round the hole.
6. **Then plug the USB-C lead in** (below). It goes in with the Pi seated: its head is a
   2 mm plate, and with its tongue it needs 8.65 mm in front of the socket, which the gap to
   the rail leaves.

⚠ **Removal order:** unplug the lead, then the screw, then the Pi straight up.

### The Pi's USB-C lead: a flat extension and a straight lead, joined in a saddle (2026-10-29)

Two parts: a **Xilaghy right-angle USB-C flat extension** (100 mm FPC ribbon, angled male to
inline female) at the Pi, and a **straight C-to-C lead** (StarTech USB2CC1MNC, 1 m) from its
female to `output_panel` J2.

1. **On the bench first: check the Pi enumerates through the joint.** Plug the extension's
   male into the Pi, the straight lead into the extension's female and a computer on the
   lead's other end, and see the Pi's gadget come up. A flat lead and a joint are two more
   contacts than a plain cable; find out before they are buried.
2. **The extension's male into the Pi with the ribbon leaving the head DOWNWARD**, then
   step the ribbon off the cradle wall (−Y) and fold it once, flat, to run toward the Pi's
   USB/Ethernet end (+X) along the board's −Y edge, low. USB-C is reversible, so either way
   up plugs in; only ribbon-down sends it where the route is.
3. **Drop the joint into the saddle on the floor just past the Pi's +X end:** the female's
   end goes against the saddle's −X wall with the ribbon down its slot, the straight plug
   in the female, and the lead out of the +X wall's slot. The two walls take a pull on
   either cable; the contacts take none. No glue.
4. The straight lead turns back along the rail's face toward the keyhead, climbs just past
   the cable trough's −X end and rides the trough to the panel's J2.

⚠ **Unplug the Pi's lead (at the joint or the Pi) before the deck slides,** and plug it back
after. ⚠ The extension's head and female dimensions are off the seller's drawing
(`electronics.PI_USB_*`, ASSUMED): check the joint drops into the saddle before relying on
it, and the straight lead's overmould is 20 mm or less along the cable.

## Steel wall bars, and the endplates slide on along X (2026-11-06)

Each side rail carries a 5/8 x 2 in mild steel flat bar (`wall_bar`, src/wall_bar.py) in a channel
down its middle. The bars run on into pockets in both endplates, which now **slide on along X**
instead of dropping on. Once the endplates are on, the steel is fully enclosed.

**Before anything is printed: the bar decides the channel.**
1. **Cut each bar to 26 in (660.4 mm)** if it came as the 26-1/2 in pre-cut: hacksaw 12.7 off one
   end, square, and deburr both ends. Keep one offcut: it is the fit coupon's test piece.
2. **Measure each bar's thickness and width** at both ends and the middle. The channel is
   `dimensions.BAR_T` x `BAR_W` (15.875 x 50.8) plus `BAR_CLR` (0.2) a side. If a bar is more than
   0.1 over in either direction, change BAR_T or BAR_W to the measured value before printing the
   chassis and endplates.
3. **Print `coupons/bar_fit.step` and try the offcut in it** (src/test/bar_fit_coupon.py: steps 1-3
   from the top are 0.15 / 0.20 / 0.25 a side, a rail slice and an endplate pocket per step).
   Zinc the offcut first so the coating is part of the fit.
4. **Sight each bar along its edge.** If it bows, the crown goes UP (+Z) when it is installed:
   string load bows the body the other way.
5. **Zinc:** degrease with acetone, then spray cold-galvanizing compound on every face and both
   cut ends. Cure it as the can says before it goes in, and handle it with gloves after that.

**Order in:**
1. **Join the chassis sections, -X (keyhead end) first.** Stand the keyhead-end section on the
   bench, then lower the middle section straight down onto it, then the bridge-end section onto
   the middle one. Each section's -X face has a pocket open at the bottom, in the +Y wall, that
   comes down over a tenon standing up off the bed at its neighbour's +X face. That tenon is the
   seam's only tie along X. The bars, once they're in, are what hold the sections in Y and Z and
   keep the seams from bowing open.
2. **Slide the keyhead on from -X** (`keyhead_endplate`). It rides an X dovetail in the top of each
   kept leg shell, under the bar line, until its two bearing pads meet the rail ends.
3. **Slide each bar in from the +X end** of its rail, crown up, until it stops on the keyhead's
   pocket floor.
4. **Measure how far each bar stands past its rail's +X end.** Nominal is 42.66
   (`chassis.BAR_X1 - TP_EP_GX`). The bridge pocket is 46.06 deep from the rail end, so the shim
   stack is 46.06 minus that measurement, **rounded down to the next 0.4**. Nominal is 3.4, so a
   stack of 1.6 + 1.6. Stack shims from `bar_shim` (0.4, 0.8, 1.6, 1.6 per bar) on the bar's end,
   with a dab of grease to hold them.
5. **Slide the bridge endplate on from +X**, over the bars' ends and shims and onto its two X
   dovetails, until its pads meet the rail ends. It must go on by hand. If it stops short, the
   shim stack is too thick: take 0.4 off.
6. Then the legs (their lock screws are what hold both endplates on in X), the deck panels and
   the strings, as before.

**The keyhead comes off on its own:** strings off at the nut, leg lock screws out and the -X legs
slid out, then slide the keyhead **33 mm** -X before it clears the bars (`chassis.KH_BAR_D` +
the pad). The bars and the bridge stay put.

**Why:** the plastic walls alone flex enough to detune a string under a hand's weight. A steel
bar in each wall takes most of that bending (roughly 4 cents with 30 kg on the centre, from about
5-6 cents per kg before). The endplates seat on the rail ends, never on the bar ends, so the
scale length does not depend on where the bar was cut. The shims are only there so the bar
cannot rattle.

## Seam bridges: optional, under a seam no lever covers, after the sections are joined (2026-11-05) — v1, historical

`seam_bridge` (src/seam_bridge.py) ties two chassis sections together from below: a flat plate
the length of the floor's mortises, with two knee-lever tenons standing on it. One part fits
either seam. Use one under a seam only where no knee lever hangs over it: a lever there fills
the same space.

1. **Join the sections**, then slide the bridge in **from the -Y side**, tenons up, into the two
   mortises either side of the seam, until it stops at the light window. It goes in the way a
   knee lever does, but it is tighter: 0.25 in the levers' 0.45 mortises, so it needs a
   firmer push. If it binds, file the tenon (a round file along the slide), never the floor's
   mortises: the levers share them.

Why: the seam joint locates the sections but nothing in it holds them together under tension,
and the bottom of each seam is where string load opens it. Nothing but the tenons' fit keeps it
from sliding back out -Y, the same as the knee levers until their depth lock exists. The two
mortises it uses are taken: no knee lever can mount on those stations.

## Leg blind-mate boards (src/leg_pogo.py) — ORDER MATTERS — v1, historical

The male board goes into the tenon's end **as a unit, from the mating face, and it
only fits one way round**. The order below is not a preference; steps 2 and 4 cannot
be swapped.

1. **Heat-set the coil first**, on `coil_mandrel`, before anything is crimped — the
   coil has to pass over a bare wire end.

   **The harness is not a jacketed cable, so LAY IT UP as one** (this was an open
   item until 2026-09-23). Twist each pair at its own short lay — CAN_H with CAN_L,
   and 5V with GND — then twist the **two pairs around each other** at roughly five
   times that lay. That is what a 4-core cable is, and it is what makes the bundle
   self-binding at the Ø2.4 the bores are cut for (`leg_pogo.HARNESS_D`). Nothing is
   added over the coil, which matters: the coil lives in a Ø24.7 bore with the
   stretched turns already near the floor, and any sleeve or spiral wrap would have
   been spent out of that clearance.

   **Then cap the lay at each crimped end with a 6 mm adhesive-lined heat-shrink
   collar**, behind the fan-out, threaded on BEFORE the contacts are crimped. A lay
   only unwinds from a FREE END, and after step 2 the only free ends are at the two
   connectors — capture those and the twist cannot back off anywhere along the run.
   A collar out in the coiled section would have been the obvious place to put one
   and is the wrong one twice over: at the leg's lowest position only about 5 mm of
   straight run survives at each end of the coil, and a collar caught on the barrel
   sets as a stiff spot in a part whose whole job is to flex.

   **Splay during the set is the mandrel's job, not the binding's** — `coil_mandrel`
   is two pieces for exactly this reason, and the Ø23.0-bore sleeve holds every turn
   through the heat and the cool (see its BOM row).
2. **Thread the harness down the leg, then crimp.** Both ends are crimped AFTER
   threading: a fitted PHR-4 will not pass the bores it has to travel. The body
   adapter's channel is a TUNNEL on a single diagonal, not an open groove you can
   lay a wire into from above, so it is threaded like every other bore -- which is
   why it can run buried, under the body tenons instead of through one of them.
   It is SQUARE, 2.4 x 2.4 over 35 mm: feed the four conductors through it one at a
   time rather than as a bundle, and they will lie two and two in the corners.
3. **Plug the PHR-4 onto the male board** while the board is still in your hand. The
   PH's room is swept the whole depth of the slot, so the board can go in with its
   plug already on — and that is the easy way round, because the plug's mouth faces
   up the leg and is hard to reach once the board is seated.
4. **Slide the board in** until it seats. Watch the pins: the free tips rest 2.5
   INSIDE the tenon's face, so nothing should ever be proud. (It was 4.1 before the
   female board was recessed into its host — `leg_pogo.TIP_REST` is the live number.)
5. **Fit the M4 × 20 sideways** through the recess in one tenon flat, across the
   board, into the insert in the opposite flat. That is what holds the board.
6. **The female board DROPS INTO A POCKET** — in the mortise roof (top joint) or the
   bar's floor (bottom) — and finishes flush with that face. It goes in one way only,
   and the pocket's four walls set its orientation before the screw is anywhere near
   it. Seat it, check it is flat, then the M4 × 8 straight down into its insert. The
   screw's ONLY job is to stop it lifting back out along the install direction; if you
   find yourself using it to pull the board into position, the pocket is wrong.
7. **Heat-set the female's insert BEFORE step 6.** It presses in from the
   mortise side, down the same axis the screw later uses, through a bored channel sized
   to the insert. That channel notches the pocket's wall beside the screw -- that is
   deliberate, not damage.

**Why step 3 works at all:** the PH stands 5.5 off the board's face, and cutting its
pocket only where it ends up left it gouging up to 396 mm³ of the tenon on the way
past. The pocket is now swept along the whole install stroke. The part reads CLEAN at
rest and CLEAN fully withdrawn, which is exactly why no static check caught it —
`leg_pogo` now sweeps the stroke instead.

## Latches — ALL ON ONE SIDE — v1, historical

Every latch in the instrument faces the same way: the leg-to-body-adapter latch
(`leg_latch.BUTTON_SIDE`) and the pedal bar's collar yoke (`bar_latch.PAD_SIDE`), and
the two are asserted equal so they cannot drift apart. Both constants are the single
place each module says which way round it is.

- **Where:** `leg_latch`, `bar_latch`. Currently **+Y**.
- **Why that side:** the latches are not worked in playing position. They are worked with
  the instrument **upside down in its case**, taking parts off for storage, and the plan
  is for the **pedal bar to be the near side** as you do that — you approach from the
  playing side, grab the instrument, flip it, and it goes into the case bar-first. The
  old arrangement put the bar on the far side, which meant walking round the instrument
  before the flip. One side for every latch is what makes the pass work without
  reaching over.
- **Why it is not just ergonomics:** the latch and the leg harness share the tenon. Each
  takes one of the tenon's Y middles (`leg_pogo.DROP_OFF`, `ROUTE_OFF`), so moving a
  latch moves the harness with it. They cannot be changed independently.
- ⚠ **Watch the bar's seat stop on a first print.** With the pad on +Y the collar's rail
  slots open at the bed, so their closed end — the face the collar seats against — is a
  14.3 mm² ceiling 31.45 in from the bed. It is left flat because the collar must seat on
  a face, not a ridge. If it droops, the collar seats slightly deep.

---

## Knee lever wiring (bus B) — v1, historical

Bus B daisy-chains through every lever board: in on **J1**, out on **J2** — two 4-way PH
on the board's end, J1 the upper (see KL-5). A lever is **not** at a fixed station — its tenons drop into the chassis bottom's mortise grid
(`D.LEVER_PITCH`, 10.4 mm) so it steps along X, and the rib mortise lets it slide to
any knee depth over 197.5 mm in Y.

### KL-2 — Cut the lever segments long and tie the hank to the lever

- **Where:** the cable keeper on each lever housing's **+Y cheek**
  (`knee_lever.cable_keeper`, on both `kl_housing` and `kv_housing`) — the side the plug
  leaves the board on — **flush with the housing's back end**, the screw end.
- **What:** cut each lever-to-lever segment to the length in `build.cable_cut_list()`,
  coil the excess and **press it into the keeper** past the nub.
- **It comes back out.** The keeper is an open pocket whose mouth (2.4 mm) is narrower
  than the cable, not a closed loop: a closed loop can only be threaded before the
  connectors are crimped on and never released. Lever the coil out with a screwdriver
  tip under it.
- **Why:** moving a lever is a thing you do to the *instrument*, not to the loom. The
  harness is the crimped, tooled, contacts-ordered part; it should survive a
  re-placement. Tying the hank to the **lever** rather than to the chassis is what makes
  that work at any station — the stow point travels with the lever.
- **Sized for a tweak, not a relocation** (user: two grid steps either way, plus knee
  depth). Two neighbours moving 2 steps apart each is 41.6 mm. Moving a lever the length
  of the mortise needs a new segment, and always did.
- **Not on the back face.** That was the first attempt and it was wrong (user): the back
  face is how the 2.0 key reaches both feel screws, and a hank tied across it would cover
  them for the life of the instrument.
- **Do this before** the lever goes up into the chassis — easier with it in your hand.

### KL-3 — Right-hand levers (LKR, RKR): the board goes in turned over

- **What:** the same sensor board as every other lever, lowered into the right-hand
  housing's grooves **turned over about the axle**: connector toward +X, the board's
  long end UP. There is no mirrored board. The right-hand housing (`knee_housing_r`) is
  its own printed part and its grooves, floor and plug tunnel are cut for the board this
  way round; it does not fit the other way.
- **No shim** in a right-hand housing: turned over, the board's top edge already stands
  0.4 mm under the chassis. Left-hand and vertical levers keep theirs.
- **Everything changes ends with the board.** On LKL, VKL and RKL, J1 (bus in) is the
  UPPER connector and way 1 (5 V) is the top contact of each; on LKR and RKR, J1 is the
  LOWER one and way 1 is each one's bottom contact. The crimped harness is the same either
  way — a PH housing only plugs in one way round — so this matters only when probing with
  a meter, or when telling in from out (and in and out may be swapped without effect:
  both are the same four nets on the board).

### KL-5 — Every hop is its own straight 4-way jumper (2026-10-19)

- **What:** each board carries **J1 (bus in)** and **J2 (bus out)**, two 4-way PH
  (`S4B-PH-K-S`) standing end to end, mouths toward the plug tunnel. The cable from one
  board's J2 to the next one's J1 is a **PHR-4 at each end, way 1 to way 1, 2 to 2, 3 to
  3, 4 to 4** — no crossover, the same for every hop. Crimp `5V, GND, CAN_H, CAN_L` on
  ways 1–4 at both ends.
- **Pulling one lever:** unplug its J1 and J2 and lift it out; nothing else moves. To run
  the instrument without it, replace the two cables either side with one jumper long
  enough for the gap (any straight PHR-4 lead works).
- **Moving one lever further than the keeper's slack** (KL-2): re-make only the one or
  two cables that touch it. With one 8-way housing both cables were crimped into the same
  PHR-8, so either neighbour's cable had to be re-made with it.
- **The last board** in each chain (the far pedal, the far lever) has J2 empty; its
  terminator switch is ON (PB-0).

---

## Pedal bar wiring (bus B) — v1, historical

The bar's wiring trough carries bus B from the −X (wired) leg tower to the five
pedal sensor boards, daisy-chained: leg → pedal 1 → … → pedal 5. Each board has the bus
**in** on J1 and **out** on J2, two 4-way PH (KL-5), so the chain runs through the
board; every segment is a straight PHR-4 jumper. Pedal 5 is the far end of the bus: it is the one pedal whose terminator
switch is ON.

### PB-0 — Set the terminator switch BEFORE the board goes into its housing

Every lever and pedal sensor board carries a 120 ohm terminator behind a small slide
switch marked TERM (SW1, in the corner below the sensor chip) -- the same switch as the
motor tees'. It faces the magnet, so it cannot be reached once the board is in its
housing. Bus B has two far ends: the last pedal (pedal 5) and the last knee lever on the
lever chain. On those two boards slide the switch to ON (printed on its body); on the
other nine leave it off. No solder.

To check with a meter: with the board unplugged, measure between CAN_H and CAN_L on J1
(ways 3 and 4). 120 ohm is ON; open circuit is OFF. With the whole bus plugged up and
the power off, any board reads 60 ohm when exactly two are ON.

### PB-1 — Route each pedal segment through its spur

- **Where:** the spur at each pedal station — the short passage from the board bay up
  into the bar's wiring trough (`foot_pedal.cut_wire_ways`).
- **What:** plug the arriving segment onto J1 and the departing one onto J2 in the bay,
  bring the wire up through the spur into the trough, and run it along to the next
  station.
- **Why:** the bay is a closed pocket otherwise. The 2026-09-21 board re-spin moved J1,
  and the bay follows the posed hardware, so it stopped reaching the trough and left each
  plug sealed in. Nothing caught it — a cavity that doesn't reach another cavity isn't an
  overlap.
- **No slack cleat here**, unlike the knee levers: a pedal's X station is printed into the
  bar, so nothing about it moves. Cut these segments to fit.
- **Order:** wire the trough **before** the lid slides in. The lid is a full-length sliding
  dovetail entering from the −X end; once it's on, nothing in the trough is reachable.
- **Leave the last one out:** pedal 5 has no onward segment. Its J2 stays empty: the bus end.

### PB-2 — The trough is closed at every pedal except along its floor

- **What:** each pedal's board shim stands from the board's edge to the lid, so with the
  cradle under it it is a plate across the trough at every station. The only way past is
  **under the shim, on the trough floor, against the lid side** — a gap 3 mm high and
  5 mm wide. Lay the four conductors there two deep (the model draws them: GND and
  CAN_H on the floor, +5 V and CAN_L on top of them).
- **Order:** board in, plugs on, wires laid on the floor past the station, **then** the
  shim down its grooves over them, then the lid. A shim that will not seat is sitting on
  a wire.
- **At the plugs:** J1 and J2 point down into the bay and there is 2.5 mm under them. The
  wires turn out of the plugs along the floor inside the plug tunnel (6 mm wide) — the
  arriving four (J1) on the −X side, the departing four (J2) on the +X side.
- **Way 1** (5 V) of each is its contact nearest the **player-side face** of the bar (−Y),
  way 4 the one nearest the lid; the board is turned over here, so J1 is the connector
  nearer the lid.
- **From the leg:** the four wires out of the bar's blind-mate board (ZH plug) come
  along the chamber at mid-height and drop to the floor once they are over the trough.

---

## Bus B under the body (no port) — v1, historical

Everything on bus B lives **below** the chassis floor, and so does the connector it lands
on: the motor controller stands through the floor behind string 1's motor, and its J2
hangs below the slab where a hand reaches it from outside. So bus B **never crosses the
floor**. (There was a 7.2 × 21.6 port through the slab at x −597.3 for it; it went on
2026-10-02, when string 1's motor moved over that spot.)

### BB-2 — The pedal cable

One cable from the female pogo board's ZR, down the leg, out of the body adapter's
channel, along the instrument's **underside**, and up into **J2** (4-way PH, the one
nearer the -Y rail) from below. 28 AWG the whole way — the leg's 2.4 channel is what sets
the gauge, not the 26 AWG the lever segments use between boards. **There is no connector
at the adapter's face**, so the run is continuous; the only exposed length is the
underside crossing. It passes J6 on the endplate side of it (5 mm toward the keyhead), so
the lever chain's plug can come out without moving it.

**Cut it long enough for restringing: 171 mm, ZR to PH, twist included**
(`wiring.pedal_cable_cut`, 2026-11-01). Strings change with **no JST unplugged**: the leg's adapter slides 14.45 mm
outboard (legs.KEYHEAD_SLIDE; it was 25.6 until 2026-11-05) with this cable still in both plugs. The
figures below are for the old 25.6 slide, so a 171 mm cable now has MORE slack than they say -- it
still reaches. Pulled taut, the
underside run is 83.3 mm with the leg home and 108.2 mm with it slid out
(`tools/route_cables.py`). The cable is cut for the slid-out pose, plus its run inside
the adapter, the drop into J2 and 15 mm for the crimps. So **with the leg home it
carries about 25 mm of slack**. Let that slack lie as a loose bow under the body; don't
pull it tight or tie it down short, or the leg will drag the plugs when it slides.

### BB-3 — The lever chain's head

Four conductors from **J6** (4-way PH, 16 mm +Y of J2) to **LKL's J1** (its bus in) — the end
of the lever chain the controller feeds. A flat four-way: out of LKL along its plug's
axis, level under the floor to below J6, and up into it. Way 1 at the lever is way 1 at
the controller, like every other lead.

J2 and J6 are two separate 4-way housings (they were one 8-way until 2026-10-03), so
either cable unplugs on its own. Both take the same plug and nothing is damaged by
swapping them — the board passes the bus straight through — but put them back as built.

## The lights lead leaves the motor board through a slot in the floor — v1, historical

The motor board hangs through the chassis floor, and J7 (lights, 4-way XH) is low on it:
its ways 3 and 4, the two button wires, are **below the floor's top**. A slot in the
floor beside the plug lets those two wires out. Plug J7 with the four wires already
dressed toward the Pi (+X), and press the two lower ones into the slot before the board
is pushed home; a wire trapped between the plug's face and the floor keeps the board from
seating.

## The power button's wiring rides on cables that already exist

The power button is on the UI board, and the switch it controls is on the output panel
(it switches the 24 V inlet). No new cable was added; its two wires travel on three
existing ones:

| cable | from | to | ways |
|---|---|---|---|
| UI ribbon, 16-way IDC | UI board J2 | Pi cap J5 | ways 15 / 16 are the button |
| lights lead, 4-way XH | Pi cap J4 | motor board J7 | `24V, GND, button, button` |
| power link, **6-way** XH | motor board J3 | output panel J10 | `24V, GND, button, button, GND, 24V` |

* All three are straight leads: way 1 at one end is way 1 at the other.
* The power link is the only 6-way XH in the instrument, so it cannot go in a wrong socket.
* **Plug and unplug the power link with the supply's plug out of the panel.** The motor
  board's 5 V converter has ceramic capacitors on its input, and a lead that is already
  live rings them above the supply for a few microseconds as it makes contact. The board
  is built to take it (the converter's own fuse and the rail clamp hold the worst case to
  33.4 V at a part that works to 36 and survives 38), but it is a stress with no purpose: power down first.
* The 4-way XH plugs on the motor board (J1 bus A, J7 lights) and on the Pi cap (J4 lights,
  J3 / J6 light drops) fit each other's sockets. None of the swaps damages anything; what
  each one does is in the table in the next section. Each socket's way names are printed
  beside it.
* With the button out the instrument is off and draws 2.55 mA from the supply (through the
  button's own pull-up). The supply brick can stay plugged in.
* **It fails ON.** The button says "off" by shorting its wire to ground, so with the UI
  ribbon or either lead unplugged, or a wire broken, the instrument runs whenever the
  supply is plugged in and the button does nothing. An instrument that will not turn OFF
  has an open in this chain.
* The output panel's jumper JP1 picks which of the button's two throws is used. It is made
  bridged 1-2 (off with the button out), from the switch maker's drawing. If a real switch
  works the other way round, cut 1-2 and bridge 2-3.

## The optical board's USB plug goes in cable-DOWN

The lead from the output panel's J4 is a flat ribbon with the same right-angle USB-C at
both ends. At the optical board (J1) plug it with the ribbon pointing **down**, into the
conduit behind the board; the endplate is notched under the plug for it. USB-C goes in
either way up, so if the ribbon points at the strings, turn the plug over.

* Under J1, fold the ribbon once at 45 degrees so it runs toward the keyhead standing on
  edge. On edge is the only way it leaves the endplate beside the rail.
* The optical board's 24 V pair goes into the conduit FIRST: it crosses under the ribbon
  in the trench in the conduit's floor.
* At the output panel (J4) the plug goes in with the ribbon pointing **up**. Lay the ribbon
  over away from the board on top of the plug's boot, so it rises OUTSIDE the loop of the
  24 V pair, and fold it once toward the rail.
* The lead is about 160 mm longer than the route. Run the spare along the rail past J4
  and double it back.

## Every JST lead: one way order, and the family tells you the voltage

The rule (user, 2026-10-07; the tuples are in `elec/harness.py`):

* **XH (2.5 mm, white, the bigger one) carries 24 V. PH (2.0 mm) carries 5 V.** An XH plug
  does not enter a PH socket or the other way round, so 24 V cannot reach a 5 V contact.
* **Ways are always `power, GND, data, data`.** A lead with no data leaves ways 3 and 4
  empty.
* **A wider housing adds the same four mirrored.** A 6-way is `power, GND, data, data, GND,
  power`; the motor tees' 8-way trunk is `power, GND, H, L, L, H, GND, power`. Either reads
  the same from both ends, and its power ways are the two outside ones.
* **Why ground is second.** In every housing the way next to a power way is ground or
  empty, never a data way. The two faults that put neighbours together -- a strand of wire
  between two crimps, a contact pushed into the next cavity -- then blow a fuse instead of
  putting 24 V on a 3.3 V pin.
* A 4-way or 6-way lead is straight: way 1 at one end is way 1 at the other.
* **A motor-tee trunk hop is not.** It leaves one tee on ways 5 to 8 (the out half) and
  arrives at the next on ways 1 to 4 (the in half): **way 8 to way 1, 7 to 2, 6 to 3, 5
  to 4.** Count each half from its own end of the housing and the two halves read the
  same: power outermost, then ground, then CAN_H, then CAN_L. (The lever and pedal boards'
  hops are straight: their in and out are two 4-way connectors since 2026-10-19, KL-5.)

| lead | family, ways | from | to | ways |
|---|---|---|---|---|
| motor trunk head | XH 4 | output panel J7 | east tee trunk | `24V, GND, -, -` |
| power link | XH 6 | output panel J10 | motor board J3 | `24V, GND, button, button, GND, 24V` |
| optical feed | XH 2 / XH 4 | output panel J9 | optical board J2 | `24V, GND` (`-, -`) |
| bus A head and every motor drop | XH 4 | motor board J1, tee J2 | tees, motors | `24V, GND, CAN_H, CAN_L` |
| tee trunk | XH 8 | tee J1 | next tee | `24V, GND, CAN_H, CAN_L` in on 1-4, its mirror out on 5-8 |
| lights lead | XH 4 | motor board J7 | Pi cap J4 | `24V, GND, button, button` |
| fret light drop | XH 4 | Pi cap J3 | fret board J1 | `24V, GND, SCK, SDT` |
| foot light drop | XH 4 | Pi cap J6 | foot board J1 | `24V, GND, SCK, SDT` |
| Pi 5 V | PH 6 | motor board J5 | Pi cap J2 | `5V, GND, -, -, GND, 5V` |
| USB to the Pi | a stock USB-C to USB-A lead | motor board J4 (USB-C, mouth up off the board) | Pi USB-A | bought, not crimped |
| bus B drops | PH 4 | motor board J2 / J6, leg boards | pedal and lever chains | `5V, GND, CAN_H, CAN_L` |
| lever / pedal hop | PH 4 | sensor board J2 (out) | next sensor board J1 (in) | `5V, GND, CAN_H, CAN_L`, straight |

**The optical feed has a different housing at each end**: a 2-way XH at the output panel
(J9), a 4-way XH at the optical board (J2) with ways 3 and 4 left empty. Way 1 is 24 V at
both. The optical board has no reverse protection: meter the lead before it is first
plugged in.

**Only the optical board plugs into the output panel's USB-C (J4).** Its VBUS has no
current limit of its own, on a 0.6 A rail.

**One pair of sockets on the motor board takes each other's plug**: J1 and J7 (both
4-way XH). The table further down says what each wrong pairing does; the silk names every
socket. (R2's J4 is a USB-C, so the USB lead no longer fits the bus-B sockets J2 / J6.)

**At a motor the drop ends on screw terminals, not a housing**: 24 V to V+, ground to GND,
and the pair to CANH / CANL by the names printed on the driver. The lead's colours (red,
black, yellow, green) are the check; there is no way number at that end.

**R1 motor board only (bench): the USB lead is crimped onto a PH 4 (ways `VBUS (unused),
GND, D-, D+`), and its far end has somebody else's numbering.** A USB-A plug's
own contacts are 1 VBUS, 2 D-, 3 D+, 4 GND (USB 2.0, the order the plug's maker prints);
the PH housing's ways are VBUS, GND, D-, D+. So it is NOT contact n to way n:

| USB-A contact | usual wire | PH way |
|---|---|---|
| 1 VBUS | red | 1 (crimped or left out: the board does not connect it) |
| 4 GND | black | 2 |
| 2 D- | white | 3 |
| 3 D+ | green | 4 |

Wire colours are a habit, not a standard: meter each wire to its plug contact before crimping.
Crimped contact n to way n, the Pi's D- lands on the motor board's ground and the lead's
ground on D+: the link is dead and nothing is damaged.

Not JST, and not confusable with any of the above: the UI ribbon (16-way IDC), the leg
boards' ZH tail (5 V, inside the leg only), the inlet barrel jack.

### What a wrong plug does

Ground meets ground and power meets power in every case below; only ways 3 and 4 differ.
"24 V" is two nets, the trunk and the fused lighting feed; joining them through a wrong
lead bypasses the motor board's lighting fuse F3 for as long as it is plugged, and nothing
else.

**4-way XH** (five kinds of socket: CAN drop, lights, light drop, trunk head, optical inlet):

| ways 3 / 4 of the lead | meet | result |
|---|---|---|
| CAN_H, CAN_L | button lines (lights sockets) | The button lines idle at 10 V behind 9.4 k (2.6 mA at most), which the bus's 60 ohm swallows. The panel reads the line as held low: **the instrument turns off or will not turn on**, and bus A does not talk. No damage. |
| CAN_H, CAN_L | SCK, SDT at the Pi cap's J3 / J6 | The Pi's two SPI pins, each behind 68 ohm, meet the CAN pair. A 5 V CAN transceiver (the motor drivers' is one: TJA1051T/3 on a 5 V supply, U9 on the maker's schematic) drives CAN_H to 3.5 V typical, 4.5 V worst case, against a 3.3 V pin: up to about 9 mA into the pin's clamp, and the pin itself drives about 25 mA into the bus against its 16 mA. **A stress for as long as it is left plugged, not an over-voltage**; lights and bus A both misbehave at once. |
| CAN_H, CAN_L | SCK, SDT inputs of a fret / foot board | The LED driver's inputs see the bus's 1.5 to 3.5 V. No damage; the lights show noise. |
| button, button | SCK, SDT at the Pi cap's J3 / J6 (the plug next to its own socket) | 10 V behind 9.4 k through 68 ohm into a Pi pin: 0.7 mA into its clamp. When the Pi drives the pin low the panel reads "off": **the instrument turns itself off.** No damage. |
| button, button | SCK, SDT inputs of a fret / foot board | The same 0.7 mA at most into the LED driver's input clamps. No damage. |
| button, button | CAN_H, CAN_L | as the first row |
| SCK, SDT (a light drop, live) | CAN drop, lights socket | as the rows above, from the other side |
| anything | trunk head (panel J7) or optical inlet (J2) | Ways 3 and 4 are empty on the board: nothing. The lead is powered from the wrong 24 V point (see F3 above). |
| trunk head or optical feed lead | any socket | The lead has no wire on ways 3 and 4: nothing. |

**6-way XH**: only the power link. It enters no 4-way socket and there is no second 6-way XH.

**4-way PH** (bus B drops, the USB lead):

| lead | in | result |
|---|---|---|
| USB lead | a bus-B drop | The Pi's USB 5 V meets the bus's 5 V (the bus side is behind a 0.5 A limited switch); CAN_H / CAN_L, 0 to 3.3 V, meet the Pi's D- / D+. No damage; neither link works. |
| bus-B drop | motor board J4 (USB) | Way 1, the bus's 5 V, is not connected on the board; the CAN pair meets the MCU's USB pins at 0 to 3.3 V. No damage. |

**6-way PH**: only the Pi's 5 V lead. **8-way** XH: only the motor-tee trunk.

The one row worth a label is the second: a motor drop or the bus-A head plugged into a light
drop on the Pi cap. Mark the two light-drop leads at the Pi cap end.

## Twist the leads before crimping (2026-11-01)

Twist every lead that `src/wiring.py` labels twisted, at about one full turn per 25 mm: rail
with its return, CAN_H with CAN_L, the two power-button throws together. Leave about 20 mm
straight at each end for the fan-out into the housing. Cut to the length
`python3.12 -m tools.lead_cuts` gives, which already allows for the twist: a 25 mm lay uses up
1.3 to 1.8 % of the wire, so a lead cut to its routed length comes out short. Stock USB leads,
the UI ribbon and the shielded pickup cable are not twisted.

## Pickup piece: set the retention screw on the bench, and clear the leads before it slides

- **The retention screw is an M4 x 20 button head driven from -Y, through a slot in the
  piece's -Y skirt.** With a short pickup (96.5 mm) it is screwed right in and its head sits
  inside the skirt; with the longest (102 mm) it is backed out 5.5 mm and the head stands
  3 mm OUTSIDE the skirt. Either is right. Set it with the piece on the bench, before the
  piece goes into the body: once the piece is in, the head is under the deck.
- **The piece slides the whole length of the body, in and out the keyhead end**
  (`python3.12 -m tools.check_deck_slide`). Nothing fixed stands in its way, but two leads
  do unless you move them: the UI ribbon and the fret-light lead stay in the body when the
  mid and keyhead panels come off, and both lie at the height of the pickup's plate
  (6-16 mm under the deck). Push them down against the chassis floor, or lift them out
  over the rail, before the pickup piece moves.
- **Order out:** strings, nut block and keyhead endplate, keyhead panel (slide it about
  249 mm out, then unplug the fret lead at the Pi cap; see below), mid panel with the UI station on it (unplug the ribbon), then the bands and the
  pickup piece (unplug the pickup lead). In is the reverse.
- **Tight spots on the way** (as drawn, plate at the bottom of its travel): the deck's -Y
  edge passes 0.3 mm from the optical board's USB cable. Dress it flat. The jack screws'
  tips used to pass 0.3-0.4 mm over the foot-light lead; the M3 x 16 jacks stop 3.2 mm
  higher (derived from the screw length, not re-swept).
- **The three height jacks are M3 x 16 socket head cap screws (2026-12-01), 2.5 mm key.**
  - Heat-set an M3 insert into the top of each of the plate's three bosses (pocket 4.75).
  - Drop each screw into its pocket in the top of the pickup piece and thread it into the
    plate from above. The head turns in the pocket and never tightens against anything.
  - With the deepest pickup (22 mm) the plate sits at the bottom of its travel and each
    screw engages 2.9 mm of its insert. That is enough for a pickup's weight.
- **The plate cannot be lowered off its screws: it lands on two rails (2026-12-01).**
  - WHAT: each end wall of the pickup piece has a 45 degree rail along its bottom edge, and
    the plate's two X edges are chamfered underneath to sit on them. The rails catch the
    plate 0.07 mm under its lowest setting.
  - **The plate goes in like a drawer, from +Y,** on the bench, before the pickup and the
    jack screws: lay its two long edges on the rails beyond the walls' +Y ends and slide it
    -Y until its -Y arm meets the skirt. It no longer comes up from below.
  - **A jack screw backed out too far** rises out of the deck top and lets go. The plate
    stays on the rails with its insert under the hole: press the plate up lightly from the
    pickup opening and thread the screw back in from above. Nothing has to come apart.
  - WHY: before the rails, a screw backed out past its insert dropped that corner of the
    plate, and reaching it meant taking the +X endplate off.
  - WHY M3: the M4 button head's 8 mm pocket left a 0.35 mm wall beside the pickup opening.
    The M3's 5.9 mm pocket leaves 1.6 mm (the two +Y jacks also moved 0.2 mm outward).

## The fret-light lead is plugged in before the keyhead panel slides home

The keyhead panel carries the fret board, and once it is home the Pi cap's J3 is under it.
So the lead goes in with the panel partway on (`src/led_leads.py`, fret_plug_slide):

1. The mid panel is home and the UI ribbon is already in the Pi cap's J5.
2. Slide the keyhead panel on until its +X edge stops about **249 mm short of home**: 40 mm
   -X of J3, enough for fingers and the XHP-4 housing.
3. Plug the lead into the fret board's J1 and the cap's J3. J1 is on the panel's underside
   at the -X end and its mouth faces -Y, through the gap at the end of the board's -Y wall.
4. Slide the panel home. The lead is cut 324 for step 3, so about 240 mm of it is spare at
   home: lay it down flat in the bay as the panel goes, below the panel's underside
   (z -18.8; nothing higher than the cable trough's lip).

Out is the reverse: slide the panel 249 mm out, then unplug J3.

## The Pi's USB-A plugs go in after the mid deck panel is on

The UI station rides the mid deck panel, and that panel slides on from the keyhead end
past the Pi. The two leads that plug into the Pi's USB-A ports (from the motor board and
from the output panel's hub) stand up out of the bay to reach those ports, into the path
the station's underside sweeps.

* Before sliding the mid panel on: leave both USB-A plugs unplugged and lay the leads down
  in the bay. Nothing should stand higher than the cable trough's lip.
* After the panel is home: plug the UI ribbon into the Pi cap, then the two USB-A plugs.
  The keyhead panel is still off, so the Pi is open from above.
* Coming apart is the reverse: both USB-A plugs and the ribbon out, leads laid down, then
  slide the panel off.

## Pickup region panels: groove floor kept, discs in the chassis too, blade notches (2026-12-11)

Revises "The pickup region's panels lift off on magnets" (2026-12-10).

* **Groove:** keeps a 3.2 floor over the wall bar's channel along the whole region (ties the
  wall's two cheeks; the 12-10 groove ran down to the bar). The panels' tongues stop 0.3 over it.
* **Chassis discs:** K&J D31-N52 (4.76 x 1.59), glued flush with **epoxy** in blind pockets in
  that floor, 1.6 of plastic under each (glue to the plastic only, never to the removable bar),
  12 a wall (24 in all). Glue them **all the same face up**: mark one face of a reference disc and
  let each new disc snap onto it to tell which face is which.
* **Panel discs:** K&J D32-N52 (4.76 x 3.17), glued face-flush in the tongue tips, each one
  **attracting** the chassis discs (check against a fitted chassis disc before the glue sets):
  fillers and the optical panel one a side, the pickup panel five a side (24 in all).
* **Hold:** about 1.9 N a disc pair: a filler ~3.8 N (it weighs ~0.2 N), the pickup panel ~19 N
  plus the pickup's weight, the optical panel ~3.8 N (hold it down while unplugging the ribbon).
* **Off:** at the middle of every panel place there is a notch, 2.6 wide and 1.0 deep, in the -Y
  wall's top outer edge. Put the terminals' 2.0 mm flat blade in flat, under the panel, and turn
  it a quarter turn: the -Y edge lifts about 1.6. Keep lifting that edge: the panel pivots on its
  +Y edge and the -Y tongue comes free at about 2.4 deg of tilt; then lift it away.

## Anchor plate screwed through its end folds (2026-12-10, replaces "anchor plate on screw shanks")

* **Change:** the anchor's end folds get four laser-cut Ø4.4 holes each, cut with the blank. The
  eight M4 x 10 button heads go through those holes into the wall bars, each head down on the
  fold's inner face. The printed depth-guide bosses on the walls are gone.
* **Why:** the holes set the tray's position in X and Z, so it can't shift on the shanks; and
  the heads now sit 7.8 mm further -X (x -195.5, 2T + r off the web, JLCCNC's hole-to-bend
  rule), inside the folds. That frees the slide room the brain board needs to come out -X with
  the +X endplate on (board end to fold edge 27.1, it needs ~23.1).
* **Wall bars:** the tapped holes move with the screws (x 10.2 past the web's +X face); same
  heights, z -24.9, -47.9, -70.89, -93.89. Re-drill new bars by the updated jig numbers.
* **Order:** slide the bars in; drop the anchor tray in from above against the reference ribs;
  then the eight screws from inside the empty body, through the folds, snug. To take the tray
  out, all the drivetrains come out first, which leaves room for the key.
* **Re-quote:** the JLCCNC anchor quote (2026-11-24) was for the blank without these holes.

## The pickup region's panels lift off on magnets (2026-12-10)
> **REVISED (2026-12-11):** groove floor kept, discs in the chassis, notches instead of the rebate; see the 2026-12-11 section.

* **Which:** every deck panel +X of the UI's panel (`deck_3`): the pickup panel, the six fillers
  and the optical panel. The fret panels and `deck_3` still slide on their dovetails.
* **Before fitting:** glue a K&J D32-N52 disc (4.76 x 3.17) into every pocket in the tongues'
  tips, face flush (40 per instrument: pickup 12, optical 4, each filler 4). Same pole out on
  every disc is not needed: each pulls on the steel wall bar, not on another magnet.
* **On:** drop the panel straight down into its slot, the tongues into the wall grooves. The
  discs pull it onto the walls; the panels either side hold it in X.
* **Off:** a flat blade into the rebate along the -Y wall's outer top edge, under the panel's -Y
  edge; lever it up and lift it away. Hold the optical panel down while unplugging its ribbon.
* **Why:** to reach the brain board without taking the +X endplate off (with `deck_3` and the
  fret panels slid off -X).
* The groove floor there is the bare top of the steel wall bar.

## The UI clamp: tongue at the knob, screw at the -X end (2026-12-10, replaces 2026-10-30)

* **Where:** the UI station, on the mid panel (`deck_3`), with the panel off the instrument and upside down.
* **Do:** seat the display in its pocket and the board on the deck's posts and spigots, with the
  ribbon plugged at both ends. Enter the clamp's thin tongue (by the knob) into the keeper beside
  the board's +Y edge, heading +Y, with the -Y side and the -X end of the clamp held low. Swing
  the rest up onto the two spigots, then fit the one M4 x 10 button head up through the block
  at the clamp's -X end (its head sinks into the block's counterbore) into the deck's insert.
  Same 2.5 mm key.
* **Why:** nothing may hang below the clamp's underside by the knob. To lift the brain board
  out, `deck_3` now slides off -X past the anchor plate, and the old M4's head there (-18.1)
  would have hit the plate's top fold (-16.6). The -X end never crosses the plate. The screw
  is not visible from the deck top.
* **Coming apart:** the M4 out, swing the -X end down, draw the tongue out -Y.
* The old 2026-10-30 note below is superseded.

## The UI clamp: tongue first, then the one M4 (2026-10-30)

* **Where:** the UI station, on the mid panel, with the panel off the instrument and upside down.
* **Do:** seat the display in its pocket and the board on the deck's posts and spigots, with
  the ribbon plugged at both ends. Enter the clamp plate's -X tongue into the keeper past the
  board's -X edge, heading -X, then swing the +X end down onto the spigot and fit the one M4.
* **Why:** the deck can only reach the board in the two wings either side of the display, so
  the M4 holds the knob's end and the keeper holds the power button's end.
* **Coming apart:** the M4 out, swing the +X end away, draw the tongue out +X.

## The display's ribbon: into the module first, and check pin 1 before power (2026-10-19)

The display (NHD-2.7-12864WDW3-M) joins the UI board by a 50 mm, 20-way flat cable
between two sockets: the Molex on the module's back and J1 on the board's +Y edge. Both
are slide-lock sockets: pull the dark actuator out about 1 mm, slide the cable in fully,
push the actuator home. Build the station with the mid panel upside down on the bench.

1. **Cable into the module first**, before the module goes into its pocket. The bare
   contacts face the MODULE's board (it is a bottom-contact socket), and the blue stiffener
   faces away from it.
2. **Module face-down into the deck's pocket.** The cable now leaves its socket toward
   the module's centre.
3. **Other end into J1.** Hold the UI board near its posts, contacts DOWN toward the UI
   board (also bottom contact). It is a same-side cable, so it goes in this way without
   twisting. If the contacts face up at this end, the cable is a reverse (type B) one:
   it is the wrong cable.
4. **Board onto its posts and spigots**, and let the slack form a loop under the
   module's centre, away from the board. Do not fold it flat or crease it.
5. **Clamp on.** Its two arms go either side of the loop, not across it. Then the screw.
6. **Before the first power-up, check pin 1 with a meter.** The module's socket has its
   pin 1 marked on the module's board. It must ring through to GND on the UI board, which
   is way 8 of J2, the Pi ribbon header. If it rings to +3V3 (way 10) instead, the cable
   is reversed end to end and would put 3.3 V on the module's mode pins: stop. The
   module's pin-1 side is confirmed (Newhaven's drawing and their photo of the -M's
   back agree), so a wrong reading here means a wrong cable, not a wrong design.

Coming apart: clamp off, board off its posts, then release J1's actuator before pulling
the cable. Molex rate the module's socket for 30 insertions, so take the cable out of
the module only when the module itself is being replaced.

## The motor controller drops in from above and lands on a post under J3 (2026-10-29)

The motor board slides straight down (+Z to -Z) into its guides behind string 1's motor:
- a channel takes its -Y edge (the edge away from the motor);
- two short posts on the floor take its +Y edge;
- its face sits flush on string 1's motor.

Nothing is screwed. The keyhead deck panel's rib, 0.8 above the board's top edge, stops it
lifting, so **seat the board before that panel goes on**. Sight down both faces as it drops:
nothing on the board should touch a guide on the way in.

**It comes to rest on a printed post under J3** (the 6-way white header, the 24 V link to
the brain board): the housing sits on the post's top. Its bottom edge then hangs 0.34 above
the underside, so J2/J6 can be squeezed from below. The post stands under the header only, so
J3's lead can be plugged in before the board goes down or after. It holds with the legs on or
off. (It used to rest on the -X/-Y leg's adapter; the 7.5 pulley standoff moved the
board off it.)

## Pickup lead into J8, brain board R2: from -Y, over the board (2026-10-29)

On the R2 brain board the pickup's screw terminal (J8) is **turned to face -Y**, into the
board. With the board down on the chassis floor, a +Y entry would sit inside string 10's
belt-clamp travel. So:
- Bring the pickup lead down beside J8 and over the top of its housing. Drop it in front of the
  terminal's -Y face, on the board side, and push the two stripped cores (6-7 mm) straight in.
- **The braid (shield) goes to the GND way, the core to HOT.** Read them off the silk pinout,
  not off R1: the turn SWAPPED the two screws, so on R2 GND is the +X screw, the one nearer
  the board's centre.
- Tighten the M2.5 screws from above (0.4 N m). Keep the lead's jacket over the board, not
  hanging off the +Y edge: that side is the clamp's travel.
- **Boards from 2026-12-01 carry the smaller 2.54 mm plug at J8** (the motor plugs' family, 2 ways):
  M1.6 slotted screws at 0.1 N m, strip 5-6 mm, 26-20 AWG. A pickup lead thinner than 26 AWG is
  folded back on itself before it goes under the screw. Unplug it to rewire on the bench.


## R1 boards in hand, on the bench (2026-10-30)

The design shows the R2 boards only. Until they arrive, the R1 boards are a bench stop-gap:
- **Pi cap:** the Pi sits loose at an angle.
- **Brain board:** it stays outside the instrument.
- **Optical board:** it goes on the same two mount holes and lines up with the strings; its tail may spill over the edge.
- **Motor board:** its J4 is a 4-way PH, so the Pi link is the crimped USB-A to PH lead (the R1
  table under the lead colours). Its J7 sits low: lights-lead ways 3 and 4 are under the floor's top,
  so on the bench the lead goes in before the board is stood in the chassis. Bus B's J2 / J6
  are 14 mm nearer the -Y body adapter than R2's: pull those plugs with pliers.
- **Pi cap 5 V current (2026-11-20):** the ordered copper's +5V_PI path (J2 to J1) narrows to a
  1.0 mm neck, about 3.3 mm long, near (114.3, 93.5-96.8). Keep the Pi and its peripherals under
  about 2.3 A continuous, not the 3 A budget. The other R1 power paths checked fine against the
  ordered gerbers.

## Foot lights: plug the lead in first, then slide the strip in from +X (2026-10-29) — v1, historical

The two foot-light boards (src/foot_light.py) slide along the channel over the light window,
LEDs facing down. They go in from the **+X (bridge) end**, with the bridge endplate off. The
keyhead can stay on.

- **Why from +X:** string 1's motor stands in the strip's lane. Board A is notched round it and
  is narrow from its -X end up to the end of that motor's faceplate wall. Everything else on
  both boards is full width and cannot get past that wall. Going in from +X, only A's narrow
  end ever reaches string 1's motor. **Never push either board in from -X:** it jams against
  string 1's faceplate wall.

1. **On the bench, plug the foot-light lead into board A's J1** (the 4-way XH on A's tail, its
   mouth facing -X).
2. **Feed the lead's free end into the channel at the +X end and draw it through to the -X
   end.** The lead goes in AHEAD of the board: J1 is on board A's leading end, so the lead
   leads too, and nothing on the board ever passes over it. At the -X end it comes up beside
   string 1's motor, +Y of its faceplate wall. With the deck panels off you can lay it in
   from above instead: the plug drops through between the lips.
3. **Slide board A in from +X, tail first, LEDs down,** drawing the lead's slack out at the -X
   end as it goes. It is home when its -X end meets the two stop blocks at the channel's -X
   end. The plug and the lead leave between them.
4. **Slide board B in from +X, its pogo end first, and push it home against A.** The four
   seam pogos compress tip to tip, and they push B back +X when you let go, so hold it there.
5. **Slide the bridge endplate on (-X) while still holding B home.** Its fin stands across the
   slot's +X end and becomes B's stop. It meets B end-on as the endplate slides home and
   pushes a B left a little proud the last few millimetres home.
6. Take the lead's free end up to the Pi cap's J6 (foot light drop, XH 4: `24V, GND, SCK, SDT`).

**Removal is the reverse:** slide the bridge endplate off +X (the pogos push B out a little), slide B
out at +X, then A, letting the lead follow it back through the channel.

## The brain board goes in low, short of home, and slides +X under string 10's seat (2026-10-29)

The brain board (`output_panel`) lies on the chassis floor now: its cradle's plate rests on
the floor and the board stands only as high as its M4 insert's anchor needs (underside at
z -62.85, the pins' cut ends 2.7 above the plate). Over it, the bridge endplate's screw rail
runs on across string 10's bearing seat at the seat's own depth, so that seat is whole like
the other nine. That shelf covers the board's +X 23 mm, so the board cannot go straight down.

1. Plug the leads into **J7 and J10 first**, on the bench or with the board in the bay: J10
   ends up under the shelf, with no room to get a plug onto it from above.
2. Lower the board into the bay **about 25 mm short of home** (-X), connectors toward the
   panel, its -Y edge against the -Y rail's inner face.
3. **Hold it about 4 mm up** off the cradle's corner pads and slide it +X under the shelf.
   Its pins stand 3.4 below it and would drag across the pads at their height.
4. A few millimetres short of home, let it down onto the pads. Push it home: the USB-C, the
   barrel and the TS jack's nose go into their panel holes, and the board's edge meets the
   panel.
5. One M4 button head goes down through the board's ear into its insert (2.5 mm key). The
   TS jack's nut goes on from outside.

Out is the reverse: nut off, screw out, then pull it -X until it is clear of the panel, lift
it 4 mm, slide it out from under the shelf and lift it out of the bay.

## Nut plate stand-ins: seat the dowel in the cradle first (2026-11-03)

Until the steel nut plates arrive, each string gets a printed stand-in (`pctg/nut_slide_insert.step`,
x10): the same outline, with a cradle for a Ø4 x 4 dowel where the steel plate's crown is.

1. Drop the dowel into the cradle from above and push it to the bottom. Its top is then where the
   steel crown's top will be.
2. Keep a finger on it until the string is over it; the string then holds it down in the seat.
   No glue (the instrument has none), so the stand-in comes apart again.
3. The stand-in fits the same pocket and takes the same height and side screws, so swapping in a
   steel plate later is: string off, stand-in out, plate in, string on. Nothing is reprinted.
- **Why:** a printed crown-to-shelf height cannot hold the 0.025 mm steps between the thin strings,
  and a glued dowel adds its own error. The stand-in is for the bench, not for levelling.

## Optical leads: 24 V through the cable hole first, then the USB lead (2026-10-30)

On the R2 optical board both leads reach the brain board through one closed house-shaped hole
in the bridge endplate, under the closed cable hole in the optical board. It is sized to pass
one plug at a time, so the order matters:

1. Feed the **24 V lead** through first, with the XH-4 housing (the bigger plug) going through
   on its own, and lay the pair along the hole's -Y wall.
2. Then feed the **USB lead's** head through flat, beside the pair. Its ribbon stays in the hole.
3. The USB-C plug at J1 needs the wider pocket at the top of the hole: it backs off -Y into it
   to come out of its socket. Leave the pocket clear.

## Brain board R2: the panel USB-C port works both ways (2026-10-30)

The panel socket J1 is one port with two jobs. Plug a computer in and it reaches the Pi, as before.
Plug a USB device in (an audio interface such as a Shure MVX2U) and the board powers it, up to
1.5 A, and connects it to the hub. Nothing to set.

- J8 takes a **flat-blade** screwdriver now (slotted M2.5, 0.4 N m), wires 24-12 AWG.
- Bring-up: with a device on J1, check VBUS at the port, the device's current on the inlet monitor,
  and playback from Linux. Then a computer on J1 must still see the Pi's gadget port.
- Bring-up: with no firmware loaded, J1 must still reach the Pi from a computer (the mux rests there).
- Firmware flashing is over the Pi, hands-free, through the hub's fourth port. The pads TP1-TP5 are
  only for first bench bring-up.

## Keyhead: the wrap rod slides in by hand, no reaming

- **Where:** `keyhead_endplate`, the row of bores through the end blocks and all the fingers, and
  `nut_wrap_rod`.
- **Do:** slide the rod in from the keyhead's -Y face until it stops against the wall at +Y, by hand. If
  it binds, clean the tight bore with a round file. Do not ream the bores. To take it out, strings off,
  push the 2.5 key's long arm all the way into the small hole in the keyhead's +Y face: the rod's -Y end
  then stands about 7 mm out of the -Y face to grip.
- **Why:** a bore printed about 0.1 out of line is fine. The rod is stiffer than the fingers, so a high
  finger takes more at first, then creeps a little and hands the excess to its neighbours and the end
  blocks. Expect the rod to settle 0.1-0.2 mm in the first weeks at tension; retune.

## Sideways inserts: start each one square with the iron, they do not drop in (2026-11-05)

- **Where:** every M4 heat-set pocket that runs sideways to its part's print direction (a teardrop
  hole): on the keyhead, the ten height-screw pockets in its bottom face. Pockets along the print
  direction (round holes, such as the keyhead's side screws) are unchanged and still drop in.
- **Do:** set the insert on its pocket's mouth, check it stands square to the face, and press it in with
  the iron the whole way. It will not drop into the pocket on its own first.
- **Why:** teardrop pockets are 5.7 now (cadkit default, was 5.8), because an overtightened keyhead
  height screw pulled its insert out of a 5.8 pocket. Still tighten the height screws at light force
  only (see Stringing, step 4).

## Stringing: ONE wrap over the rod, then the side screw (2026-11-03)

- **Where:** every string, `nut_wrap_rod`, `nut_plate_*` (or the printed stand-in), the M4 x 40 height
  screws under the keyhead and the M4 x 10 side screws in its -X face.
- **Do, for each string:**
  1. Back the string's height screw off **5 turns** with the 2.5 key, from under the keyhead (the plate
     drops about 3.5 mm). Back its side screw off a few turns too.
  2. Bring the string in over the crown and over the **top** of the rod, then push the end down the -X
     side and on under the rod: the plate's curved RAMP turns it and it comes up the +X side by itself.
     Take it over the top again. That is **one** wrap: the second pass lies on the **-Y** side of the first
     and never on top of it. (The printed stand-in has the same ramp, but plastic does not let a string
     slide well: if the end jams, back the screw a few more turns and lead the end round with a pick.)
     Backed off this far the screw head hangs out under the keyhead. That is fine while stringing: once
     the string is clamped (step 4) every head is back inside the chassis. Strings 1 and 2's heads sit over
     the -X/+Y leg's body adapter: slide that leg out to its service hole first (you need it out to reach
     those two screws with the key anyway), or the heads cannot drop.
  3. Let the tail drop straight down the -X side of the rod, into the slot behind the plate.
  4. Hold the string tight with pliers and run the height screw up until the plate stops rising (the
     shelf meets the strand under the rod: the screw goes from free to stopped). Stop there, at LIGHT
     force (fingertips on the key's short arm). This screw only SETS THE HEIGHT; cranking it can flatten
     a wound string's wrap and read it as a thinner string. The side screw does the holding.
  5. Slide the tail down its slot into the plier window (the 20 mm tall slot across the bottom of the
     -X face) until it stops on the window's floor.
  6. Mark the tail level with the window's TOP edge. Pull it back out and cut it **10 mm below the mark**.
  7. Put it back. It now ends half way down the window: 10 mm of tail to grip, 10 mm of window below it
     to be pulled down into.
  8. Grip the tail in the window with pliers and pull it down firmly. Holding it there, tighten the side
     screw (2.5 key, -X face) until it pins the tail against the plate. Use the key's ball end: it is
     enough, and it cannot overload the heat-set.
  9. Bring the string to pitch. After the strings settle (a day or two), re-snug both screws once.
- **Why:** with one wrap only one strand ever crosses under the rod, so the plate can only stop on one
  string diameter and the height comes out right. The wrap leaves about 97 N at the shelf (friction 0.15);
  the shelf pinch and the side screw share it, both steel on steel.
- **Side-screw heat-sets:** each sits at the floor of an Ø8.4 recess in the -X face. Press the M4 insert
  in through the recess until it is flush with the recess floor; a printed bore runs on behind it to the
  tail slot.
- **Screw heads:** each side screw's head sits inside its recess, below the -X face, for every gauge
  through a .080. Tightened on the lightest string it stands 0.5 clear of the recess floor.
- **Gauges:** every pocket is the same 4.4 mm (no wider slot for string 10). String 10's single wrap of a
  .070 fills it with about 0.2 either side; a .080 does not fit there now.
- ⚠ **Not tried yet.** Threading under the rod in a 4.4 mm slot is still unproven for the heavy strings.

## Two-filament prints: one file, a filament per part (2026-11-03)

- **Where:** `petg-gf/chassis_0..2.step` (each holds `chassis_N` and `chassis_N_light`) and
  `pctg/top_plate_N.step` (each holds `top_plate_N` and `top_plate_N_color`).
- **What:** import the ONE file. Bambu loads it as one object with two named parts, both on
  filament 1. Set each part's filament in the object list (right-click > Change Filament):
  `chassis_N` PETG-GF, `chassis_N_light` clear PCTG; `top_plate_N` clear PCTG,
  `top_plate_N_color` the colour PCTG. Don't move, re-orient or arrange the parts apart.
- **Why:** each pair is one print, welded where the two filaments meet (the light window is keyed
  into the chassis brick by brick). The file already has them in place and on their bed face; split
  them and the weld is gone.

## Motor board R2: USB-C for the Pi link, J7 up, bus B moved (2026-11-03)

- **The Pi link is a stock USB-C to USB-A lead** into J4, a vertical USB-C whose mouth faces
  away from the board. Plug it in before the top panel goes on; its plug stands about 20 mm
  off the board, over the Pi cap.
- **J7 (the lights lead) is above the floor**: all four ways clear its top, so the lead plugs
  in with the board already standing. No floor trench.
- **J2 / J6 (bus B) moved 14 / 15 mm +Y along the bottom edge**: a finger reaches each plug from
  below past the -X/-Y body adapter.
- **Nothing to do by hand to flash it.** The same J4 lead is how the Pi programs the board, first
  flash included: J4 is a USB-serial chip (U7), and the Pi works BOOT0 and reset through it. The
  board shows up on the Pi as a serial port (ttyUSB), not as the R1 board's ttyACM. The pads TP1-TP6
  are only for a board that is dead. On the Pi, in firmware/motor_ctrl: `make REV=2 isp` writes the
  loader (a new board, or a lost loader), then `make REV=2 usb` the application. If the Pi finds the
  wrong ttyUSB, name it: `MOTOR_PORT=/dev/ttyUSB1 make REV=2 usb`.


## Pi cap R2: riser first, then the cap; plug the ribbon before the cap goes on (2026-11-03)

- **The riser (Adafruit 4079) goes on the Pi's GPIO header first,** pressed fully down onto the
  header's base, then the cap onto the riser. Both are straight 2x20 sockets; check pin 1 against
  pin 1 before pressing (the cap only fits one way over the Pi).
- **The cap now sits wholly over the Pi.** Its four power/light plugs (J2 Pi 5 V, J3 fret drop, J4
  lights, J6 foot drop) all go in from the same side, the side away from the motors.
- **The UI ribbon (J5) plugs in at the Pi's SD-card end,** its socket facing away from the Pi. Plug
  it before the keyhead panel goes on.
- **The ribbon makes two 45 degree creases** under the deck, a step of about 38 mm toward the
  motors, so it reaches J5's line: crease it flat, the conductors keeping their order, then
  bend it down over the cap's end onto the socket.
- **R1 (bench) has no riser:** its cap sits directly on the header and hangs past the Pi's edge.


## Lever boards: first flash on the bench, then a slot and a calibration each (2026-11-03)

- **Flash each board on the bench before it goes into its housing** (`make swd` in
  firmware/lever_sensor, the lever jig and the WCH-LinkE). It writes the CAN loader and the
  application together. It is the only time a lever board needs a probe; it has no USB, and
  nothing on it listens until it has firmware. Every later update goes over the bus, with the
  board in place: `make can SLOT=n`.
- **Give each its lever while it is still alone in the jig.** The jig is powered from `motor_ctrl`'s
  bus B drop, so the freshly flashed board is on the bus by itself: `python3 -m publicbench.levers
  list` shows one uid and "slot -", and `python3 -m publicbench.levers assign <uid> <slot>` gives
  it the lever it is going into (stored on the board at once). Write the slot on the board's
  housing label. A board already installed can be moved later with the same command.
- **Calibrate each lever in place:** `python3 -m publicbench.levers cal <slot>` asks for the lever
  at rest, then at full travel, and stores both on the board. Re-run it after anything that moves
  the magnet or the board.

## Copedent: write the table once, and power off with every control at rest (2026-11-03)

- **Slots follow `bench/publicbench/copedent.json`:** pedals 0-4 left to right, knee levers 5-10
  left to right from the seat. Assign each lever board the slot of the control it sits in (see
  above); the copedent finds a control by its slot.
- **Write the table once the motors are in** and every lever is calibrated:
  `python3 -m publicbench.copedent --write`. motor_ctrl keeps it in flash and plays from it at
  every power-on, with or without the Pi.
- **Power off with every pedal and lever at rest.** At power-on each motor's position is taken as
  its string's open pitch (the screw holds the carriage while the power is off). A string powered
  off with a pedal down comes back off pitch until it is retuned.
- A bench run that wants the motors to itself sends `P 0` to motor_ctrl first (`P 1` gives them
  back; a power cycle does too).

## Lever boards from 2026-11-03 on: IN and OUT differ, and the first flash is over the bus

- **J1 is IN (toward motor_ctrl), J2 is OUT (toward the next board).** Silk says so. J2's 5 V
  way is switched by the board, so a board plugged in backwards still runs, but it no longer
  holds the next board dark. That breaks the in-order power-up the bus flash relies on
  (docs/lever-usb-flash.md).
- **No jig is needed for the first flash** on these boards. Fit them blank, plug the chain, and
  the Pi loads each board in chain order over the bus wires. The bench section above applies to
  the rev 1 boards (CH32V203G6U6), which have no USB.
- **Termination switch:** still ON only on the last board of each arm. It now acts through the
  pair switch, so a terminated board can be flashed too.

## motor_ctrl R2 from 2026-11-04 on: J2 is the pedals, J6 the levers

- **J2 takes the pedal arm and J6 the lever arm, never the other way round.** On R2 each arm has
  its own switch and its own 5 V (docs/lever-usb-flash.md), and the firmware and
  `publicbench.leverisp` name them: arm 0 = pedals = J2, arm 1 = levers = J6. Swapped, the
  instrument still plays, but flashing then powers and switches the wrong arm.
- **Flashing a blank board takes motor_ctrl's link down for ~15 s** (the flash window). The
  board brings the link back by itself; the Pi waits it out.

## +Y legs' service position: two distances (2026-11-06: shorter, the walls are wider)
To get at what sits over a +Y foot, back its one leg screw out, slide the foot outboard until
its SECOND hole lines up with the screw, and drive the screw back in.
- **Bridge (+X) end: 16.95 mm** (`legs.SERVICE_SLIDE`), which clears string 1's access channel.
- **Keyhead (-X) end: 4.85 mm** (`legs.KEYHEAD_SLIDE`), which clears the nut height screws' key paths.
- Both were 9.6 longer (26.55 and 14.45) until the side walls grew 9.6 outward around the steel
  bars (2026-11-06): the legs stand flush with the wider walls, so they start that much further out.
- **The leg screws sit in the same place at both ends** (`legs.LOCK_PIN_DY`, now 7.5 out from the
  leg's centreline, was 8.91). Reprint the end chassis sections, both endplates and the body
  adapters together: parts drilled for the old position won't line up.

## Plank bench: string 1's whole drive on a wooden plank (2026-11-07)

- **Where:** `src/plank_bench.py`. Print every STEP as it is posed (PETG-GF, no supports):
  `coupons/plank_head.step` on its base; `coupons/plank_station.step` on its **+X face** (the face
  toward the bridge end), building -X like the instrument's bridge endplate, so the room, lane and rail
  run along the build and every vertical hole is a teardrop.
  There is no cap and no rod plug any more (`plank_cap.step`, `plank_rod_plug.step` are obsolete).
  The head is the instrument's own coupon motor bay on a pad its own size, a wood-screw tab out each
  side at each end, and the crown tower. The bought and printed hardware is the
  instrument's own: string 1's 573-tooth GT2 belt and its clamp, `screw_pulley_hi`, `motor_pulley`,
  the Tr8x2 screw (36.28), the H-nut, an NRB 3.5 x 29.8 guide rod, two 688ZZ (thrust
  and bridge), a Ø8 shaft (the 100 mm one fits: its bore runs out through both faces), a Ø4 x 4 dowel
  for the crown, and the SERVO42D.
- **Extra hardware:** the bay's M4 x 10 button + heat-set (the tee board's hold-down, as in the body),
  8 x #8 flat-head wood screws (the watering-backpack ones, Ø9.3 head), long enough for the
  plank less 1-2 mm (a 38 mm 2x4 takes 1-1/4"), and a guitar tuner.
- **The plank:** a 2x4 (or anything as stiff) at least 900 mm long, with a **1/2 in hole drilled
  through it** under the screw: screw the station down first and drill through the hole in its floor. Both bases' +Y faces sit flush with
  the plank's +Y edge. The crown dowel's centre to the bridge-bearing axle's centre is **607.0 mm**
  along the plank: that is the scale length, and the only measurement to make.
- **Tuner:** in the plank, on the string's line, 150-300 mm -X of the crown. Nearer than 150 the tail
  breaks over the crown steeper than it needs; further than about 340 it breaks under 15 degrees.
- **Station order:**
  1. Slide a 688 flat into the bay (the open side under the rail, a bearing wide) and push it up into
     the rail's seat until it stops on the lip.
  2. Screw the station down (four wood screws, two down each side flange) and drill the plank 1/2 in
     through the hole in the station's floor.
  3. Slide the H-nut into the changer room from -X (flange up, long way along X) until its -X ear is
     under the rod bore. Press the guide rod down the slab bore, through the ear, into its socket:
     its fit in the bore holds it (nothing goes over it).
  4. Thread `screw_pulley_hi` onto the screw's foot (a few turns). From under the plank, push the screw
     up through the hole and the 688 until it meets the nut, then turn the pulley (in the bay) to run the
     screw up through the nut. Keep going until the pulley jams up against the bearing's inner ring.
  5. Drop the bridge 688 into its pocket from the top and slide the Ø8 shaft through the station
     along Y, through the bearing. Nothing else holds it: the string load pins it.
  6. String: the ball end goes under the nut's +X ear. Through the window in the station's +X back
     wall, push the free end up through the ear's hole, up the slot past the bridge
     bearing's +X side, and over its top.
- **Head order:** the motor bay is the instrument's, so the motor goes in as it does in the body: drop
  it in (pulley on), pilot into the faceplate wall's slot, and hold it down with string 1's CAN tee
  board and its M4 x 10 into the post's heat-set. Seat the crown
  dowel in its cradle. Screw the head down (four wood screws, one per tab, before the belt goes on).
- **Rebuilding:** `python3.12 -m src.plank_bench` writes the STEPs in seconds. The bay and the tee
  board come from `src/plank_bench_frozen/` (BREPs taken once from the instrument); after a change
  to the instrument's motor bay or tee board, re-take them with `python3.12 -m src.plank_bench --freeze`
  (minutes: it imports the motor bank and the wiring).
- **Then** the belt and its clamp, exactly as on the instrument (nut at the top of travel, clamp 5 mm
  off the screw pulley), and the string over the crown to the tuner.
- **Why:** to run one string's drive at full tension without the instrument: every part is drawn at
  the instrument's own coordinates (string 1), so belt length, twist, carriage travel and break are the
  real ones. Two differences: the string runs straight down the plank instead of fanning 13.5 in Y,
  which shortens its speaking length by 0.15 mm; and the motor stands on the plank about 15 mm higher
  against the screw pulley than the motor bank holds it (user: the station as low on the wood as it
  goes), so the belt runs about 1.5 degrees off level. It is still 573 teeth.

### The axial rig: the string's pull on the screw's axis (2026-11-08)

On the first station the string pulls the nut's +X ear, 8 mm off the screw's axis. At 147 N that
tips the nut on its thread and it grabs: the drive skipped and struggled both ways, and a loose nut
on a screw grabs the same way under a twisting load (user). This station puts the pull on the axis.
Same head, same screw, pulley, belt and motor positions; print `coupons/plank_station_axial.step`
(builds +X → -X, its +X face on the bed, like the first) and `coupons/plank_yoke.step` (builds +Z → -Z, its roof on the bed, as exported).

- **The yoke** sits on the nut's flange (flange up, long way along X) and is held by both ears: two
  M3 x 12 socket heads (the belt clamp's) up through the ears, SELF-TAPPING into Ø3.2 holes in
  the yoke's -Z face (the face on the flange; no inserts on this prototype). A Ø10.6 x 1.8 round recess in that face takes the nut's measured Ø10.2 x 1.5 lip and centres the yoke on it (2026-11-08: flange 3.5, boss 10, lip 1.5); only the yoke was reprinted for it. The string goes in -Z to +Z: free end up the yoke's cavity from its -Z face and
  out the Ø2 hole in its roof, ON the screw's axis, until the ball end seats under the roof. No
  window, no slit. The
  screw's tip rises into the cavity under it (6.75 at the bottom of travel, 1.25 short of the ball
  end). The guide rod runs through the boss on the yoke's -Y arm, 12 off the axis.
- **The bridge bearing** sits 12.2 further -X (its +X tangent over the screw's axis) and 15.7 higher,
  over a room tall enough for the yoke, so the string drops off it straight down the axis. Crown
  dowel to bearing axle is now **594.8** (the screw stays where the belt has it); the bearing's top
  stands ~16 over the crown's, a 1.5 degree slope over the length. Neither matters to a friction test.
- **Order:** 1. Thrust 688 into the rail's seat from the bay, as before. 2. Screw the station down,
  drill the plank 1/2 in through its floor hole. Bridge 688 into its pocket, Ø8 shaft along Y.
  3. Feed the string's free end up the yoke's cavity
  from that face and out the hole in its roof, and pull it through until the ball end seats under
  the roof. Set the yoke on the nut and run the two M3s up through the ears. 4. Slide nut and yoke
  into the room from +X, arm to -Y, feeding the string's free end up (-Z to +Z) the Ø2 hole in the
  slab over the room as it goes: it comes out in the bearing's pocket beside the bearing's +X
  side. 5. Screw up from below with its pulley and turn it up through the nut, as before (the
  room's walls stop the yoke turning; keep the string taut so the ball end stays seated over the
  screw's tip). 6. Drop the guide rod down the hole in the station's top, through the yoke's boss,
  and push it home: its top is a press fit in the slab over the room, its foot sits in a 2.4
  pocket in the channel floor. 7. Pull the string on up out of the pocket and over the bearing.

### The X rig: the screw lying along X, nothing but the nut on the screw (2026-11-08)
Why: with the yoke and oil, lowering still takes too much force to break free and high raises skip.
Turning the yoke by hand turns the pulley, which points at the nut on the screw, not the bearings.
This rig strips everything else away: no bridge bearing and no guide rod. The string comes
straight off the yoke's roof and runs dead level to the crown.
- **Print:** `coupons/plank_station_x.step`, builds -Z → +Z (base on the bed), as exported.
  It reuses the axial rig's yoke, nut, screw, pulley and thrust 688 as printed.
- **The frame:** the rail wall (the 688's seat) and two triangular buttresses down to the base at
  -X. Nothing stops the yoke turning: hold it by hand while driving. The base is a U under the walls
  and four wood screws.
- **Where:** centred on the screw in Y, on the SECOND X-rig print's plank holes: x -7.9 and 26.1,
  each at y 16.75 and 60.55. A tab off the base reaches each one. The string's pull tips the frame -X, so the screws at the +X end are
  the ones in tension; put them in. The screw's axis is at the crown's string height. Crown to
  yoke roof at mid-travel is the 607 scale, so the string tunes to pitch at the instrument's
  tension. The pulley overhangs +X in the air.
- **No top stop.** At the old stop the nut still has ~12 of thread on the screw: raising further by
  hand can wind it off the screw's end, so stay near pitch.
- **Order:** 1. 688 into the rail wall's seat from +X. 2. String's free end through the yoke's
  cavity and out its roof, the ball end seated; bolt the yoke to the nut (M3s self-tapping).
  3. Set nut and yoke in the frame, roof to -X and arm to -Y. 4. Screw in from +X with its pulley,
  through the 688, and turn it into the nut, holding the yoke.
  5. String over the crown to the tuner. Drive it by hand with the belt ends as before.

#### Motor wall ramp, slider insert pocket (2026-11-11)

- **Motor block:** the string's pull sheared the face wall off its base along a layer line. Its
  -X face now has a 45 deg ramp at the root, 12.2 tall (its foot 1.0 short of the station). It is
  cut back round the coupler's swept circle and round the two lower face M3s' heads, so a key
  still reaches them along X. There's no ramp +Y of the +Y lower M3, where the wood screw is.
- **Counter slider:** the insert's pocket is 6.6, was 5.9. The insert slides 13.8 in, so it is a
  sliding fit. If it turns with the screw, touch it home against the lip with the iron.
- Reprint plank_motor_block and plank_counter_slider.

#### Lowered X rig, no head (2026-11-10)

The counter post tore on a layer line at its base with the springs set as loose as they go
(~70 N, only two of its four wood screws in). Their pull was 67 mm over that base, because the
X rig still sat at the vertical-screw rig's height. Now:

- **Axis 26.25 over the wood (was 72.2).** The in-line motor rests on its block's base pad
  (0.3 under the can), so the post's lever is 21.5 instead of 67: about a third of the bending
  at the same pull.
- **Reprint all four:** station_x, motor_block, counter_post, and nothing else changes shape
  except their height. Every plank hole stays where it is.
- **Motor block:** the 45 deg ribs are gone; a base pad runs under the whole can, and the gauge
  arms now start at its +X end.
- **Counter post:** the space under the slider's deck is solid, full width, so the wall's root
  is the whole footprint. **Drive all four wood screws before the springs go on.**
  Its +X face is flush with the screw tabs' edge (2.5 thicker there); the screw head's
  counterbore is just 2.5 deeper, so the key goes in the same way.
- **No head or crown tower: the crown stand** (plank_crown_stand) holds the bought Ø8 x 100
  shaft across the plank, its top on the string's underside, so the string leaves it level with
  the yoke. Screw it down (four wood screws, +Y face on the plank's edge) with the axle's centre
  607.0 -X of the yoke's roof at mid travel (the scale span, as before). Slide the shaft through
  both cheeks; the string runs over it between them and on down -X to the tuner.
- **Station X floor:** its base is now solid under the whole room, 21.45 under the axis, clear
  of the nut and its M3s at any angle (they sweep 11.0).
- **Spring check:** McMaster 9654K634 reads 4 lbf initial tension, 7.9 lbf/in, 46 lbf max at
  10.3 in, which is what the model uses. Two springs pull 69 N backed off fully (78 N with the
  in-line motor's limit) and 150 N fully in.

#### Widened X station (2026-11-10)
The buttresses stopped the nut, its M3s and the yoke short of full travel when they are held with
the ears horizontal. The frame is now 41.4 wide (half-width 20.7), the same as the motor wall less
what the counter springs need. It clears the nut at any angle over the whole travel.
- **Reprint** `coupons/plank_station_x.step`, base on the bed.
- **One NEW plank hole:** the +Y screw at the rail end has no room outside the wider wall (its
  head would be past the plank's edge). It moves INSIDE the open room, just -X of the rail wall:
  at the counter/inline rig's place that is x -113.0, y 52.25. Drill it. Set the new station on
  its other three holes first and mark through.
- The other three are the old holes. The +Y one at the foot end has its own pad, and the buttress
  is trimmed back off it so the key goes straight down. Drive the room's screw down through the
  open top past the nut, with the nut's ears vertical.
- Edge rims: each countersink stands 1.0-1.2 from its tab's edge (the +Y one against the plank's
  edge), so that rim prints as one bead.

### The counter-spring rig: the X rig with the string, a spring pulling back on the pulley side (2026-11-09)
The X rig exactly as before (head, motor, string to the crown), plus springs pulling the yoke +X,
against the string. The nut's thread then carries string minus spring. Set anywhere from 50 % to
100 % of string 1's 147 N with one stock **M4x40** button head (2.5 key).
- **Print** (all `coupons/`, each builds -Z → +Z as exported):
  - `plank_counter_post`: the wall the M4 goes through, the deck the slider rides on, base on four holes.
  - `plank_counter_yoke`: the yoke for this rig, replacing `plank_yoke` here. It bolts to the nut
    (2x M3x12 up through the ears), seats the string's ball end under its roof, and carries
    both springs' pins. No guide rod, no arm.
  - `plank_counter_slider`: M4 heat-set in its +X face.
  - The X station, nut, screw, pulley and 688 are the ones already printed.
- **Buy / take:** 2 x McMaster 9654K634 (one each side of the station), 1 x M4x40 button head,
  1 x M4 heat-set insert.
- **Where:**
  - MOVE THE X STATION 130.4 mm -X (toward the motor): its plank holes go to x -138.3 and -104.3,
    each at y 16.75 and 60.55. Nothing else of the X rig moves; the head stays.
  - The post takes the X station's OLD four holes: x -7.9 and 26.1, each at y 16.75 and 60.55.
  - Crown to yoke roof is now 476.6 (was 607). At the same 147 N the string sounds ~4.2 semitones
    (x1.27) higher than at full scale: tune by pull, not by note.
  - The two springs run 30.5 mm either side of the screw's axis, beside the station's walls. The
    +Y one overhangs the plank's +Y edge by ~20 mm in the air; nothing touches it.
- **Order:**
  1. Insert into the slider's +X face. Station in its new place, the X rig built and the string
     brought up to pitch first: the string's pull is what keeps the screw seated in its 688.
  2. M4x40 through the post's wall from +X, into the slider's insert by ~3 threads only.
  3. (Done with the X rig's build: string's free end up the counter yoke's cavity and out its
     roof, ball end seated; yoke onto the nut with the M3s.)
  4. Each spring: loop over a slider pin, then stretch it ~9 mm (about 30 N; a screwdriver through
     the loop as a lever) and drop the other loop over the yoke's pin on that side.
- **Setting the pull:**
  - Clockwise on the M4 (from +X) draws the slider in and adds pull. 0.7 mm a turn = 1.9 N a turn.
  - Backed out (3 threads in): ~60 N (41 %). 50 % (73.5 N) is 5.0 mm in (~7 turns),
    100 % (147 N) is 31.6 mm in (~45 turns); 1.0 mm more and the slider meets the wall.
  - Better than counting: measure each spring's inside-loop length L. Pull = 2 x (17.8 + 1.38 x
    (L - 127)) N for the pair: 140.7 mm at 50 %, 167.3 at 100%. Measure the free length first.
  - Yoke travel changes the pull ±11.5 N end to end.
- **Keep the spring under the string.** At or over 100 % the screw is no longer pulled into its
  688 and can slide out +X. Take the springs off before slackening the string.

## Changer bench: all ten drives in the instrument's real space (2026-11-09, FIT STUDY)

`src/changer_bench.py` is a fit study, not a build yet: the bought parts are modelled as they are,
and the printed frames are plain blocks. Nothing here gets printed until the layout is accepted.
- **What it shows:**
  - The real scale length and string spacing, all ten strings.
  - Each yoke holds its ball end on the screw axis.
  - Pulleys are 34 to 47 T against the motor's 14 T.
  - Motors point +Z', in four ranks that step down toward the changer.
  - Each string has one 9665K61 counter-spring on a floor cable.
- **Clamp windows:** each belt clamp has a fixed stretch of its run, parked at the motor end. Strings 1, 5 and 9 are slid toward the changer (`CLAMP_SHIFT`). The clamp's thin side faces the next plane, and some clamps ride the +Y run (`CLAMP_SIDE`). **Set each clamp inside its window at assembly**, or it meets another string's clamp.
- **Motors abreast are 52 mm apart.** The coil plug and its leads stand 29.9 mm off the axis on the -Y side.
- **String 9's spring arm is mirrored** (`ARM_FLIP`), so its +X' leg stays inside string 10's belt.

## Direct bench: NEMA17 straight on each screw, no belts (2026-11-09, FIT STUDY)

`src/direct_bench.py` is a fit study like the changer bench: the bought parts are modelled, the frames are plain blocks, and nothing gets printed yet.
- **Bends:** every string drops off the bridge on one line and turns -X under a second 688. The bend rows' axles all stack on x = -8.
- **Rows:** string i sits on row i % 3, rows 26.4 apart.
- **Screws:** each screw lies along -X, in tension into two 688s at the motor end. A yoke holds the ball end on the screw axis, and a Ø3.5 rod stops the nut turning. The rod is about 32 long, longer than the stock 29.8.
- **Springs:**
  - A 5/8 in OD extension spring (SKU still to choose) runs over a fixed sleeve, from a collar on the nut's boss to a common anchor wall at x -190. That is about 130 mm, the same length for every string.
  - The collar and the rod's end are 0.15 apart at the slack end of travel. **Check this first on any real part.**
- **Motors:**
  - The motors are coaxial with their screws, on four stations along X, and each motor's coil plug faces a fixed side (set in `PLUG_DIR`).
  - The whole drive yaws 2.06° in plan so string 1's motor stays inside the +Y rail.
- **Restringing (direct bench):**
  1. Set the nut at the slack end of travel.
  2. Feed the ball end through the rod plate's window in front of its yoke (7.6 x 11.8).
  3. Push the ball through the keyhole's Ø4.8 hole, 5 mm under the string's line.
  4. Pull the string so the ball slides up the 2.2 slit until it sits on the axis behind the roof. The string's tension keeps it there.
- **Direct bench spring ends:** each spring is 3/4 in OD stainless stock, cut to length (SKU still open). Each end screws onto a seat of the spring's inside diameter, 8 mm of coils over it.
  - **Nut end:** the yoke goes on the nut's +X face. Two M3 x 12 SHCS come from behind, through the collar's plate and both flange ears, into the yoke. That one pair of screws holds the yoke and clamps the collar. Screw the spring onto the collar's seat.
  - **Wall end:** screw the anchor plug's seat into the spring's other end. Pass the plug through the anchor wall with its lug bar along Y (the slot), then turn it a quarter so the lugs lie along Z behind the wall. The spring's pull holds it there.
  - The plug's tube is the sleeve that keeps the coils off the turning screw.
  - The anti-rotation rod now rides an arm on the yoke's -Y side (stock 29.8 rod), not a flange ear.
- **Direct bench nut (round, 2026-11-09):** the common round Tr8x2 flange nut, no flats. Its four holes:
  - **45° and 225°:** the two M3 x 12 that hold the yoke on and clamp the collar. Drive them through the collar's stop-flange holes **before** screwing the spring on.
  - **135°:** the Ø3.5 guide rod (about 33 long, still to source). It runs from the rod plate through the yoke, the flange and the collar. There is no yoke arm.

### Direct bench: split sleeve (2026-11-09)
- The guard sleeve over each leadscrew is now two halves of about 48.8 mm. One is fixed on the anchor plug and the other rides on the collar.
- The halves meet 1 mm apart at full travel. At slack, the bare screw between them is the travel plus 1 mm, with the gap at mid-span.
- Assembly order is unchanged. The collar's half goes inside the spring along with the collar, before the spring is screwed onto the anchor plug's post.
- The view now models the screws as the instrument's threaded Tr8x2 rod (`components.screw`).

### Direct bench: stainless anchor plate (2026-11-09)
- The spring anchor is now laser-cut 304 stainless, 4 mm, from the same JLCCNC sheet-metal order as the nut plates. It is bent into a tray: top, bottom and both ends folded 16 mm toward +X. It spans rail to rail with 0.5 mm clearance each side.
- Why: it carries about 730 N from the springs, all the time. A printed wall would sag about 7 mm and then creep.
- Mount (SUPERSEDED 2026-11-12: the plate now hangs on four Ø5 dowels, no screws; see "Installing the guide rods and the anchor plate" below): four M4 x 10 button heads, two per end fold, at z -16 and z -45.4. Each goes through the rail's inner skin into an M4 tapped hole in the A-36 wall bar. Drill and tap the bar to match before sliding it into the rail. The rail's inner skin gets a matching Ø4.5 hole.
- Order of assembly:
  1. Bolt the plate in before the drives go in. The 2.5 mm key reaches each bolt along Y, between the spring rows.
  2. Then put each anchor plug through from +X with its lugs along Y, and turn it a quarter to Z.

### Direct bench: bend-row comb (2026-11-09)
- One printed PETG-GF comb sits between the cheeks.
  - Its spine is under the bottom row, at z -106 to -90.8.
  - Five tines stand up from it, each round all three bend axles: three in the string gaps at y +28.5, 0 and -28.5, and one against each cheek.
- Each tine stands 0.1 off its neighbouring 688's inner race. A 0.5 relief from Ø10.6 to Ø17 keeps it off the turning outer race and shield. So the comb locates every bend bearing along its axle.
- Print: builds -Z to +Z, spine on the bed. The axle holes are teardrops peaked toward +Z.
- Assembly:
  1. Drop the comb in between the cheeks.
  2. Hold each row's 688s in their gaps and slide the axle through cheek, tines and bearings.
- Stiffness: the comb shortens each axle span to 28.5 mm or less. The middle tines are only as stiff as the spine, though, which is grounded at the cheeks through the axles. In the instrument, bolting the spine to the chassis bed would ground it.

### Direct bench: printed motor coupler (2026-11-09)
- Each screw is driven by one printed PETG-GF coupler, 19 mm long plus a 0.5 mm boss.
  - Motor end: the motor pulley's open D bore, a friction fit on the shaft's flat. The shaft is cut flush at 11.5 mm from the faceplate, as for the pulleys.
  - Screw end: a plain Ø8.4 socket.
- Drill a Ø3.2 hole through each leadscrew, 6 mm from its -X end, square to the axis.
- Fit:
  1. Slide the screw into the socket.
  2. Fit one M3 x 12 SHCS through the coupler and the screw. It self-taps the far wall.
- The coupler's +X boss (Ø10.4) bears only on the 688s' inner race. It passes the screw's pull into the two 688s in the block behind it. No thrust reaches the motor shaft.
- The block is now 12.5 mm long, with a 2.5 mm shoulder at +X that has a Ø12 hole bearing on the outer race.
- Station pitch is 90 mm (was 98). The farthest motor moves 32 mm toward the bridge.

### Direct bench: thrust bearings on the anchor plate (2026-11-09)
- This supersedes the coupler note's thrust path. The motor-end bearing blocks are gone; each motor only turns its screw.
- Each screw's two 688s sit in a printed housing on the anchor plate's -X face. The anchor plug sits on the +X face.
- Two M4 x 20 button heads clamp all three together. They go through the housing's ears (at 35 and 215 degrees) and the plate into M4 heat-set inserts in the plug's ears. This replaces the plug's quarter-turn lugs.
- Plate holes per string: Ø14.4 for the screw and collar B, and two Ø4.5 for the bolts.
- Load paths:
  - Strings on: collar A -> inner races -> outer races -> the plate's rim round the Ø14.4 hole. The plate carries the full string tension, about 1100 N.
  - Strings off: the spring's pull on the plug and the screw's push on the housing meet in the M4s, so the plate carries nothing.
- Assembly, per screw:
  1. Press both 688s into the housing from +X.
  2. Slide the screw's +X end through the housing from -X.
  3. Thread collar B (printed Tr8) onto the +X end and run it down onto the +X inner race.
  4. Thread collar A from the -X end up against the -X inner race until the play is gone (the screw turns freely and does not knock end to end). Pinch it with its M3 x 12.
  5. Fit the plug on the plate's +X face and the housing on the -X face, and bolt them together with the two M4 x 20.
  6. Slide the coupler on, then pin the screw with its M3.
- The +X-most station (strings 2 and 8) has all four motor-plate M3 holes and the pilot hole 1.2 mm oversize (+-0.6 every way).
  - Its screw is short and stiff between the anchor bearings and the motor.
  - Let the motor find its axis on the turning screw, then tighten.
- Station pitch is 77 mm (was 90). The farthest motor is at x -522.7 (was -556.7).

### Direct drive: one thrust bearing per screw, collar B threaded (2026-11-14)
This supersedes the "two 688s" in the notes above.
- **One 688 per screw**, the rated EZO part (the BOM always counted ten). Press it into the housing from +X. Its +X face sits on the plate's rim.
- **Collar B is a threaded jam nut** (the motor coupler's formed thread). Before, it was a plain hole and held nothing.
- Assembly, per screw:
  1. Press the 688 into the housing from +X.
  2. Slide the screw's +X end through the housing from -X.
  3. Run collar B onto the +X end, down onto the inner race.
  4. Run collar A up from the -X end against the inner race's other face until the play is gone. Hold collar B by the two notches in its +X face (pin spanner or pliers tips) while you turn the screw. Pinch collar A with its M3 x 12.
  5. The inner race is now clamped between the two collars, and collar B cannot back off.
- Nothing that turns touches anything fixed; only the bearing carries the contact:
  - The collars' faces stand 0.8 off the housing and the plug.
  - Collar A's body and clamp-screw head pass the rod cap's boss with about 0.45.

### Leadscrew pin hole (pin drill jig, 2026-11-09)
- Every printed motor coupler pins its screw with one belt-clamp M3 x 12. It passes through a 1/8 in hole drilled through the screw 5.0 mm from its end, and threads into the coupler's far wall.
- Jig parts (coupons/): `pin_drill_jig`, a second saw-jig cap (`pin_drill_jig_cap`), and two drop-in bushings (`pin_drill_bushing_pilot` 1/16 in, `pin_drill_bushing_pin` 1/8 in).
- Steps:
  1. Push the screw in from -X until it meets the end stop.
  2. Drop the cap in and Quick-Grip it to the table.
  3. Fit the pilot bushing and drill 1/16 in through, with oil and a slow speed (the rod may be stainless).
  4. Swap to the 1/8 in bushing and drill through.
  5. Deburr both sides.
- For a tapped pin later, you need a 2.5 mm bit and an M3x0.5 hand tap, plus a bushing for each.
- Bushing bores (2026-11-10): the 1/8 in bushing, drawn bit + 0.6, is tight but the bit runs through it. Keep it.
  The 1/16 in one at + 0.6 was too tight: a small hole loses more.
  Print the three trial pilots (`pin_drill_bushing_pilot_1/2/3`, bit + 0.9 / 1.1 / 1.3, marked by 1-3 scallops on the flange). Use the one that is tight but runs through.

### Plank bench: in-line motor (2026-11-09)
- A SERVO42D sits on the counter-spring rig's screw axis, in place of the screw pulley.
- The printed coupler (plank_inline_coupler) is the screw's thrust shoulder. Its Ø10.4 boss bears on the rail wall 688's inner race.
- The motor block (plank_motor_block) goes on four new plank holes, in the station's 33.97 x 43.80 pattern, at x -91.29 and -57.32 and the usual y 16.75 / 60.55.
- CS_DY is now 34.4 (was 30.5), so the springs clear the can. Reprint plank_counter_yoke and plank_counter_slider; their bars are 3.9 mm longer each side.
- With the motor in, the slider backs out only to the motor's back, so the spring range is about 53 % to 100 % of 147 N.
- Order:
  1. Screw the block to the plank. All four wood screws are reachable before the motor goes in.
  2. Fit the M3 insert (the belt clamp's) into the coupler's -x jaw, by hand with no heat, until it sits on the lip.
  3. Thread the coupler onto the screw's +X end until the boss meets the 688. Snug the clamp's M3 x 12.
  4. Run the slider fully in.
  5. Bring the motor in over the ribs and slide it -X onto the coupler's D, turning the shaft to match.
  6. Fit the four face M3 x 12 from -X. The key reaches past the X station's walls.
  7. Hook the springs on last.
- The counter slider's M4 insert is a captive nut (2026-11-09). Push it into its pocket from the slider's -X face until it seats on the 3.2 mm lip at the +X face. If it turns with the screw, touch it home with the iron. The springs' pull presses it onto the lip, so it can't pull out.
- Plank motor block gauge arms (2026-11-09): two 0.8 mm strips on the plank run from the block's rib bases to the counter post's -X base edge. Butt the post against both arm ends and it is at its spacing and square to the block.
- In-line test screw (2026-11-09): the user's 38 mm Tr8x2 piece, not a 36.28 one.
  - Its +X end (in the coupler) sits where a 36.28 one would, so the coupler, motor block and motor don't move.
  - The extra 1.72 mm is on the -X tip, which gives MORE TRAVEL: the nut can run 1.72 mm further toward the string on the same ~12 mm of thread (8.35 -> 10.07 mm).
  - At the rail end of travel the tip reaches 8.5 mm into the yoke's 12 mm cavity.
  - Spring range with the motor in: about 53 % to 100 %.
  - No drilling now (see the clamp coupler below).
- Clamp coupler (2026-11-10):
  - The screw was too tough to drill with the user's bits, so the coupler no longer has a cross pin.
  - It grips the screw like the screw pulley does: a formed-thread socket, the pulley's own cutter.
  - A C clamp squeezes the socket: the body is slit along its length, and one M3 x 12 crosses the slit into an M3 insert used as a nut (the belt clamp's screw, insert and 4.8 mm pocket).
    - The insert is pushed in from the -x face with no heat and sits on a 2.4 mm lip.
    - Tightening pulls it harder onto the lip.
  - PRINT IT IN PETG-GF ON THE 0.8 NOZZLE, standing on its motor end (2026-11-10). It is drawn the way that setup prints:
    - Every corner made within a layer (the slit's, the ear's, the D bore's) is drawn at the measured 2.0 mm nozzle radius.
    - Bores are drawn 0.3 mm a side over size, since holes print 0.3 small on this setup:
      - the 1/8 in bushing drawn that way is tight but the bit runs through;
      - the D bore at the pulley's 0.05 was too small.
    - The thread socket's groove is drawn Ø8.6, so it prints at the screw's Ø8 crest.
    - Its ridge is 0.6 deep with 45° flanks, as deep as fits the screw's groove (the pulley's is 0.45).
    - If it prints tight, the slit lets it open; if loose, the clamp takes it up.
  - The slit and the clamp ear are on the side away from the D's flat, so the key keeps its whole flat.
  - The clamp sits over the joint between the shaft and the screw (y 5.3), so one M3 pinches both.
  - Inside the block wall the ear and the cylinder are cut flat 9.28 below the axis, as deep as the wall's pilot hole allows: the deepest flat gives the lowest clamp, so the coupler turns clear in the wall's pilot hole. Past the wall it steps out on a 45° roof.
  - The two jaws are the same width. The insert stands about 2.6 mm proud of its jaw and bears on the 2.4 mm lip by the slit.
  - Hold the insert while you snug the M3 if it starts to turn.
  - D bore fit: 0.15 mm a side over the shaft. It beat 0.30 in a side-by-side print (2026-11-10); the slit lets it open to go on.
  - The pin drill jig is not needed for this.

## Direct drive: nut springs, one cut spring, per-string plug necks (2026-11-11)

- **Spring (2026-11-13: stainless):** McMaster 9665K36 (cut-to-length 302 stainless, 0.75" OD, 0.091" wire, 20" long). Cut it into pieces of **42 whole coils** each: 34 working coils plus 4 at each end screwed onto the threaded posts. One 20" length makes 5 pieces. Cut with the hacksaw in the spring saw jig (`tools/spring_saw_jig.step`, below): one straight cut square to the axis, no marking. Deburr both ends so they screw onto the posts cleanly. No oil: stainless needs no rust protection.
- **Force per string at open pitch** (string 1..10): 67, 68, 61, 66, 55, 61, 61, 63, 54, 53 N.
  - Each is 95% of the lightest string at −3 st, less 1 N of drift and less 5 N for the stock tolerance. A strong spring still stays under the string at −3 st, so the nut never crosses its backlash.
  - The forces come from the plug necks only: each string's plug neck is 0.2–8.9 mm longer (`direct_bench.SPRING_F`, `spring_len_open`).
- **Assembly:** no adjusting and no measuring. The printed neck sets the spring's length.
- **Restringing (slack end):** about 7 N more than at open pitch. At full raise travel, about 7.5 N less.
- **Production:** order springs wound to a force-at-length drawing (±5%) instead of cut stock.

## Direct drive: guide rod held at both ends, no screw sleeves (2026-11-12)

- **Guide rod:** McMaster 89535K84, 3/16" 304 stainless. Rods are **~202.5 mm**: buy **2 ft lengths** and cut each into **three equal pieces** (mark at 203.2 and 406.4, cut on the marks; no offcut, no measuring per piece; 2026-11-13). Each piece lands 202.2..203.2 and any of them fits (203.2 is the most the cap takes: if a stock length comes long, file the long end piece to 203.2): pushed home in its endplate seat (~24 deep), the rest sits in the blind cap on the housing. Five 2 ft lengths make 15 rods for the 13 an instrument takes (10 own + the 3 new shared rods, all the same since 2026-11-24) (see "Installing the guide rods and the anchor plate" below). Saw it and deburr the ends.
  - It sits 15.35 mm off the screw axis at 325°, the same on every string (moved 2026-11-12, see below).
  - (Superseded 2026-11-12: it now slides in from −X through the anchor plate and the plug; see below.)
- **Nothing on the nut touches the rod.** The collar (now **PCTG**, unfilled, so glass fibres don't scour the stainless) has a tab with a radial slot. The slot is a close fit across to stop rotation, with ±1 mm free along the radius, so a rod a little out of line never pushes the nut off the screw axis.
- **Lubrication:** PTFE dry-film spray on the rod at assembly. No grease or oil.
- **Sleeves removed.** The plug and collar never turn; the screw turns through Ø10 clearance holes in both. The spring is always in tension, so it stays straight and clear of the screw.

## Direct drive: one-piece endplate, slide-in axles, steel wall bars (2026-11-12)

- **Endplate:** one PETG-GF print that replaces the rod plate, the comb and the cheeks. Print it standing, building −Z → +Z (its −Z face on the bed). It spans the full instrument height and holds:
  - the 10 guide-rod seats, in bosses running back from the plate;
  - the 4 axles: three bend-bearing rows and the bridge row;
  - the fingers, one lane per string, so every gap between bearings has a finger (formerly 3 fingers). Each lane is open through the top and the +X end, so a string feeds in and out when restringing;
  - the two wall bars' ends.
- **Bearing clearance:** the plate now stands 1 mm off the bend bearings (formerly 4 mm). The plate is 3.2 mm (4 beads): an FEA of the endplate under all ten strings at open pitch reads about 9 MPa peak and 0.2 mm at the bridge row, with the axles in. The axles tie the fingers together and carry most of it, so always run with all four axles in.
- **Axles:** Ø8 steel, all four **106.7 mm** long: the bearing span plus 8 mm of grip in the endplate at each end.
  - Each slides in from the −Y side, down its bore and through every bearing in its row, and stops on a 3 mm wall at the +Y side. Push it the last stretch with the long arm of the 2.5 key.
  - To remove one, push it back out with an allen key through the Ø3.2 hole in that stop wall.
  - The stop wall only locates the axle along Y; nothing pushes on it.
- **Wall bars:** 1/4" × 3-1/2" A-36 flat bar, one in each side wall, the 3-1/2" standing vertical. The top edge sits 20 mm under the strings' top.
  - Steel, not aluminium: it expands like the strings.
  - **Drill and tap each bar end** for M3, two holes 8.5 deep (Ø2.5 tap drill; only as deep as the grip needs), on the bar's centreline in thickness, 8.0 mm under the top edge and 5.5 mm over the bottom edge. Use a printed drill jig so the holes come out dead centre.
- **Clamping:**
  - Each bar end drops into a 5 mm locating pocket and **stops 1 mm short** of the endplate's back wall (12.7 mm, running out to the heads).
  - Four M3 × 20 socket-head cap screws (McMaster 91292A123), each with an ISO 7089 / DIN 125-A M3 washer (Ø7 × 0.5; the Ø9 DIN 9021 left too thin a wall), sit in shallow counterbores in the endplate's +X end, **heads flush**, and pass the back wall into the bar ends.
  - Tighten until the side walls' ends are pulled hard against the endplate. The bars never bear on the plastic, so the screws squeeze the sections together.
  - Thread engagement in the bar: about 6.3 mm (over 1.5 × d: in steel that outlasts the screw).
  - The floor ends flush with the walls (one print), so the endplate bears on the floor across the middle as well as on the walls. The floor carries most of the strings' pull.
  - **Torque: snug, about 0.3 N·m** (a light pull on the short arm of the 2.5 key). The strings' pull already presses the endplate onto the walls; the screws only hold it there. Harder pulls overload the plastic under the small washer, and it creeps.

## Direct drive: steel keyhole plate on each yoke (2026-11-12)

- **Keyhole plate:** laser-cut 304 stainless, 4 mm, Ø22, one per string, cut from the same sheet as the nut plates (`steel/keyhole_plate.step`, from `build.py`). It replaces the yoke's printed roof.
  - The string's ball end bears on the steel. The plastic yoke behind it is only a spacer that shapes the ball's pocket.
  - **Tap its two Ø2.5 holes M3** (or have the cutter tap them).
- **Yoke screws:** two **M3 × 30** socket-head cap screws (McMaster 91292A022). They go in from behind the collar, through the nut flange and the yoke, and thread into the plate, stopping 0.5 mm short of its face. Nothing threads into plastic.
- The yoke is 24 mm from flange to plate face. The whole drive (nut, springs, plugs, anchor plate, motors) sits 3.2 mm further −X to make room, so the springs and leadscrews keep their lengths. See the travel section below for how far the nut runs.

## Direct drive: slack end at the endplate, 15.6 mm travel (2026-11-12)

- **Slack end = contact.** To restring, the motor drives the nut until the keyhole plate sits on the endplate's plate, as a hard stop.
- **Cut each leadscrew** so that in that position it **only just threads the nut: three turns (6 mm) into its −X end**. All the rest of the nut's length becomes travel.
  - Lengths: 170.5, 247.5, 324.5 and 401.5 mm by station, from the coupler end. `direct_bench` reports them.
- **Travel is 15.6 mm** from the slack end. It stops 1 mm before the tightest spring (string 10) closes its coils. At that point the screw tip is still about 8 mm from the ball.
- **Restringing:**
  1. Drive to the slack end.
  2. Lower the keyhead inserts only enough to release the clamp.
  3. Swap the string.
  4. Raise the inserts to clamp it.
  5. Let the motor pull the string up to pitch.
- **Why the slack doesn't matter:** whatever slack the hand leaves is taken up in travel. It only moves where open pitch lands, and the spring's help changes by 1.72 N per mm of that.

## Direct drive: installing the guide rods and the anchor plate (2026-11-12)

### Guide rods: in last, from −X
- **Position:** 15.35 mm off the screw axis at **325°**, on every string. That is 1.6 mm from the rod's own spring-end sleeve, as far as it can get from the neighbours' collars (worst gap 4.5 mm, was 3.4 mm at 300°), with the collar's tab 7 mm above the floor. 290° pushed the plug's boss into the next plug.
- **Path:** the anchor plate has a Ø5.36 hole on each rod's line, and the plug's rod boss is now a through hole.
- **Install:** after the endplate is screwed on and the drives are in, but before the motors, push each rod in from behind the anchor plate. It goes through the plate, the plug, and the collar's slot, then home into its blind seat in the endplate.
  - Three crush ribs over the last 4 mm of that seat (0.15 mm bite) grip the tip, so it stays put. The only load along the rod is the collar tab's ~2 N of friction.
  - No rod has to find a hidden hole, and the endplate never has to be offered up onto ten rod tips at once.
- **Removal:** the −X end stands 2 mm proud of the plate's −X face, clear of the housing and its ears (now at 155° and 275°, moved so the rod boss clears the next string's ear). Pull it with pliers.
- **Length:** SUPERSEDED 2026-11-13: ~202.5 mm, three per 2 ft length (see the guide rod line above).

### Anchor plate: drops onto pins, no screws
> **SUPERSEDED (2026-11-12):** see "Anchor plate on screw shanks" below. The pins and the 26 mm end folds are gone.

- **No fasteners at all.** The four M4 x 10 bolts and the M4 tapping in the wall bars are gone.
  - The 2.5 mm key could not reach those bolts along Y past the springs, and there are to be no screws through the outer walls.
- **Pins:** each wall bar gets two Ø5 holes drilled straight through along Y (no tap), at x −177.5 (14.7 mm from the plate's web) and z −24.6 / −45.4. Use the printed drill jig.
  - A Ø5 x 12 hardened dowel goes in from inside the empty body, through a Ø5 hole in the rail's inner skin that grips it, about 4.5 mm into the bar. 1 mm stands proud of the anchor fold's inner face.
  - Pin SKU still to read (McMaster's hardened metric dowels, 91595A series).
  - Use **hardened**: 0.5 kN per pin over ~4.5 mm of lever is ~180 MPa of bending, too much for 18-8.
- **Plate:** each end fold has an open-topped slot (5.4 wide, round bottom) that drops over its two pins. The top and bottom flaps stop at the end folds (corner reliefs in the flat pattern).
  - **Cut flat, then bent.** The slot's −X edge is what the pins bear on, so it must stay true through the bend. A feature closer to a bend than its inner radius plus two thicknesses (about 12 mm in 4 mm sheet) gets pulled as the bend forms.
  - So the two **end folds are 26 mm deep** (the top and bottom flaps stay 16), and the slot's bearing edge sits 12.3 mm from the web.
  - The 0.4 mm drop-in clearance covers a bend's usual ±0.2–0.3 mm. Each side hangs on its own pins, so the two folds needn't match exactly.
- **Load path:** the strings and springs pull the plate +X (~2 kN in all). The slot's −X edge bears on the pins, steel on steel into the bars. With the strings off, the UI and the deck above keep it from lifting (0.5 mm under the UI).
- **Order:**
  1. Slide the bars in from +X.
  2. Push the four pins in.
  3. Drop the anchor plate onto the pins.
  4. Fit each plug, housing and screw.
  5. Screw on the endplate.
  6. Push the guide rods in from −X.
  7. Fit the motors.
  8. Fit the UI and deck.

## Direct drive: grip sleeves replace the bent spring ends (2026-11-12)

- **No more tangs.** Each spring is now just cut to 43 coils, with no bending and no heating. The tang holes in the stop flanges are gone.
- **The grip sleeve.** A printed PETG-GF sleeve, OD 22.45 mm, goes over each end's four grip coils, two per spring.
  - Its bore carries the outer half of the thread. The post's groove holds the inner half of the wire and the sleeve's groove the outer half, so the wire is trapped all the way round.
- **Fitting:**
  1. Screw the spring's end coils onto the post.
  2. Screw the sleeve on over them until it bottoms on the stop flange.
  3. Snug it by hand. The 2.5 mm key through its cross-hole works as a tommy bar.
- **Detent:** a ring of 24 sawtooth teeth, 0.6 mm high, sits between the sleeve's end face and the flange.
  - They click past as the sleeve goes on (the gentle side faces the tightening direction).
  - The steep 60° side resists it backing off as the jam relaxes.
  - To remove it, twist firmly: 60° is steep enough to hold against the spring's ~0.03 N·m, not so steep that it locks for good.
- **Flanges:** both stop flanges (on the plug and on the collar) grow to Ø22.45 to carry the teeth.
- **Clearance:** the sleeve is 1.74 mm from its own guide rod (rod at 15.35 mm, 325°). Neighbouring strings' sleeves and plugs are clear.

## Direct drive: solid collar on a bayonet over the M3 heads (2026-11-12)
> **SUPERSEDED (2026-11-12):** see "Collar on brass inserts, M3 heads on the keyhole plate" below.


- **The collar is solid** from its plate back to the stop flange (no air gap, no pillars), Ø22.45. It has pockets for the M3 heads and the nut boss's bore through the middle. **The nut is not modified.**
- **A 30 mm screw can't come in along X** past the post and flange, so the screws go in first and the collar goes on over them:
  1. Put both M3 × 30 through the nut flange and the yoke into the keyhole plate. Leave each head **3 mm proud** of the flange (the collar plate's thickness).
  2. Slide the collar along the leadscrew onto the nut, turned **about 45°** (44.8°) from its working position. The heads pass through the two head-sized holes in its plate (at about 90° and 270°) into the pockets behind.
  3. **Turn the collar back 44.8°**: just enough to take each head wholly past its way in, with each channel about two head diameters of arc. Arc slots in its plate carry it under the heads, which end at 45° and 225°, over the key holes. The way in sits clear of the guide-rod tab at 325°.
  4. Tighten both with the 2.5 mm key from −X, down the Ø3.4 hole through the post, its floor and the flange.
  5. **Then** screw the spring on and fit its sleeve. The wire crosses the key's line, so the screws must be tight first. The guide rods go in last, so nothing blocks the turn.
- **Printing (SUPERSEDED, see "Collar printed −X → +X on a cone" below):** the collar prints **+X → −X**, plate on the bed. The flange and its detent teeth are cleared over both channels, so they print open to the top.
  - The detent teeth remain on about half their ring.
  - The spring post's wall still runs over the inner half of each channel, a bridge of about 12 mm along the arc, anchored at both ends on the post's unbroken ring. Clearing it too would cost about half the post's thread.
  - The bridge will come out uneven, and nothing bears on it (the heads clamp the plate). So the channel runs 1 mm further in under it, leaving 1.5 mm over each head for the bridge to sag into.

## Direct drive: anchor plate on screw shanks (2026-11-12)
> **SUPERSEDED (2026-12-10):** the screws go through holes in the end folds; see "Anchor plate screwed through its end folds".

Replaces the pins. Nothing shows outside the walls, and no key has to reach past a spring.

- **Why the folds stay:** a flat 4 mm sheet across the 157 mm span would see about 215 MPa at mid-span, past 304's ~205 yield, and sag 1.4 mm. The top and bottom folds make a channel (I ≈ 11,800 vs 364 mm⁴): about 49 MPa and 0.04 mm.
- **Screws:** four M4 × 10 button heads a side, the stock 18-8 length already bought by the 80. Each goes in from inside the **empty** body, through a teardrop hole in the rail's inner skin, and is tapped into the A-36 wall bar. Drill Ø3.3 and tap M4 right through the bar; about 3.4 mm (5 turns) is engaged.
  - Heights: z −24.9, −46.7, −68.5, −90.25. x is 18 mm past the web's +X face.
  - Load: about 250 N each, bending the shank over ~4.3 mm. That gives ~350 MPa in the M4's core, under the ~450 yield. Three a side would sit at yield.
- **Spacers are part of the body:** a printed boss under each head, 4.8 mm off the skin (the fold's 0.5 gap, 4 mm thickness and 0.3 slide). Tighten each screw down onto its boss.
  - Each boss is a block below the shank, topped at the axis, plus a column on its +X side up to the head's top. A 45° ramp runs under it. Nothing goes over the screw.
  - Its −X side stands 1 mm clear of the end fold's edge. That gap is the **window**: the fold bears on the bare steel shank.
- **Plate:** the end folds are 16 mm deep, like the top and bottom flaps, with no slots. Their +X edges bear on the shanks.
  - A bent flange's length holds to about ±0.3 mm, so the web may sit that far off the rib.
- **Reference rib:** a printed rib on each wall, 2.4 mm across x and 10 mm out from the wall, from the floor to the plate's top. It sits 0.2 mm off the web's −X face, so the web drops in between the rib and the screws.
  - It has a hole for the guide rod on string 1's line, which passes through it.
- **Order:**
  1. Slide the bars in from +X.
  2. Screw in the eight M4s, down onto their bosses.
  3. Drop the anchor plate in from above, between the ribs and the shanks.
  4. Continue as before: plugs, housings, screws, endplate, guide rods, motors, UI and deck.

## Direct drive: collar printed −X → +X on a cone (2026-11-12)
> **SUPERSEDED (2026-11-12):** see "Collar on brass inserts, M3 heads on the keyhole plate" below.


The plate-down print left each head pocket's roof as a bean-shaped bridge with no reliable ends.

- **Print −X → +X:** the post's end goes on the bed.
- **Cone:** the flange's underside is a 45° cone from r 9.53 (just outside the spring wire) outward. The detent teeth stand on the cone, and the grip sleeve's end is the same cone with the teeth's complement cut into it (24 teeth, 0.6 high, 60° back, as before).
  - Print the sleeve with its conical end **up**.
- **Body:** a Ø24 ring, with a lobe out to Ø25.3 over each head pocket (two beads of wall past the pocket).
  - On the top row it is cut flat 0.3 mm under the pickup.
  - Clearances: 0.3 mm to the pickup, 0.65 mm to the nearest neighbouring collar.
- **Pockets:** closed all round. Each floor faces up, one bead off the cone and 0.3 mm under the head. The roof is the plate, which overhangs only about 1–1.4 mm each side of the slot the shank turns in.
- **Rod tab:** now a **fin** from the bed to the plate, outside the sleeve, so it has no underside. The rod slot runs its whole length and is open toward the sleeve; its side walls are the rotation lock.
- **Known small ledge:** the flat ring between the post's thread crest (r 8.37) and the cone's foot (r 9.53) is a 1.2 mm overhang.
  - The cone can't start lower without its pocket floors reaching the M3 heads.
  - Moving the spring's end instead would need 1 mm from the plugs, and string 2's plug has 0.2 mm to give.

## Direct drive: leadscrews at 331 mm (2026-11-12)

- At 329–331 mm (strings 4, 6 and 10), OCCT's thread boolean returned a valid solid of the right volume whose flanks were stacked cylinders. It passed every check and drew as a plain rod.
- `direct_bench._screw` now asks for helical (B-spline) flanks. If no nearby length gives them, it cuts a longer screw from outside OCCT's bad band (~312–352 mm) and saws it to length.

## Direct drive: collar on brass inserts, M3 heads on the keyhole plate (2026-11-12)

Replaces the bayonet collar and the cone collar. Neither printed: the bayonet's pocket roofs had nothing to bridge from, and the cone version still had overhangs.

- **The screws turn round:** the two M3 × 30 (same SKU) now go in from +X.
  - Each head sits on the keyhole plate's +X face, and the shank runs −X through the plate (now **Ø3.4 clearance, not tapped**), the printed yoke spacer and the nut flange.
  - It threads into a brass insert in the collar (McMaster 94459A130, as in the belt clamps; measure one first), engaging 4.0 mm of thread.
- **Load path:** the insert's +X end is flush with the collar's face, which sits on the nut flange's back. So the string's pull runs plate → screws → insert → brass flange, with no plastic in it. The inserts only hold the collar on against the spring (~70 N).
- **Yoke spacer:** 1.5 mm shorter (22.5 mm from the nut flange's face to the plate's +X face, was 24) so the M3 × 30 reaches 4 mm into the insert. The whole drive sits 1.5 mm further +X; the springs and leadscrews keep their lengths.
- **Collar:** solid Ø22.45 from the nut flange back to the stop flange. **Print +X → −X**, with the face that sits on the nut flange on the bed.
  - Each insert pocket is a Ø4.0 heat-set pilot (the 3.9 pilot end drops in), 4.6 mm deep, under a 45° cone roof. Nothing overhangs.
  - The pocket wall is 0.7 mm to the nut-boss bore and 1.2 mm to the outside.
  - The detent teeth print on top, flat again, and the grip sleeve is back to its flat toothed end.
  - The rod tab is the short one again, starting on the bed.
- **Install:**
  1. Heat-set both inserts flush.
  2. Slide the collar onto the nut boss, then fit the yoke and keyhole plate on the nut's +X side.
  3. Put the M3s in from +X and tighten them with the 2.5 mm key **before** the endplate goes on. There is no key access through the endplate afterwards: the heads sit behind its fingers.
- **Endplate:** the keyhole plate still bottoms out on the rod plate at the slack end. The 3 mm heads sink into teardrop holes (Ø6.1, apex +Z) through the 3.2 mm plate.
  - Where the lower hole (225°) stands beside the ball window, the plastic sliver between them is opened. The hole's far flank runs on at 45° to the window's edge, so the hole and the window print as one opening.
- **Windows:** as wide as the lane (±2.6 mm, was ±3.8), with the floor level with the bottom of the keyhole's ball hole (7.4 mm under the axis, was 12.2). A ball slid along the floor drops straight into the pocket instead of meeting steel under the hole.
- **Lanes:**
  - Each lane is filled solid above its bend bearing: open up to 1 mm over the bearing, under a 45° roof peaked along X.
  - Above that it is solid, up to a flat-floored pocket 1 mm under the bridge bearing.
  - The fill stands 1.5 mm −X of the string's vertical drop, which keeps an open slot at the +X face.
  - The ball now goes in from +X at the bend bearing's level, not down the lane from the top.
- **JLCCNC keyhole plates** (order W2026111305203947, in review, unpaid): the two M3 holes become **Ø3.4 clearance**, with no tapping. The order must change before it is paid.

## Keyhead (-X) endplate v2: every screw on the -X face (2026-11-13)
From the top of the -X face down: the side screws (M4 x 12, two rows), the plier window, and the
height screws (two rows, along +X). Every heat-set sits as far in as a two-bead wall allows.
- **Height screws.** Upper row: strings 1, 3, 5, 7, 9, M4 x 16. Lower row: strings 2, 4, 6, 8, 10,
  M4 x 25. Each tip pushes on its plate's 45 degree wedge foot, so one turn in lifts the plate one
  thread pitch (0.7 mm). To thread a string, back the screw out; the plate drops about 6.5 at most.
  While playing, every head sits inside the face (flush on a .080). Dropped to thread, a head can
  stand a few mm proud.
- **Order, per string:** set the HEIGHT first (height screw up until the plate stops on the strand
  under the rod, light force), THEN pull the tail down and tighten the SIDE screw. The side screw
  pins the tail against the steel plate's -X face: an all-metal clamp. Pull any slack with the drive.
- **Plates (as ordered, 2026-11-14).** The steel plates are the ORIGINAL v1 plates (52.35 crown to
  bottom, measured). Under each sits a printed PETG-GF SHOE (`nut_block_v2.shoe`, coupons/wb_nut_shoe.step
  for the bench; print it flat on a 4 mm face) carrying the 45 degree wedge: drop the shoe into the
  pocket first, wedge toward -X, then the plate on top. Together they are v2's 57.3 shelf-to-foot.
  The height screw's flat tip bears on printed plastic: if it dents, swap in a steel shoe later.
  (Was: one steel plate 57.3 shelf-to-foot, with the wedge foot.) The
  string runs down the middle of every plate. The printed stand-ins follow the same outline.
- **Pockets.** Around the rod each pocket widens (fingers 1.6 there) for the wrap; string 10's widens
  further on its -Y side. Both ends of that widening are 45 degree ramps.
- **Bar clamp.** The wall bars' -X ends sit in 5 mm pockets. Four M3 x 20 (as the +X end) through DIN 125 washers,
  heads flush in recesses in the -X face, pull the endplate onto the walls' ends. Drill and tap
  both ends of each bar.
- **Rod.** The keyhead's -X strip stands to the nut block's top (12.2) across the whole width, as
  the +X endplate does; the deck panels stop at its +X face. The wrap rod goes in and out with the
  keyhead OFF the body (strings off): along the slot in the strip's +X (joint) face on -Y, into the
  block. The push hole runs out through the +Y face; the 2.5 key only reaches ~36 in, so drive it
  the rest of the way out with any Ø3 rod or punch ~100 long.

## Top panels v2: four panels on the wall tongues, the LED board slid in under them (2026-11-13)
The deck is four PCTG panels with white PCTG windows and inlays, printed deck-face down: two
filaments, one print each (`deck_N` + `deck_white_N`). Each panel caps both walls and drops
the fit-tested deck tongue (v1's, plate 8 B1) into a groove down the wall's centre.
- **Order.** Keyhead OFF. Slide the panels on from -X, the +X one (pickup opening) first; each butts
  the last. Then slide the LED board
  (or boards, end to end) in from -X along the two cradle rails under the panels until it stops on
  the stop wall after fret 24. Then fit the keyhead: the nut block passes into the first panel's
  notch and closes the board's -X end; the panels butt its strip.
- **The board.** It sits on two 45 degree lips under its edges, 1.6 over the motors' tops, LED
  faces 7.75 under the panel; it slides in under the cell walls between the frets (0.3 over the
  LEDs). Nothing else holds it. Keep 1.8 of each long edge's underside clear of parts (the lips) and keep
  top-side parts under the LEDs' 1.6. Chamfer the board's +X (leading) bottom corners: the lips'
  ends at the panel seams are square.
- **Service.** Panels and board come out the way they went in: keyhead off first.

## Direct drive: collar A threaded and split through (2026-11-14)
Collar A's bore is the motor coupler's formed thread, and its split now runs from the bore out
through the +Y side, so the M3 x 12 closes it onto the screw. Print it -X -> +X (its -X face on the
bed, the bearing boss last); the M3 holes across it print as teardrops.
The housing's guide-rod cap has a cone roof: a small hole at the boss's end is expected.

## Brain board: no leads to a brain board — it IS the brain (2026-11-13)

- **The brain board carries the CM5 and the H743 itself**, so the brain board, its two XH power leads (J10, J12) and its PH logic lead (J11) no longer exist. Nothing to plug between them.
- **Two ribbons leave the brain board:**
  - **J240 → connector board J1**: one premade 30-way 1.27 mm (2 × 15) IDC ribbon. It carries the motors' 24 V, the lights' 24 V, bus A, both bus-B arms and the two clock / data pairs (SCK / SDT, SCK_FOOT / SDT_FOOT). Power rides on several parallel wires; pinout `CONN_RIBBON` in `elec/harness.py`.
  - **J4 → optical board**: the 20-way (2 × 10) ribbon for the pickup's converters.
- Plug both ribbons with the power off. The ten motors, both bus-B arms and both LED drops plug into the **connector board**, not the brain board.

### Deck v2: the +X end, optical panel and swappable pickup slots (2026-11-14)
From the +X endplate going -X (src/deck_v2_region.py):
- **Optical panel** (deck_optical), x -32.16 .. -20.25:
  - The optical board's -X edge sits on the panel's -X edge. That puts the sensor row 20 mm from the string's termination on the bridge bearing (x -28), as in v1, with v1's 4.16 keepout from the row to the board edge.
  - A plinth stands under the board in the endplate's raised y band (-50 .. 53), at v1's plinth height (12.04).
  - The board is a stand-in until the optical redesign lands; its fixing and cable way are still to come.
  - Print it standing on its -X face (builds -X -> +X).
- **Six slots** from -32.21 to -142.23 (18.30 wide, pitch 18.35), then panel 3 as before.
- **Pickup piece** (deck_pickup) takes any four neighbouring slots; plain fillers (deck_filler_N) take the other two.
  - Moving the piece one slot moves the pickup 18.35. Its centre can be at -68.9, -87.2 or -105.6.
  - At each position the pickup slides +-6 on its height plate.
  - Swap: slide the panels off -X as far as the piece, then put the piece and fillers back in the order you want.
- **The mount is v1's:**
  - The pickup rests on the height plate (pickup_plate), lifted and tilted by three M4 x 20 button heads from the top (2.5 key).
  - Turn the two +Y jacks together to level it along X; the -Y jack tilts it across the strings.
  - Push the pickup against the plate's +Y wall with the -Y retention screw. Set it before the piece goes in: the key reaches it through the slot in the -Y skirt.

### Direct drive: both collars clamped, housing over collar B, lid on the bearing (2026-11-15)
This supersedes the collar B jam nut and the M4 housing bolts in the notes above.
- **The stack**, from the anchor plate going -X:
  - collar B;
  - the housing, standing over collar B without touching it;
  - the housing's lip, on the bearing's outer race;
  - the 688;
  - the lid;
  - collar A.
- **Locked in X:** the inner race is pinched between the two collars' bosses, and the outer race between the lip and the lid. With the spring and motor off, the screw cannot move along X.
- **The collars are one part, printed twice.** Collar B is collar A turned end for end. Each is Ø22 with the coupler's formed thread, split through on one side and pinched by an **M3 x 10** whose head sits inside the body.
- **Ties:** two **M3 x 30** (the yoke's SKU) per screw. Heads sink in the lid; they pass the housing's posts and the plate into **M3 heat-set inserts** (94459A130) in the plug, at 23 and 300 deg, r 14.55. M4s do not fit past collar B between the neighbouring drives.
- **Plate:** the hole is now Ø10 (the screw only). The two tie holes are Ø3.5 at the new positions.
- Assembly, per screw:
  1. Heat-set the two M3 inserts into the plug's -X face.
  2. Press the 688 into the housing's pocket from -X, onto the lip.
  3. Drop collar B into the housing's open side between the posts, its boss toward the bearing.
  4. Slide the screw's +X end in from -X through the bearing. Turn it into collar B, holding the collar with a finger through the open side. Carry on through the plate hole into the plug and nut.
  5. Spin collar B along the thread until its boss sits on the inner race. Turn the screw until B's M3 faces an open side, and pinch it (2.5 key).
  6. Fit the lid and push the two M3 x 30 ties through lid, housing and plate into the plug's inserts. Tighten.
  7. Run collar A up from -X against the inner race until the play is gone, and pinch it.
- **Gaps:** every collar face stands 0.8 off the plate, lip and lid. Every fixed part stands at least 0.8 outside the collars' Ø22.
- **Axial play left:** only the 688's own internal play (radial ball bearing, a few hundredths of a mm).
- **Strings 2 and 8 (station 0, the motors next to the anchor) have no collar A.** Their motor coupler is collar A. It already grips the screw the same way: the formed thread, pinched by its C clamp. Its +X end carries a Ø10.4 boss through the lid onto the inner race.
  - The coupler's X is set by the bearing, not the motor. The shaft sits 1.0 short of the D's stop, and the screw's end goes 1.0 further into the socket, so the motor plate's place along X has ±1 of freedom.
  - Assembly step 7 on these strings: run the coupler up the screw against the inner race until the play is gone, and pinch its clamp M3. Then slide the motor's shaft into the D.
  - Removing the motor (loosen nothing, slide it off the D) leaves the coupler pinched on the screw, so the screw stays locked in X.
- **Anchor collars, ties and rod (2026-11-16; replaces the housing's one-bead sleeves round the ties):**
  - **Collars print on the 0.8 nozzle, with walls 0.8 to 1.6 in places** (user 2026-11-16: those print fine). 1.6 cannot be had on them: the boss on the bearing's inner race is 0.9 at best (the race's land, Ø10.4, round the thread's Ø8.6). Every wall is at least 0.8. Ø24.8 x 11 long, with flats top and bottom where the clamp's head pocket and insert come out, so no pocket leaves a feathered edge.
  - **Each collar's clamp is an M3 x 10 into an M3 brass insert used as a NUT, not heat-set** (no screw threads into plastic, and it comes out again). Slide the insert into its pocket from the bottom flat until it sits on its floor under the split, hold it there with a fingertip, and drive the screw from the top flat; the screw pulls it up against the floor. The pocket is a snug slide (drawn 5.1 for the insert's 4.7 knurl): if a print runs tight, a light push seats it, never heat. The head sinks in the top flat.
  - **Ties are M3 x 35 (since 2026-11-17: M3 x 40, see below), heads on the lid's -X face** (no longer sunk in it). Each runs through an **aluminium round spacer, OD 4.5 / ID 3.2, 13 long** (McMaster 94669A107), from the housing's lip to the anchor plate, into the plug's insert with all 4.3 of its thread. Two per string, 20 per instrument. Snug the ties, do not crank them: the spacer takes the screw's whole preload. The strings' pull goes lip -> spacers -> plate.
  - **Ties per string** (direct_bench.TIES; the edge strings turn theirs out to the free side), r 15.95-16.45, inside the body's ribs behind the plate; **guide rod at 325 deg (unchanged), r 15.65** (was 15.35, now clear of collar B). The ears' rings round the ties are 1.2 (EAR_WALL); the tightest wall is strings 4, 7 and 8's plug, 1.07 between a tie's insert and the rod's seat. Searched together so every collar, rod, spacer and ear clears its neighbours, and the plugs' ears stay inside the anchor tray's folds.
  - The housing is now just the lip and the bearing's pocket.
  - Collar B turns between lip and plate: 0.8 off the lip, 1.2 off the plate.
  - The guide rod passes collar B 0.8+ clear and stops on the lip's +X face; it floats up to 1.8 along X before it touches.
  - Fit the spacers over the ties' shanks before offering the housing to the plate (assembly step 6).
- **Motor coupler = the collar plus a shaft section (2026-11-16, user: "the same design as the collar except with an extra section for the motor shaft"; replaces the Ø18 coupler with its C-clamp ear):**
  - The screw end is the anchor collar exactly: Ø24.8 x 11 with flats, the formed thread, the split, an **M3 x 10** whose head sinks in one flat, into an **M3 insert slid in from the other flat as a nut** (same 5.1 pocket, no heat). On station 0 (strings 2 and 8) it also carries collar A's Ø10.4 boss onto the inner race.
  - The motor end is a Ø18 x 8 section with the motor's D bore (0.15 a side, the tight D that won 2026-11-10). The split runs through it too, so the D opens to go on; the clamp pinches the screw's socket.
  - Seen from the motor (motor frame): the split is on -Z, away from the shaft's flat; the head is on -X.
  - Prints standing on its motor end (+Y up), as before: the clamp's pockets are teardrops peaked toward the screw end.
  - Assembly: slide the insert into its flat and hold it, thread the coupler onto the screw to its depth, pinch the M3 (2.5 key), then slide the motor's shaft into the D, turning it to match the flat.
  - Hardware per coupler: one M3 x 10 and one M3 insert (prices.json counts them). The belt-clamp M3 x 12 is no longer used here.

## Wood bench: the current drivetrain, printed stand-ins for the bought metal (2026-11-16)
String 6 on the plank (`python3.12 -m src.wood_bench` -> coupons/wb_*.step) draws the instrument's drive as it is now: the collar-style coupler (the instrument's own part), the clamp collars, the housing and lid, the per-string ties and the guide rod. What differs from the instrument:
- **Tie spacers are printed** (`wb_tie_spacer`, PETG-GF, two in one file). They're Ø6.4 x 13 with a 4.0 bore, printed standing on an end, because the aluminium tube's 0.65 wall can't be printed. They keep 0.85 off collar B's swept circle and 0.87 off the guide rod. Snug the ties gently: plastic creeps under preload.
- **The keyhole plate is printed** (`wb_keyplate`, PETG-GF): the instrument's 4 mm plate, same shape, until the steel one is cut. The ball bears on about 4 mm^2 either side of the slit, roughly 40 MPa under the string's 147 N. That's near what PETG-GF takes, so watch it for creep into the slit.
- **A new motor mount matches the instrument** (`coupons/wb_motor_mount.step`, PETG-GF, prints base down). It's the instrument's 4 mm motor plate at its real place, with the same Ø22.6 pilot and four M3 holes, run down to the plank. It stands on a base with four wood screws and a buttress each side, outside the motor's square. It replaces the plank bench's motor block, whose 8 mm wall needed a different coupler. The bench now runs **the real coupler, `petg-gf/coupler.step`**. Hardware: four **M3 x 8** SHCS, heads on the plate's +X face, 4 mm into the motor's faceplate.
- **The anchor stand-in's buttresses** now stand 1.0 off the plug's and housing's widest points, computed from string 6's ties and rod.

## Clamp collars: a smooth, thicker boss (2026-11-16)

The boss that runs from the collar to the 688's inner race is no longer threaded and is thicker:
- **Smooth bore**, drawn Ø8.8 (prints about Ø8.2), clear of the screw. The collar's 11 mm body still carries the formed thread and does all the gripping; the boss only bears on the race.
- **Ø12.0 through the lid / lip hole** (Ø13.6, so 0.8 clear a side), then a **Ø10.4 tip 0.8 long** that is the only part touching the bearing: it stays on the inner race, clear of the shields. Walls are 1.6 along the hole and 0.8 at the tip, against 0.9 before.
- The coupler on strings 2 and 8, which is also collar A, has the same boss.
- The thread is cut with a 0.001 mm merge tolerance, so the STEP has no near-zero sliver face (Bambu had read one as 5 open edges).

## Wood bench: the R1 optical board on the endplate (2026-11-16)

The optical board as ordered (R1) sits under string 6, **turned 180 degrees** from its instrument orientation: its sensor row is on its +X edge, toward the bridge, and the whole board lies on the keyhead side of the bridge bearing, its +X edge 3.65 off the endplate's joint face. The bearing's slots in the board go unused.
- **Channel D10** (photodiodes PD10A/B) is the one under string 6, 20 mm before the bridge axle, as on the instrument. D10 because it is the channel that puts the board's Ø4.4 mounting hole over the endplate. The board's top is 2.2 under the string; nothing on the board along the string's line is taller than 1.1, so the string clears everything by at least 1.1.
- **Supports are part of the endplate** (`wb_endplate`): two 45 degree brackets off its -X face, 11 wide, reaching 36 under the board, their tops the board's seat. The endplate prints +X -> -X as before, so the brackets grow straight up off the joint face (their tips cut flat 2.0).
- **Hardware**: one **M4 x 10 button head** (2.5 mm key) through the board's hole, **self-tapped** into the bracket at y +9.3: no insert, so the board comes off and goes back on with the one screw. The bore is the M4 self-tap size (a teardrop: it is sideways in the endplate's print), 9.4 deep. Don't overtighten it. The board rests on the other bracket; the rest of it overhangs the plank, as intended.


## Direct drive: grip threads loosened, three grip turns (2026-11-16)

> Supersedes the grip-thread sizes in "Grip sleeves replace the bent spring ends" (2026-11-12) and the "42 whole coils" in the spring line (2026-11-13).

- **Why:** on the first prints the sleeve would not go on over the coils at all, and the post took the spring only with the wire shaving plastic off it, then barely let go. Both grooves were the wire's own Ø + 0.1, on the wire's centre line, at a 2.6 pitch, which left 0.05 a side.
- **Pitch 2.6 → 3.6.** The close-wound coils open as they screw on; 3.6 leaves room for a real clearance and still a bead (~0.8) of plastic between turns.
- **Post (inside the spring):** smaller. Its crests are Ø16.14 (were 16.74) and its groove Ø2.81 (wire + 0.5), 0.05 in from the wire's centre. 0.25 round the wire; it still holds the wire by 0.85.
- **Sleeve (outside the spring):** bigger. Its bore is Ø17.94 (was 16.94) and its groove Ø3.01 (wire + 0.7), 0.1 out. 0.35 round the wire, more than the post because a printed hole shrinks; it holds the wire by 0.55.
- **Three grip turns a end, not four.** Four at 3.6 would have made each spring 8 mm longer, and string 1's plug had 5.7 mm too little room. Three at 3.6 (10.8) is about the old four at 2.6 (10.4).
- **Cut each spring to 40 whole coils** (34 working + 3 a end). One 20" length still makes five.
- **Reprint** every plug, collar and both sleeves, with the screw lock below.

## Direct drive: one screw locks each sleeve, ratchet teeth gone (2026-11-16)

> SUPERSEDED (2026-11-17): the sleeves are now part of the plug and the collar, and there is no lock. See "Direct drive: grip sleeves merged into the plug and collar".

> Supersedes the "Detent", the key cross-hole and the Ø22.45 "carry the teeth" reason in "Grip sleeves replace the bent spring ends" (2026-11-12). The flanges stay Ø22.45.

- **Why:** the printer could not make the 0.6 mm sawtooth teeth accurately enough to work. Each sleeve is now held by one M3 screw, one at each end of the spring.
- **The fin:** each sleeve has a fin down its length, outside the spring, with a Ø3.6 hole through it along X for the screw.
- **No cross-hole:** the sleeves no longer have the tommy-bar hole. Run them on by hand.
- **Plug end (-X):**
  - The insert is **heat-set** into the +X face of the plug's **upper tie boss**, the one already holding a tie insert from the -X side. That boss now stands 3.0 mm past the stop flange, and the two inserts do not meet, even on the shortest plug.
  - An **M3 x 10** goes through the sleeve's fin into it, taking 2.85 mm of thread.
- **Collar end (+X):**
  - The insert is a **nut**, not heat-set. It just sits on the collar's +X face.
  - An **M3 x 30** (the same as the yokes') goes from the end of the sleeve's fin right through the collar into it, ending 3.3 mm into the insert's 4.3.
  - The collar has a lobe for the screw to pass through, from its +X face to its flange. The sleeve's fin starts flush against that lobe and runs about 8 mm past the sleeve's far end to the screw's head.
  - Each lobe sits in a gap no neighbouring lobe or rod tab uses at any travel; string 5 has only one such place.
  - The top row (strings 1, 4, 7, 10) runs under the pickup's height plate, about 16 mm over the string axis for the whole travel. Their lobes sit closer in (14.8 mm, just clear of the sleeve) and off vertical (2°, 56°, 124°, 58°).
- **Printing:**
  - The plug sleeve still prints +X → -X (far end on the bed).
  - The **collar sleeve now prints +X → -X too**, with its flange end on the bed, so its fin stands up past the far end with nothing overhanging.
- **Hardware, per string** (the same McMaster 94459A130 brass inserts as the collars'):
  - Plug end: 1 x M3 x 10 and 1 insert, heat-set into the boss before fitting the spring.
  - Collar end: 1 x M3 x 30 and 1 insert, dropped on by hand.
- **Fitting:**
  1. Screw the spring's end coils onto the post, as before.
  2. Run the sleeve on over them by hand until it bottoms on the flange. The thread brings it home at the same angle every time, so the fin lands over the screw's way. If the fin's hole is just past it, back the sleeve off to it rather than force it on.
  3. Plug end: drive the M3 x 10 through the fin into the insert with the ball-end 2.5 key, from an angle. The inner strings (2, 3, 5, 6, 8) have no straight line in.
  4. Collar end: push the M3 x 30 through the fin and the collar until the tip shows on the +X face. Hold the insert on the tip and turn the screw from the fin's end until it pulls the insert onto the face.
- **Removing:** take the screw out and unscrew the sleeve. The collar end's insert comes off the tip: keep it.

## Shop tool: guide rod saw jig (2026-11-16)

Cuts each 2 ft length of 3/16" stainless (McMaster 89535K84) into three guide rods of 202.5 mm (`direct_bench.ROD_L`), with the 6927A16 hacksaw blade and one Quick-Grip, no vise. One printed part, `tools/guide_rod_saw_jig.step` (217 x 41), PETG, printed as drawn. It takes the **leadscrew saw jig's cap** (`tools/saw_jig_cap.step`): the same part, no new one.

Unlike the leadscrew jig it sits wholly on the table: the piece is 202 long, so it lies in a supported V trough out to the end stop, and the clamp holds the piece side.

1. Lay the jig on the table near the edge, so the clamp's lower jaw reaches under it.
2. Feed the stock in from the -X end, through the short guide block and across the slot, until its end touches the end stop.
3. Drop the leadscrew jig's cap into the channel next to the slot (it sits lower here, on the thinner rod; a rib down the channel's middle holds the rod under it), put the clamp's pad in the cap's pocket and the other jaw under the table, and squeeze. The stack is cap, rod, jig, table.
4. Saw down the slot, holding the long free end of the stock by hand. A blade that runs through cuts the jig's floor, not the table.
5. Unclamp and lift the piece out of the trough. It comes out 202.5 to 202.8; file the burr square.
6. File the stock's fresh end square, then feed it in to the stop again for the second piece.
7. What is left is the third piece, ~202.5 (609.6 less two pieces and two ~1 mm kerfs). Any piece from about 201 to 204.0 fits. If the stock came long and the third is over 204.0, trim it in the jig like the others.

## Direct drive: grip thread at the spring's own pitch (2026-11-17)

The bench showed the 3.6 mm grip thread was wrong for a close-wound spring. The coils had to be pulled apart to fit it, the wire shaved the post's crests, and the bed end of the plug sleeve stopped the spring from cutting its way in.

- **Pitch:** the thread is now **2.31 mm**, one wire per turn: the coils go on as they come off the spring.
- **Turns:** four grip turns at each end (9.24 mm, up from 6.93), because the first bench thread felt short.
- **Cut length: 42 whole coils** (about 97 mm close-wound), cut at a coil end. That leaves 34 working coils, so the rate is unchanged. The plugs' necks are shorter to take the longer spring; the anchor and motors do not move.
- **Groove:** the sleeve's crests reach about 0.55 into the valleys outside the coils, the post's about 0.66 into those inside (tightened after the first bench post was a bit loose). Printed holes come out small, so the wire may cut the sleeve a little going on. The bench showed that holds.
- **Run-out:** the groove runs out through both ends of each sleeve, so a spring threaded right through no longer jams at the far face.
- **Lead-ins:** both ends of each sleeve's bore and the post's free end have a 45° chamfer, so the spring's cut end starts its thread without meeting the squashed first layers.
- **Guide rod hole:** the plug's hole for the guide rod is now Ø5.36 (rod + 0.6). At Ø4.96 and Ø5.16 it was still too tight on the rod.
- **Plug inserts:** the plug's M3 insert pockets are now Ø4.8 round (the insert's 4.7 + 0.1, the rule the M4 inserts settled), so each insert drops in before the iron melts it home. The 4.0 pilot was much too small. The bosses round them stay their old size (a bigger boss meets the neighbouring plugs), so the wall outside each insert is one bead, 0.8: heat it in square and gently. The collar's insert pockets stay at 4.0: there is no room beside the nut's bore.
- **Lock screw holes:** the M3's clearance hole through both sleeve fins and the collar lobe is Ø3.7 (3.6 gripped the screw in the collar sleeve).
- **Reprint:** every plug, both sleeves and every collar (the collar's post carries the thread). The bench set for string 6 is `petg-gf/plug_s6.step`, `petg-gf/sleeve_p.step`, `petg-gf/sleeve_c.step` and `pctg/collar.step`.
- **Fitting:** as before. Screw the spring's end coils onto the post, then run the sleeve on over them until it bottoms on the flange.

## Direct drive: body adapters, the legs' joint to the body (2026-11-17)

One adapter at each corner, `petg-gf/adapter_0.step` to `adapter_3.step` (0: -X/+Y, 1: +X/+Y, 2: +X/-Y, 3: -X/-Y). Each is the old leg adapter's bottom half: the blind mortise for the fixed tenon, the latch pocket and its mouth chamfer, unchanged. On top are **two tenons running along X**. One is under the side wall's middle; the other is under the floor, where the body has a rib for its socket.

Each adapter sits across the joint between the body and an endplate (the keyhead at -X), about half under each. The tenons' sockets are open at the joint face and closed at the far ends.

- **Printing:** PETG-GF, built along X from the adapter's outer end face (on the bed), so the tenons' profile is in the layers. The tenons' outer ends are ramped so they print without a ceiling.
- **Fitting:**
  1. With the endplate (or the keyhead) off, slide each adapter into the body's sockets from the open end, tenons first, until it stops.
  2. Slide the endplate on along X over the adapters' outer halves, then fit its four bar screws as usual. Tightening them pulls the endplate home and traps the adapters in X between the two closed socket ends.
  3. The legs then go on as before: the fixed tenon up into the adapter's mortise until the latch clicks.
- **Removing:** take the endplate off first. The adapters then slide out of the body along X.
- **Not yet carried over:** the signal corner's pogo board. Where the bus comes down a leg is still open.

## Direct drive: grip sleeves merged into the plug and collar (2026-11-17)

> Supersedes the separate sleeves, their lock screws and the "Lock screw holes" and "Reprint" bullets of "Grip thread at the spring's own pitch" (2026-11-17).

Each plug and each collar now carries its own outer wall around its threaded post, so the spring screws into the slot between them. The sleeves, their fins, the collar lobes and the 20 lock screws and inserts are gone.

- **Why no lock:** the spring's two ends are one helix held in two fixed threads. It can only turn by screwing deeper into one end, and it bottoms there.
- **Fits (from the bench):**
  - Outer wall groove: wire + 0.35 (was + 0.3, which took too much wrist to start).
  - Collar post (PCTG) groove: wire + 0.2, unchanged ("a touch loose ... still feels solid").
  - Plug post (PETG-GF) groove: wire + 0.3, halfway between the + 0.4 that was too loose and the + 0.2 that bound.
- **Lead-in:** a 45° chamfer at the slot's mouth on the wall and at the post's free end.
- **Printing:** as before (plug -X -> +X, collar as before). The wall prints with its part.
- **Fitting:**
  1. Screw one end of the spring into the plug until it bottoms.
  2. Screw the collar onto the other end until it bottoms.
  3. Back the collar off, less than half a turn, until its holes line up with the nut's flange, and bolt it on.
- **Reprint:** every plug and every collar. The bench set for string 6 is `petg-gf/plug_s6.step` and `pctg/collar.step`. The old `sleeve_p` and `sleeve_c` files are no longer exported.

## Direct drive: insert pockets from one rule, the collar's nut bore, the yoke's register (2026-11-17)

Every M3 insert pocket now comes from one cadkit rule, chosen by how the insert is used:
- **Heat-set:** a Ø4.8 round pocket the insert drops into before the iron melts it home (Ø4.4 when the pocket lies sideways to the print).
- **As a nut:** slid in by hand and pulled onto a face by its screw. Ø5.5 round, Ø5.1 sideways (the collar clamps' fit).

The changes:
- **Collar (PCTG):** its two inserts were in Ø4.0 pilots. They are now heat-set Ø4.8 pockets like the plug's.
- **Collar bore round the nut's boss:** now Ø11.4, up from Ø10.6, which printed 9.8 and would not take the Ø10.1 boss. Each insert pocket now opens into this bore along a ~1.4 mm slit; the knurl stays just inside the wall.
  - This is fine because the string's load does not go through the plastic. The plate's screws pull each insert onto the steel flange: its mouth is flush with the collar's face.
  - The plastic only holds the collar against the spring (53-68 N, about 34 N per insert) and stops the inserts turning.
  - Heat-set them square, flush with the face, with the slit side toward the bore.
- **Yoke:** the register on the nut's Ø10.2 lip is now Ø10.7, the plank bench's settled fit. The direct yoke had kept the Ø10.6 that was a bit too tight.
- **Plug:**
  - Every hole is cut after every solid, so the guide rod's boss no longer fills an insert pocket back in (strings 4, 6, 7, 8).
  - The guide rod's web starts at the axis, so no notch is left where it meets the neck.
  - The tie bosses grow to two beads (1.6) round the pocket where the neighbouring plug leaves room. Where it does not, they stay at one bead (0.8): the upper boss on strings 4-8, about 0.95 on string 2's.
- **Coupler (plank and wood benches):** its insert pocket is the nut rule's Ø5.1 sideways, up from a hand-drawn 4.8. The belt clamp's side-entry slot keeps its proven 4.8.
- **Reprint:** every collar, every plug and every yoke. The string 6 bench set is `pctg/collar.step`, `petg-gf/plug_s6.step` and the yoke file from PRINT_LIST.md.

## Spring saw jig, collar and yoke fits, plug boss sides (2026-11-17)

- **Spring saw jig** (`tools/spring_saw_jig.step`, PETG-GF, printed as drawn). It is the guide rod jig's sibling: the same hacksaw (McMaster 4075A31), the same 32 TPI bi-metal blade (6927A16) and the same 1.3 slot. One Quick-Grip clamps it through the leadscrew jig's cap (`saw_jig_cap`); there are no screws.
  - **Why one straight cut works:** the spring is close-wound, so a cut square to the axis runs through the wire along exactly one turn. That parts it into two pieces with no loose bits. Each end comes out as a flat face whose last turn tapers to a thin edge.
  - **Length:** the flat end butts the end stop, so each piece is 97.0 (42 coils) from the slot with no counting.
  - **Counting a cut piece:** expect **41 full coils plus a tapered part-turn at each end**. A square cut runs along one turn, so each end's last turn thins to a knife edge, and the two tapered turns together make up the 42nd coil. That is correct. Check the length (97.0-97.4) rather than the count: about 2 mm short means the wire runs thick.
  - **Cap:** its notch is narrower than the spring, so it rides on the spring on the notch's two lower edges.
  - **Use:**
    1. Lay the jig on the table near the edge.
    2. Lay the stock in the V with its end on the stop.
    3. Put the cap in the channel. Clamp cap, spring, jig and table together.
    4. Saw down the slot.
    5. Slide the stock up to the stop and repeat. Five pieces come from one 20 in length; the first cut only squares the factory end.
  - **Sawing:** the spring is not stretched; only its initial tension (~33 N) presses the coils together, and the clamp keeps the kerf from closing on the blade. The wire is spring-temper stainless, so:
    - use slow, full, firm strokes, about one a second;
    - add cutting oil;
    - never let the blade ride without cutting, or it work-hardens the cut.
- **Collar bore round the nut's boss: Ø10.7, with a 0.5 chamfer at its mouth** for the elephant's foot.
  - The first collar's 10.6 fitted once that foot was cleared.
  - The 11.4 that followed it had about 1 mm of play.
- **Yoke's register on the nut's lip: Ø10.8.** At 10.7 it went on only with force.
- **M3 heat-set pockets: Ø4.75** (cadkit), 0.05 under the previous pockets.
- **Plug tie bosses grow to two beads on their free sides.**
  - Where a boss is within ~0.5 of the neighbouring plug, only the half facing that plug stays at one bead.
  - This applies to strings 2, 4, 5, 6, 7 and 8, and both bosses on string 8.
  - Each widened side keeps >= 0.25 from the neighbour.

## Nut stack on two long screws, plug inserts as nuts, shallower keyhead inserts (2026-11-17)

- **Why:** the collar's inserts sat in loose pockets that only stop them turning, so nothing held the collar on the nut against the spring. The plug's heat-set inserts held the spring through their knurl's grip alone.
- **Instrument nut stack** (keyhole plate, yoke, collar):
  - Each of the three has two **ears** past the nut's flange, at 160° and 275°.
  - Two **M3 x 40** go through all of them. The heads sit on the steel keyhole plate's +X face, and the shanks run beside the flange.
  - Each screw ends in an **M3 insert used as a nut**, on an **M3 DIN 125 washer (Ø7 x 0.5)**. Each collar ear runs 4.6 past the stop flange beside the wall round the spring. The washer slides into a slot at the end of the collar's body and the insert into a notch in that extension, both from the side; everything +X of them is a solid 7.8 base.
  - Each yoke ear runs on down beside the flange's rim to the collar's face (a **foot**, 3.5 = the flange's thickness), so the stack is solid plastic in compression with nothing bending. The yoke now prints **+X -> -X** (the plate's face on the bed); the bench yoke still prints -X -> +X.
  - The flange's other holes now carry only the **pin**: one M3 x 10 at 45°, its head in the yoke's slot, its shank through the flange into a blind hole in the collar. It only stops the nut turning.
  - **Assembly order:**
    1. Screw the collar onto the spring and line it up on the nut.
    2. Drop the pin in through the flange.
    3. Fit the yoke and the plate.
    4. Slide a washer and then an insert into each collar ear's slot.
    5. Run the M3 x 40s in.
  - Tighten the screws **snug**: preload above the loads only creeps away, and the spring never lets the joint go slack.
- **Plug ties:** now **M3 x 40**. Each plug insert drops down a Ø4.8 bore from its ear's +X face onto a 5.6 floor and works as a nut, with the full 4.3 of thread. To pull out it would have to punch through the floor.
- **Keyhead:** every M4 heat-set insert now sits only as deep as the lightest string needs: its mouth is 1.0 under the head as that string clamps. The side screws' recess went from 6.5 to 4.9 deep. The height screws' recesses went from 9.5 to 7.5 (row 0) and 6.5 (row 1). The screws, the heads and the bed face did not move.
- **Wood bench (the screws on hand, may creep):**
  - **Yoke:** the M3 x 30s run through the plate, the yoke and the flange's 45° / 225° holes into the collar's inserts, as before.
  - **Collar to yoke:** an M3 x 20 per ear pair. The head goes on the collar ear and the shank into an insert used as a nut in a slot in the yoke ear. No washers, no spacers.
  - **Plug:** keeps its heat-set inserts flush in the -X face, with **M3 x 30** ties, their heads sunk 2.0 in the bench lid (2.0 of lid under them, 2.0 of thread) (lid face to plug face is 30).
- **New hardware for the instrument:** M3 x 40 (40: the ties and the stack), M3 DIN 125 washers (20), and M3 x 10 (+10 pins). The instrument no longer uses M3 x 35 or M3 x 30 (the bench keeps its 30s: plate screws and plug ties). M3 lengths on the instrument: 10, 20, 40 (the M3 x 12 was the plank bench's coupler clamp).
- **Reprint:**
  - **Bench:** the collar, the yoke (`pctg/collar.step`, `petg-gf/yoke.step` in coupons/woodbench) and the keyhead.
  - **Instrument:** every collar, yoke, plug and keyhead, and the laser-cut keyhole plate (now with ears).

## Endplate guide-rod seat opened to rod + 0.85 (2026-11-18)

- The endplate's blind seat for each guide rod was drawn at rod + 0.2 (Ø4.96) and printed too small to take the 3/16" rod (bench, PLA).
- It is now **Ø5.61 (rod + 0.85)**: the measured 1/4" snug fit for an upright hole on the 0.8 nozzle. Small holes shrink at least as much, so this is a starting point, not a measured fit at Ø4.76.
- The three crush ribs over the last 4 mm still reach 0.15 inside the rod's circle, so the rod stays put.
- Printed in plain PLA instead of PETG-GF, the hole may come out a touch looser (PLA shrinks less). The ribs hold the rod either way.

## Guide rod float, collar slot and endplate head holes (2026-11-18)

- **Collar slot:** the rod's slot in the collar is now **rod + 0.1 across** (was + 0.2): less turn before it locks. Its float along the radius is **+-0.4** (was +-1.0): enough for print error between the rod's seats and the screw's axis, without bending the screw sideways.
- **Endplate head holes:** stadiums +-0.4 along the rod's radius, **Ø6.95 across** (the head's 5.5 + 0.6 + 0.85 for the upright hole's shrink). A hole clear of the window has a 0.8 x 45 deg funnel at its mouth; a hole that meets the window opens into it in one smooth cut.
- **Motor plate:** a **4 mm boss** under each motor M3 (the motor's holes are shallow). Motor screws are **M3 x 12**. On the bench, a printed **4 mm spacer** (`wb_motor_spacer`, x4) under each head does the same.
- Reprint for the bench: `collar`, `wb_endplate`, `wb_motor_spacer` x4.
- **Ball seat (bench keyplate, 2026-11-18):** the printed keyplate has a **Ø5.0 x 1.2 recess** round the top of the slit on its -X (yoke) face. Push the ball through the hole, slide it up the slit, and pull the string: the ball drops into the recess and cannot slide back down to the hole while the string pulls. To take it out, slack the string, push the ball back (-X) out of the recess, and slide it down. The steel instrument plate does not have this yet.
- **Ball seat on the instrument (2026-11-18):** the steel keyhole plate is now **two laser-cut sheets**, 3 mm + 1 mm (the old 4 mm). The 3 mm **keyhole plate** goes on top (+X, the stack screws' heads on it). The 1 mm **seat plate** goes under it, on the yoke: the same outline, hole, slit and screw holes, plus a **Ø4.3 hole round the slit's top**. Under tension the ball drops into that hole and cannot slide back down to the Ø4.8 hole. Fit the seat plate first, then the keyhole plate, then the stack screws through both.

## Keyhole flipped: the ball's hole is now ABOVE the string (2026-11-18)

- The ball's Ø4.8 hole is now **5 mm above** the string's axis; the slit runs **down** to the seat on the axis. The endplate's window moved up with it (3.2 below to 7.4 above the axis).
- **Restringing:** feed the ball through the endplate's window and the top hole; it falls down the slit into its seat by itself and stays there with the string slack while you wrap. Under load the seat (the 1 mm seat plate; the bench's printed recess) keeps it from walking out.
- Bench reprints: `wb_keyplate`, `yoke`, `wb_endplate` (the endplate also carries the Ø5.61 rod seat and the ±0.4 head stadiums).

## Keyhole plate: the ball seats its whole length (2026-11-18)
- The keyhole plate is now 7 mm: a 4 mm seat layer (Ø4.3 steel / Ø5.0 printed) the 3 mm ball end sinks fully into, over a 3 mm layer it pulls on. Steel: two laser-cut sheets, 3 mm keyhole plate (+X, screw heads on it) and 4 mm key_seat_plate (-X, on the yoke).
- The printed yoke spacer is 3 mm shorter; the stack length, screws and travel are unchanged.
- Restring: drop the ball in the top hole, let it fall down the slit behind the plate, then pull the string: the ball must go all the way into its seat (flush or below the plate's -X face) before tensioning.
- The steel slit is 2.3 drawn (JLCCNC +-0.1: 2.2-2.4 delivered), so string 10's swollen neck at the ball (2.2) always passes. A heavier set (.080) would need the plate recut. A printed stand-in's slit is sized for its one string.

## Thrust housing: the bearing split 50/50 between housing and lid (2026-11-18)
The 4 mm lid bent under the screw's push toward the motor. The 688 now sits half in the housing and
half in the lid, so the lid is 6.3 thick through its ears instead of 4 (about 4x stiffer); the
bench lid also has two beads round the sunk tie heads instead of one. Overall length is unchanged.
- Press the bearing into either half, then close the other half over it and tighten the two ties
  evenly until the halves meet face to face all round. The pockets are 0.1 short of the bearing, so
  the floors pinch its outer race as the faces close. (A gap let the two ties -- not opposite each
  other -- tilt the lid.)
- Coupler: about 1 mm between the motor shaft's end and the bottom of the D bore. Leave the motor's
  mounting screws loose, turn the screw a few times by hand so the motor finds its line, then tighten.

## Setting the leadscrew: tip on the keyplate, spring closed (2026-11-18)
The screw's position along its axis is now set in the instrument with no measuring:
1. No string fitted. The spring's own 33 N pulls the nut toward the motor until its coils close
   solid; leave it there.
2. Thread the screw in until its tip just touches the keyplate's back face (don't force it).
   To run it in fast, clamp the screw spinner (tools/screw_spin_jig: a capped collar body with a 3/8 in hex on top,
   its M3 x 10 into an insert used as a nut) on the screw's motor end and drive it with a 3/8 hex
   socket at low speed; finish the last turns by hand.
3. Turn collar B onto the 688's inner race from the endplate side, then collar A from the motor
   side (boss on the inner race, paper clearance to the lid), and clamp both M3s. Nothing pushes on
   the screw now, so the collars turn easily.
4. Fit the coupler; the screw's end should sit a few mm past the motor shaft's end inside it.
Travel is then bounded by the keyplate on the endplate (loosening: the restring position, at least
one turn still in the nut on every string) and by the coils closing, which is also where the tip
meets the keyplate (tightening). Tuning uses 15.6 of it; the coils close at 16.5 or more. Re-set
the screw (steps 1-3) whenever a spring is replaced or re-cut.

Screw cut lengths (Tr8x2), per string:
| string | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| mm | 254.7 | 176.1 | 258.6 | 332.4 | 416.5 | 335.6 | 258.6 | 179.3 | 263.1 | 340.8 |

## Thrust housing: the lid twist-locks into the housing all round (2026-11-18)

- The lid lifted between its two ties. Its +X face now carries 5 slant-hook
  teeth (cadkit `joinery.bayonet`), each about 35 deg of arc. They drop
  through 5 pockets in the housing's -X face; twist the lid 36 deg and every
  tooth sits under a lip.
- Fitting: put the bearing in the housing. Look at the lid from its own side
  (from -X). Hold it turned 36 deg from where its ear holes line up, push it
  home, and turn it back until the holes line up. Then fit the ties; they are
  what stop it turning back.
- ORDER MATTERS on the instrument: fit the lids in string order 1 -> 10. A
  36 deg twist would hit a neighbour's ears if that neighbour were already
  on. Start each lid turned:
  - clockwise (then turn anticlockwise to lock): strings 1, 4, 5, 6, 7, 8, 9
  - anticlockwise (then turn clockwise to lock): strings 2, 3, 10
  The woodbench has no neighbours: either way works.
- The housing's ring is now 24.8 across (1.6 wall outside the lips). The lid
  stays 19.5: its teeth carry its pocket wall on up.
- Both halves now print with their mating face UP. The housing stands on its
  lip; the lid stands on the ties' heads' face. Both bearing pockets therefore
  have floors, not ceilings, so the 0.2 sag allowance is gone.
- Expect up to ~0.36 mm of axial play before the slanted faces bear
  (0.15 clearance / sin 26 deg). If the lid still lifts by that much, the next
  step is a draw: the lips ramp down toward the locked position.
- Reprint the housing and lid. The screws, spacers and cut lengths are
  unchanged.

## Brain board: wider, and the +X endplate comes off to fit it (2026-11-19)

The brain board is now 167.7 long, reaching instrument x -167.3 (it was 150.8). That is too
long to drop in short and slide +X, so it now goes in **with the bridge (+X) endplate off**.

- **Fit:** strings off, J5's panel nut off, then the four M3 endplate screws out. Slide the
  endplate off +X.
- Drop the board straight down beside the -Y wall, **at its final x**. Its bottom edge goes
  into the groove in the floor. There is no slide.
- Slide the endplate back on -X. The board's parts ride into their channels in the pocket,
  and J5 comes through its hole until its shoulder meets the wall. Refit J5's nut and the
  endplate screws (snug, ~0.3 N·m).
- **Close to the anchor screws:** the board's -X edge clears the -Y wall's four anchor-screw
  bosses by only 0.8 mm (1.6 mm to the screw heads). Lower it straight down; don't swing its
  -X end in.
- **Swap:** the same steps in reverse. The anchor screws stay in.
- Reprint the body floor section that holds the groove (now only the board's own length).
  The endplate pocket only changes where the board's parts moved.

## Wall bars: laser-cut 6 mm cold-rolled steel from JLCCNC (2026-11-20)

The two wall bars now come from JLCCNC, on the same order as the laser-cut plates. They are cut
from 6 mm cold-rolled sheet (`steel/wall_bar.step`), not 1/4" A-36 bar from Speedy.

- **Thickness 6.0, was 6.35.** 6 mm is JLCCNC's thickest steel sheet. The bar stays centred in
  its wall, so each face moves in 0.175 and the channel shrinks to match. Reprint the wall
  sections.
- **Anchor holes come cut.** The four Ø3.3 holes for the anchor's M4 screws are laser-cut
  through each bar. Tap them M4; there is no drilling. Each screw engages about 0.2 mm less
  thread than in the 6.35 bar.
- **End holes are still ours.** Drill and tap the two M3 holes in each end as before, using
  the drill jig. Only 1.75 mm of steel is left either side of the 2.5 tap drill, so keep the
  drill square to the end.
- **Rust:** cold-rolled steel rusts bare. Zinc-spray the bars before they go into the walls,
  as with the A-36.
- **Why:** user, 2026-11-20. JLCCNC costs about $29 more per instrument than Speedy, mostly
  express shipping on 51 kg of steel. One order and less shop time were judged worth it.

## Nut end: the flex-clamp endplate replaces the keyhead (2026-11-22)

The -X end of the instrument is now the nut flex-clamp endplate (`src/test/nut_endplate_study.py`)
round its steel clamp (`src/test/nut_flex_study.py`). The v2 keyhead is retired and its code
removed (git history has it); the wood bench keeps its v2 nut block.

- **The chassis is 33 mm longer at -X.** The endplate's bed face sits 28.3 further -X than the
  keyhead's, and its thin band is only the 8 mm the load needs. The body, both wall bars
  (647.1 long, was 614.1), the top panels and the -X leg adapters all run to the new joint
  (x -657.3). Reprint and reorder them.
- **String channels.** Across the string area (y -45.7 to +45.0) the endplate's walls between
  the slots stand up to 0.2 under the datum's ground underside, 4.96 above the top panels.
  String 1 (.012 = 0.30) cannot slip over a wall into the next slot when you thread it.
  Outside the string area the endplate stays flush with the top panels.
- **Fit the datum straight down** onto its standoffs. If the walls touch its underside (print
  error), let the tie screws pull it down. Do not shim it up: the datum's height sets every
  string's clamp.
- **Bar screws at -X:** M3 x 16, head and washer flush in the bed face, as at +X.

### Nut end: datum 12 mm, four tightening passes (2026-11-22)
- **Datum bar 32 x 12** (was 19). It is sized by the bar now: at the strongest clamp the
  middle strings sit at most 51 um high at fret 1, and a bar needs 1.34 N extra to press all ten
  level -- under a bar's own ~2 N weight (study check `bar_level_force`, limit 1.5 N).
- **Tie screws: M4 x 20 button, top and bottom** (were x 25): 10.4 into the standoff from the
  datum, 7.8 from the floor.
- **Clamp the strings in FOUR passes, 1 -> 10, each key turned until it stops (flat).** Every
  string tightened bends both bars and unloads its neighbours; the weakest clamp is 462 N
  after three passes and 524 N after four (slip 447). The fourth pass barely turns the keys.
- **Floor bar 14** (was 16; the study now bends it at its real 37.3 width, not 20): 95 MPa,
  same four passes; 12 would leave 498 N, 10 never settles. A bent-sheet channel floor was
  rejected: the shoes load its web mid-span between the flanges (4 mm 573 MPa, 6 mm 239 MPa).

### Keyplate: keyhole v4, three laser sheets (2026-11-22)
- **Stack, +X to -X: the 3 mm keyhole plate (load sheet), then TWO 2 mm pocket sheets** (one
  outline, `steel/key_seat_plate.step` x 20), on the yoke. Same 7 mm, outline, ears and M3 x 40s.
  The old 4 mm seat sheet is gone.
- **The ball seats HOLE UP only**, in a 4.25 x 3.2 pocket round the axis, bearing on the load
  sheet. A sideways ball falls through the 3.2 slit; it cannot hang half-seated.
- **To string:** drop the ball through the Ø5.4 entry (any roll), let it fall behind the plate,
  pull the string: it rolls hole up into the pocket. If it comes back out the entry, it was not
  hole up -- drop it again.
- **The slit is 3.2** (was 2.3): it takes a .080 and its swell at the ball.
- The yoke's ball pocket behind the plate is now 4.6 deep and 5.4 wide (a ball in any roll).

### Shared guide rods, one collar part (2026-11-22)
- **13 rods, not 20.** Each collar grips its own rod (a jaw: the tab and slot, trimmed back) and
  HOOKS the rod of the string three over (-Y, same row). Strings 8-10 hook three NEW rods, 69.4
  long, seated in the endplate only (cut them from the rod offcut).
- **All ten collars are ONE part** (same print, any position). Every screw axis now sits where
  the middle of the .010-.080 envelope leaves its bend (`direct_bench.DRIVE_GAUGE`), not where the
  demo set's string does, so every shared pair sits exactly 28.5 apart at one height.
- **Clearance between collars sharing a rod: 0.9-1.0** (each jaw stops 0.6 short of the split
  line). The own jaw has 0.13 play a side on its rod (0.27 at the far end of the radial float).
- **Install:** the collars slide past each other on a shared rod; no order to keep. Fit all ten,
  then push each rod home from -X as before (new rods: from -X into the endplate seat).

### Frugal assist spring: 9664K27 music wire, 29 coils (2026-11-24)
- **Spring stock is McMaster 9664K27** (music wire, 0.625" OD x 0.063" wire, 36" sticks, $8.74),
  replacing the 9665K36 stainless. Cut it into pieces of **41 whole coils** (65.6 long): 29 working
  coils plus **6 grip turns** at each end. 13 pieces a stick. Cut it in `tools/spring_saw_jig.step`.
- **Force:** 56 N at slack, 53 N at open pitch, 44 N at full raise (the stainless: 59 / 53 / 35):
  more help at the top of a raise.
- **Protect it:** wipe on a PTFE dry film (no oil or grease) before fitting.
- **Setting the screw tip:** this spring no longer closes solid near the travel, so use the
  **spring gauge** (`tools/spring_gauge.step`, PETG-GF, print standing on an end): with no string
  on, slip the C over the spring sideways between the plug's and the collar's stop flanges and let
  the spring pull the collar onto it. Thread the screw in until its tip touches the keyplate's back
  face, back it off half a turn, clamp the collars, then slide the gauge off. One gauge does every
  string. Screw cut lengths are unchanged.
- **Not yet proven:** the grip of a 1.6 mm wire in the printed thread. Bench it first with the
  **spring grip coupons** (`coupons/spring_grip_plug.step` PETG-GF, `coupons/spring_grip_collar.step`
  PCTG, flange down; `src/test/spring_grip_coupon.py`): screw a 41-coil piece onto both, hang ~6 kg
  through the Ø10 holes for a day, and report whether it went on by hand, held, walked or shaved a crest.

### Tie spacers cut from tube (2026-11-24)
- **The anchor ties' spacers are cut from McMaster 7237K16 aluminium tube** (3/16" OD x 0.014 wall, 1 ft lengths, $2.22; it rides in the McMaster order with no extra shipping, where a 6 ft length adds a long-parcel charge, and K&S 8104 from Ace is the same tube): 13.0 long, 20 an instrument (one 1 ft length with the kerfs). Cut with a fine hacksaw or a tube cutter in a stop jig so all 20 match to +-0.1, square and deburr both ends. The bore (4.05) is loose on the M3: it only carries the lip's pull to the plate.

### Wall bars: hot-rolled bar bought cut to length, drilled with jigs (2026-11-24)
- **Buy:** Metals Depot F214312, 1/4" x 3-1/2" hot-rolled A-36, **cut to 25-1/4"** (641.35,
  `direct_bench.bar_order_l`; their cut is +-1/16"). Two a instrument. Replaces the JLCCNC
  laser-cut 6 mm bars; the walls' channels are back to 1/4".
- **Mill tolerances are designed in:** each channel fits the thickest bar (+0.30) and the widest
  (+1/16"). The bar sits on its channel's floor; any extra width rises into the channel.
- **The two datums:** mark each bar's **+X END** and **BOTTOM EDGE** before drilling, and fit
  it that way round. Every hole is measured from those two.
- **Length tolerance goes to the nut end:** the anchor screws hold the bar along X, and their
  holes are measured from the +X end. So the +X end always stops 1.0 short of the +X endplate's
  back wall. The nut end stops 2.5 to 5.6 short of the nut endplate's, depending on the cut, and
  sits 3.4 to 6.6 into its pocket. Don't file the bars to length.
- **Anchor holes:** use the drill plate `tools/wall_bar_drill_plate.step` (PETG-GF, printed face
  down).
  1. Lay the bar flat on the drill press table.
  2. Push the plate onto the bar's face, its stop on the +X end and its lip under the bottom edge,
     and clamp it.
  3. Drill the four holes 3.3 through, oil, slow.
  4. Tap them M4.
- **End holes:** use the end cap `tools/wall_bar_drill_cap.step` (printed standing on its back).
  1. Slide it over a bar end, the grooved wall held to the bar's face.
  2. Drill the two holes 2.5 to the depth in `direct_bench._wall_bar` (11.5 at the nut end).
  3. Tap them M3.
  4. Repeat at the other end.
  - The nut end's screws are M3 x 20, which reach 6.4 into the shortest bar and 9.5 into the
    longest.
- **Finish:** wire-wheel off the mill scale and spray cold-galvanizing paint before fitting.
- **Tools:** a 3.3 and a 2.5 cobalt bit, M4 and M3 hand taps, cutting oil.

### Nut datum and floor: stock 304 flat, cut to length (2026-11-24)
- **Buy:** Metals Depot F512112, 1/2" x 1-1/2" 304 stainless flat, **cut to 3-1/2"**, two per
  instrument (one datum, one floor). The model uses the bar exactly as bought: 12.7 x 38.1.
  Was a JLCCNC-machined 12 x 32 datum and a 14 x ~37 floor.
- **Datum:** the +X face stays on the fret-0 bar clearance, so the extra 6 mm sticks out -X,
  over the strings. Grind the underside and the +X lower edge's R1.5 as before.
- **Floor:** the -X face sits on the printed wall, as before.
- **Holes only, no sawing:** drill the tie-screw clearance holes and counterbores in 304 with a
  cobalt bit, cutting fluid and a slow speed. Don't file either bar to length.
- **Checks** (`src/test/nut_flex_study.py`), all OK:
  - The datum's bar force to level at fret 1 is 0.98 N (was 1.39).
  - Stresses: datum 110 MPa, floor 115 MPa.
  - The weakest clamp after 4 passes is 526 N (slip is 447).
  - Tie threads go 9.7 and 11.1 into the standoff.

### Every guide rod the same (2026-11-24)
- **The three new shared rods are full 202.5 rods now**, like the other ten (the 69.4 pieces are gone):
  each runs from its endplate seat back through the anchor plate into a seat on the plug of the
  string whose collar hooks it (strings 8-10's plugs carry a second rod boss), capped by that
  string's housing (a second cap boss). The anchor plate has three more rod holes.
- **Install:** as every rod: push it home from -X through the plate and plug into the
  endplate seat, then fit the housing. Five 2 ft lengths an instrument (13 rods).

### Nut end: -X face flush, tail channels open (2026-11-22)
- **The endplate's -X face is flush with the clamp screw heads when fully installed** (stack
  flat). A loose head stands up to 0.3 proud: expected. 2.7 shorter than before.
- **The tail channels run out through the -X face** (no 1.6 end wall): push each string's tail
  straight through.

### Nut end: standoffs clocked flat to +X (2026-11-23)
- **Each tie standoff sits with a FLAT facing +X** (corners on +-Y). The string load bears on the
  pocket's flat face (about 4 x 36 mm a standoff, under 2.5 MPa at 10 x 147 N), not on two
  corner lines that had to sink ~0.3 mm into the plastic first.
- **Install:** turn each hex until a flat faces the +X end before dropping it in; it only goes in
  that way (or at 60 deg steps, which are the same).
- The standoff pair is 0.57 further out in Y (the pocket's corner now points that way); the
  floor and datum hole positions move with it.
- In the print (+X up) the flat is a short ~4.2 mm bridge; any sag squashes flat at first load.

### Stack ears nearly opposite: 50 / 232 deg (2026-11-23) -- SUPERSEDED: the stack without ears, below
- **The two long M3 stack screws now sit 178 deg apart** (50 and 232 deg, was 160 / 275), on
  the keyhole plate, yoke and collar alike. The stack clamps near square. 232, not 230: at full
  slack the 230 head ran into the +X endplate beside the shared rod's seat. Turning both ears met
  the next string's stack; no pair nearer 180 than ~30 deg kept 1.6 walls AND cleared the
  neighbours, and the user chose 2 deg off with the thin walls below.
- **+X endplate head holes sized to the stack's real float** (0.06 in / 0.4 out along its rod's
  radius: the hook on the shared rod stops it inward), not the old +-0.4. Where a head's hole is
  within two beads of a rod's seat (1.26 beside the hooked rod's) the two are cut as ONE opening
  over the hole's depth; the rod is still gripped deeper in its seat. Head to head: 1.83.
- **Collar:** the ear's washer pocket sits 1.52 from the hook's bore (kept, user 2026-11-23).
- **Collar:** the insert's bore starts at the ear's end (it ran 1 past and nicked the sleeve).
- **The pin (M3 x 10) moves to the flange's 135 deg hole** (was 45, now beside an ear).
- **Steel keyhole plates:** their two ear holes move. Nothing was bought (user, 2026-11-23: no
  metal since the v1 inserts), so the plates are simply quoted from the new drawing.
- Adjacent strings' stacks stay 1.18 apart (collars) and 1.41 (yokes, plates).

### Print settings: endplates (2026-11-23)
- **+X endplate: 4 walls (3.2 mm on the 0.8 nozzle), top AND bottom shells 3.2 mm (8 layers at
  0.4), 15 % infill.** 2 walls is not enough. The FEA put 3.2 mm of solid on EVERY face; the slicer
  only gives that with all three set. The endplate prints +X -> -X, so the strings pull each axle
  into its bore's roof, which the slicer lays as BOTTOM skin over the hole, and the bending
  stress peaks in the two end faces (first / last layers): default shells (~1.2-2 mm) leave the
  axles bearing on thin skin over sparse infill, where creep keeps going.
  FEA at 147 N on every string (tools/endplate_fea.py, FEA_SHELL): solid 0.44 mm deflection /
  18 MPa (99.9 % of the part); 4 walls + 15 % 0.59 mm / 22.5 MPa; 2 walls + 15 % 1.01 mm / 32 MPa.
- **Other parts:** collars and anchor plugs (53 N spring load, always on) also 4 walls; they are
  thin enough to print nearly solid. Default (2 walls) elsewhere, including the -X nut endplate:
  its string load stays in the steel clamp loop and the standoff flats bear < 2.5 MPa on it.
  Re-snug the wall-bar screws once after the first few weeks (preload settles in the plastic).
- The sharp notch where the J5 opening meets the 1.2 skin in front of the brain board's edge is
  the one peak that grows with the mesh (a singular corner): round it before it is relied on.

### Assist springs: one force, 53 N, every string (2026-11-23)
- **Every string's spring is set to 53 N at open pitch** (was 53-68 N by position), so any set's
  strings, at their intended tension, work in any slot.
- **All ten anchor plugs are now the same part** (one neck length). The spring piece is unchanged
  (42 coils of 9665K36).
- **Leadscrews: one cut length per motor station**, not per string: 185.8 (strings 2, 8),
  263.8 (1, 3, 7, 9), 340.8 (4, 6, 10), 417.8 (5). Every tip sets to the same x.
- Margin: the lightest common wound strings (~19 lbf open, e.g. E9 light D3 .028w) stay 7.5 N
  over the spring even lowered a full 3 semitones.

### Keyplate: 3 + 3 mm, one pocket sheet (2026-11-23)
- **The stack is the 3 mm keyhole plate plus ONE 3 mm pocket sheet** (`steel/key_seat_plate.step`,
  now 3 mm x 10), 6 mm in all (was 3 + 2 + 2). JLCCNC, 304, 10 instruments: $64 against $90.
- The yoke's spacer is 1 mm longer, so the stack's length, the travel and the M3 x 40s are unchanged.
- A seated ball (hole up) now stands about 1 mm behind the stack, into the yoke's pocket. Seating is
  unchanged: a misrolled ball still stops outside the pocket, a sideways one still drops through.
- **Setting each leadscrew: thread it in until the tip touches the keyplate's back face (spring
  closed, no string), then BACK IT OFF HALF A TURN** (1 mm on Tr8 x 2). That keeps 0.94 between the
  tip and a seated ball at full travel. Cut lengths are as listed above.

### Nut endplate: top raised to the thick band's full width (2026-11-23)
- Over the thick band (the +X block) the top now rises to just under the datum across the band's
  full width (+-46.26, read from the steel + wall, not typed). It had stopped at the string area
  (-45.7..45.0) and left a 0.565 / 1.26 shelf at deck height on each side.

### Shared-rod collars: even split (2026-11-23)
- **The collar's own jaw and its neighbour's hook now split their shared guide rod evenly**: the
  split line through the rod bisects the directions to the two collars, so each grips the half
  facing it (was square to the owner's radius, a full half on one side, a thin hook on the other).
  Every collar is still one identical part.

### +X endplate: flush brain-board panel (2026-11-23)
- **The brain board's ports look out through a 1.6 mm cover; the board itself is hidden.** Openings
  and the J5 counterbore are read from src/brain_board_pocket.json (bronner's export), not typed.
- **USB-C:** two 9.4 x 3.7 stadium openings; the shells stand 1.5 past the board edge, 0.43 behind
  the outer face.
- **J5 (1/4" jack):** its nut sits in a 15.6 mm counterbore in the face, clamping a 4 mm boss.
  **Tool: a thin-wall 11 mm socket** reaches the nut.

### Jack nut socket: a printed tool, turned with the hex key (2026-11-23)
- **The 1/4" jack's panel nut is turned with a small printed socket that ships with the instrument**
  (tools/jack_nut_socket.step, src.jack_socket): an 11.4 AF hex in a Ø16.4 body, 10.7 long. Push the
  stowed 2.5 hex key through its cross hole and use it as a T-handle. No 11 mm metal socket needed.
- **The endplate's counterbore grows to 16.96 (was 15.6) and the boss behind it to 20.16 (was
  18.8)**, so the socket fits with 1.6 of plastic round it. Both are derived from the socket in
  src.jack_socket and passed to the board's panel spec; the +X endplate follows once the brain
  board's pocket export is regenerated.
- Hand-tight is the goal: the socket grips the nut's 2.05 head.

### Wi-Fi antenna: inside the body, on a floor tab (2026-11-23)
- **The CM5's external Wi-Fi antenna (Raspberry Pi Antenna Kit SC0480) mounts INSIDE the body.**
  Nothing sticks out of the instrument. It sits on the floor of the -Y bay beside motor 8, the
  dipole lying along -X (src/antenna.py holds the placement; the build's ANTENNA gate keeps it
  15 mm from metal and 10 mm from board copper).
- **Bulkhead:** push the SMA bulkhead through the D-hole in the floor tab from its +X side, flat
  up, toothed washer between the hex and the tab. On the -X side: the nut, finger-tight plus a
  little. The flat keys the thread, so no spanner is needed on the hex.
- **Dipole:** screw it onto the bulkhead, then press it down into the saddle clip near its tip
  (it snaps past a 7.2 mouth).
- **Cable:** the 205 mm U.FL lead runs from the bulkhead's +X end to the CM5's U.FL connector on
  the brain board, about 105 mm straight. Leave it loose and clear of the motors.
- The D-hole (Ø6.5, flat 6.0 across) prints sideways with its flat as the ceiling, drawn at the
  kit's panel sizes. **Unverified: print coupons/test_antenna_dhole.step (the real body round the tab, floor on the bed;
  src/test/antenna_dhole.py) to check the thread passes and the flat keys it.**

### The stack without ears: one-piece collar, inserts down access channels (2026-11-23)
- **No ears on the keyhole plates, the yoke or the collar.** The two stack screws are now
  **M3 x 35** through the nut flange's OWN holes (the nut is turned 45 deg, so two holes sit at
  +Y and -Y). The washers (20) and the M3 x 10 pin (10) are gone: the screws through the flange
  keep the nut from turning. Adjacent collars go from 0.215 apart to 2.4 (strings 1-2).
- **Collar:** one piece, PCTG, printed +X face down (builds +X -> -X), on the 0.8 nozzle. Two
  Ø5.5 ACCESS CHANNELS run from its -X end through the spring's grip and the stop flange to a
  pocket in the solid band. They split the inner post in two halves; the outer sleeve has a bump
  over each channel instead of a slot. The lip under each pocket is 1.9 thick.
- **Assembly, per string:**
  1. Drop an M3 brass insert (the usual 4.7 x 4.3) down each channel by hand -- it is used as a
     NUT, never heat-set. It stops on the lip.
  2. Stack the nut (on the leadscrew), the yoke and the two keyhole sheets on the collar's +X face,
     the nut's holes lined up with the channels.
  3. From the keyhole plate's +X face, an M3 x 35 through each hole, the plates, the yoke, the
     flange and the lip into its insert. If it spins while the screw starts, press it onto the
     lip with a rod down the channel; snug the screws (the spring holds the joint).
  4. Thread the spring on as before. Its grip crosses the two channels each turn (the split's
     edges are chamfered 45 deg so the wire does not catch).
- **Yoke:** a boss over each screw (the Ø22 yoke left one bead outside a hole at r 8); the wall
  between each screw and the nut-lip register inside is 0.75 (one bead, as the collar's lip).
- **Steel keyhole sheets:** no ears; a lobe (R 4.7, a 3 mm web) round each Ø3.4 hole. Nothing
  was bought, so the plates are simply quoted from the new drawing.
- The +X endplate's head holes move with the heads (r 8, +-Y); 5.2 of plastic between them.
- **Unverified:** the spring's grip loses 21 % of its turn to the channels (4 turns left,
  ~0.5 MPa). A hang test (~110 N for a day) on one printed collar is worth doing before a set.

## Optical ribbon: plug it under the board, then lay the board on the plinth (2026-11-23)

The optical board's end of the brain ribbon (brain J4, 20 ways) is a 2 x 10 1.27 mm header on
the board's UNDERSIDE, at its -Y end (src/deck_v2_region.py J4, declared ahead of the board's
redesign). It points -Z into a slot through the optical panel's plinth; the strip's top face is
under the strings and has no room for a header and socket.
  1. Feed the ribbon up through the slot from the body cavity (red stripe = way 1 = the -Y end).
  2. Press the IDC socket onto J4 with the board held above the plinth, ribbon leaving +X
     (toward the endplate).
  3. Lay the board on the plinth, the socket dropping into the slot; ease the ribbon down as it
     goes. Never press a seated board down onto a socket that has not gone into the slot.
- The redesigned board carries this one part on B: two-sided assembly at JLCPCB.

## Wood bench, dual rod: string 6 with the shared guide rods (2026-11-24)

String 6's bench rebuilt for the drivetrain as the instrument has it now. String 6's collar grips
its own rod (rod 5) with its jaw and hooks rod 8 (string 9's own rod) on the far side, so the turn
and the swing about the rod are both locked. `python3.12 -m src.wood_bench` writes every print to
`coupons/woodbench_dual/` with a PRINT_LIST. The first bench's `coupons/woodbench/` stays as printed.

- **Rods:** two 3/16 in 304 rods, each ROD_L 202.5 (a third of a 2 ft McMaster 89535K84). The cut
  length has not changed since 2026-11-14, so the first bench's rod is still rod 5, and a second
  third of the same stock is rod 8.
- **Rod 8, +X end:** pushed home into a new seat in the endplate slice, with the instrument's seat
  and crush ribs.
- **Rod 8, -X end:** through the anchor stand-in's web and a post on the web's -X face. The post
  clears collar B's swept circle by 1.6.
- **Order:** put rod 8 in before the drive, from -X through the post and web into the endplate seat.
  The collar's hook then goes over it as the drive goes in.
- **The stack is the instrument's** (see "The stack without ears", 2026-11-23): the one-piece
  collar, two M3 inserts down its channels, 2 x M3 x 35 through the keyplate, yoke and nut flange,
  and the keyplate's lobes. The keyplate is still a PETG-GF stand-in. The old ears, their 2 x M3 x 20
  and the hold washers are gone. The plug, lid and ties are still the bench's (M3 x 30 on hand).
- **Endplate slice:** widened -Y to the plank's edge line to take rod 8's seat.
  - Its -Y wood screw moves onto a flange off the joint face at the plank. The old spot's access
    shaft would have cut down through the seat.
  - The anchor's rail is 12.8 shorter and butts that flange, so the prints still set the
    anchor-to-endplate spacing.
  - The anchor's -X, -Y base screw moves +Y, out from under the post.
- **Reprint:** collar (PCTG), yoke, keyplate, plug, wb_anchor, wb_endplate.
- **Reuse as printed:** housing, lid, coupler, clamp collars, tie spacers, motor mount and spacers,
  keyhead, nut shoe (each STEP checked equal by volume and size).
- **Checked:**
  - Overlap: clean at both ends of the travel apart from designed contacts (both rods' crush ribs,
    the self-tapped board screw, the motor's face screws).
  - print_check: no new sites beyond rod 8's bore teardrop ledge (as rod 5's).

### The wood bench endplate's buttresses (2026-11-24)

The dual-rod bench's endplate bowed -X under the string. It now has two 45 deg buttresses off its
joint face, one each side of the drive. The +Y one is 10 wide (y 14..24; the slice is widened to 24
for it). The -Y one is 4 wide, between the plank's edge line and rod 8. Their tops at the face are at
z -36.5, 3.5 under the R1 board, and their feet reach x -90.5.

- **Flanges:** both buttresses stand on base flanges that run -X to x -103.3.
- **Screws:** six wood screws now, four on the +Y side and two on the -Y flange. The -Y screws sit
  -X of the optical rest bracket, because a screw's access shaft beside the face would cut it.
- **Rail:** the anchor's rail stops at x -103.3 and butts the -Y flange.
- **Reprint:** wb_endplate and wb_anchor.

### Screw lengths trimmed (2026-11-25)

The instrument now uses five M3 SHCS lengths: 40, 35, 25, 20 and 10.

- **Motor mounts:** M3 x 10 (was 12), four per motor. Each plate boss is now 2 mm (was 4), so the
  screw still reaches 4 into the motor. Reprint: motor plates.
- **Collar and coupler clamps:** modeled and BOM'd as M3 x 10. Benches built before this use M3 x 12,
  which works for now.
- **Stack screws:** stay M3 x 35. An M3 x 40 (to share the plug ties' length) hits the drive
  spring's coil in the collar's grip.
- **Endplate bar clamps:** both ends M3 x 20 (the nut end was 16).
- **Unchanged:** plug ties M3 x 40, nut clamp screws M3 x 25.

## Drill press: grip test slice (2026-11-26)

- Print `coupons/drill_press/dp_grip_slice_head.step` and `dp_grip_slice_insert.step` flat, in PETG-GF.
- This is a 14.4 mm slice through the handle fork: two side arms with pads, and the cross wall in front of the grip. It is open behind the grip, like the fork.
- Set the M4 heat-set insert from the `_insert` half's outer face.
- Slide the halves onto the grip from either side and close them with one M4×20 button screw from the `_head` half.
- Try it at several heights below the trigger. Tighten it, then twist the drill by the chuck. Note where it rocks or slips, and how far the 1.6 mm slit stays open.
- The slice is weaker than the fork, so slip here is a warning, not a verdict.

## Drill press: collar test (2026-11-26)

- Print `coupons/drill_press/dp_collar_test_head.step` and `dp_collar_test_insert.step` in PETG-GF, standing on their chuck end.
- Set two M4 heat-set inserts from the `_insert` half's outer face.
- Fit the halves round the drill head, chuck-end face flush with where the 45° step starts, and close them with two M4×20 button screws from the `_head` half.
- The 5 mm bore (56.4) is the only contact. Behind it the bore opens at 45° to 64.4 so it stays clear of the LED bump and the band's lugs.
- Check that the clutch ring still turns freely. Look inside the cone for rub marks from the bump. Twist the drill against the collar to see how well 5 mm holds.

## Drill press: one-piece clamp test (2026-11-27) -- SUPERSEDED by v2 below (gripped the 56 land; pads too low)

`coupons/drill_press/dp_clamp_test.step` (src/drill_clamp_coupon.py): the collar and the handle fork
as ONE part, a C split at y = 0 from the grip's cross wall to a thin back beam on +X (the flexure).
PETG-GF, on its bottom face as exported, no supports. Hardware: 2x M4 x 20 button screws, 2x M4
inserts used as NUTS (not heat-set).

1. Slide each insert down its channel from the +Y outer face (lug face and cross wall's +Y end)
   until it stops on the pocket floor. Thread the screws in a turn or two from the -Y side so the
   inserts stay put.
2. Pull the two fork arms apart by hand (~10 mm each side at the grip end; the back beam flexes
   ~3 deg a side, under 1 % strain) and lower the drill in from above, chuck first, handle on the
   fork side. The torque ring passes through the collar; the grip drops into the open fork.
3. Let go, seat the collar's chuck-end face where the 45 deg diagonal starts (the land is the 5 mm
   of Ø56 above it), then tighten the cross-wall screw first (long lever, closes the whole C), then
   the collar screw.
4. Test: twist the drill by the chuck against the part; look for rub marks in the relief cone (the
   LED bump), check the clutch ring turns free, note any slip at the land or the grip pads.

## Drill press: one-piece clamp test v2 (2026-11-28)

**Revised 11-28 after the first v2 print (same file name):** the collar bore is one Ø60.5 top to
bottom (halfway between 58.4 and 62.6; 56 was too tight on the chuck; no ramp, no relief by the slit),
so the drill drops straight in; the collar's slit is 8.0 so its screw closes the bore onto the 58 ring
(8/π = 2.5 off the diameter; its head sits in a 3.6 counterbore, insert 6.4..11.4); the cross wall rises 104 → 113
to meet the grip's front; the pads sit 31 apart (was 34) and the wall's slit is 4.0 (was 1.6), so the
pads touch the grip early and the screw still has ~3 mm to squeeze; the 16 thick neck runs into the
collar's outer circle and tapers to 8 by the arch's apex (no step under the hand). **11-29 (after a print on the drill):** the grip section moved 40 nearer the trigger:
cross wall x -87..-71 (its top sloped along the grip's front, 0.3 under it), pads x -84..-54, the plates end
at -90; the arch over the trigger finger is now x -38..-71 (vertical sides to tip+98, 45° roof); the plates
stay 16 thick to their end. The
original v2 text follows.

`coupons/drill_press/dp_clamp_test2.step` (src/drill_clamp_coupon.py). Grips the SILVER RING after
the numbers (Ø58, bore 58.4, all round but a 35 wide gap at the handle), its top face just under the
body's lip. 8 thick side plates (16 thick by the F/R knob, 11-28: the 8 x 7 neck was fragile) hug the handle (1 off its 35 neck) up to tip+152, their underside an
arch that stays over the trigger and your finger; the F/R knob is left free both sides. Pads on the
grip's flanks from tip+120 to +152. PETG-GF, as exported, no supports. Hardware: 2x M4 x 20 button
screws, 2x M4 inserts used as NUTS.
**F/R switch pocket (11-29):** the switch's underside hit the clamp by 5 in X; a 7 (x -38..-31; 5 at first, widened 11-29) x 9 (|y| 18.5..27.5) x 4
(z 107.5..111.5) pocket each side, symmetric (`FR_SWITCH`). Opens through the top, so no bridge; 145.9 cm3.
**Cross wall 4 lower (11-29):** the grip landed on the wall first and held the rim 4 above its rest; the wall's
whole sloped top dropped 4 (`WALL_DROP`): 105.1 at x -87, 101.9 at -71; its pin to z 94.95. 143.8 cm3.
**Switch pocket 2 more -X (11-29):** `FR_SWITCH` x0 -40. The trigger arch's roof dropped 2.4 (`ARCH_DROP`) so the
angled support's section at x -38.5..-40.5 is no smaller than before (226-295 vs 224-257 mm2 per side).

**THE PRESS, v3 (11-29): `coupons/drill_press/dp_plate.step`** (all five parts, 222 x 244; also one STEP each:
dp_base, dp_bridge, dp_sled, dp_clamp, dp_pad). The jaw and the old collar/fork are gone (STEPs in _superseded).
- The CLAMP is the tested one-piece clamp plus a hold-down TAB off the back beam's middle (the one point that
  does not move as the halves close). It sits on the SLED and one M4 x 10 goes down through the tab into a
  heat-set insert in the sled's back wall.
- The SLED: a C cradle under the clamp's ring (the push down goes straight down it), two 45 deg gusset ribs
  under the clamp's lug/back, a back wall between the housings, and cheeks 1.6 off the clamp's back blocks
  (the drill's twist; the blocks swing ~1.1 out as the collar closes). Every wall stands on the bed.
- The RODS moved behind the clamp, XR 65 -> 90, so the bridge clears the clamp's back at the top of the
  stroke (2.0). The base is narrowed to +-46 (was +-70) and ends at the bosses' lugs.
- Assembly: base, rods, bridge, sled on the bushings as before; drop the drill into the clamp, set the
  clamp on the sled, M4 x 10 through the tab; then tighten the collar and wall pinches.
- Hardware: 8 M4 x 20 (bosses 4, housings 4) + 2 M4 x 20 on the clamp; 1 M4 x 10 hold-down; stop M4 x 40 +
  M4 x 10 lock; inserts as before plus one for the hold-down.


1. Slide each insert down its channel from the +Y face (lug and cross wall) to the pocket floor;
   start the screws from -Y a turn or two.
2. Spring the halves open (~6 mm a side at the grip end) and lower the drill in from above, chuck
   first: the turning ring passes the collar, the handle drops between the plates.
3. Push the part up until the collar's top meets the body's lip over the silver ring. Tighten the
   cross-wall screw first, then the collar's.
4. Check: the clutch ring turns free; the F/R knob pushes both ways; your finger reaches the
   trigger; the pads sit on the grip (if they still sit short of the grip's back, say by how much).
   Then twist the drill by the chuck against the part and push it up through the part.

## Spring thread coupons: inside vs outside, 0.8 nozzle (2026-11-29)

`coupons/spring_thread.step` (src/test/spring_thread_coupon.py; ONE STEP, seven separate named pieces: post_010..040, sleeve_025..045, in that order along X), for the 9664K27 spring (1.6 wire, the
instrument's grip thread: its own pitch, 6 turns, 45° lead-ins). ONE PIECE PER VARIANT, each on its
own 2 mm round flange, a Ø6 hole through; the piece name's number is the groove's clearance over the
wire in hundredths (`_030` = +0.30). 0.8 nozzle, flange down, no supports.

- POSTS (inside thread): `spring_thread_post_010/020/030/040`, 19 Ø x 11.6, ~1.5 cm³ each. Print in
  BOTH materials: the 11-17 bench set PCTG (collar) +0.2 and PETG-GF (plug) +0.3 separately.
- SLEEVES (outside thread): `spring_thread_sleeve_025/035/045`, 24 OD (3 beads past the groove; the
  instrument's 22.45 is one 0.8 bead there), ~3.3 cm³ each. +0.35 is the instrument's, both materials.

Screw a piece of spring onto each post / into each sleeve until it bottoms on the flange. Report per
piece: on by hand / wrist strength / won't start; holds when pulled hard; comes back off; crests shaved.

**Round 1 result (11-29, PETG-GF, 0.8 nozzle, 0.4 layers):** post +0.10 fit decently, +0.2..0.4 way too
loose; sleeve +0.35 felt good. **Round 2:** `coupons/spring_thread_posts2.step`, six posts with the +0.10
groove moved OUTWARD (the whole post grows): `post_010_up05 .. up30` = +0.05 .. +0.30 on the radius
(+0.1 .. +0.6 on the diameter), left to right. Find where it gets too tight to start by hand.

**Round 2 result (11-29):** `post_010_up30` good ("don't want to go any larger"), sleeve +0.35 good. Now the
instrument's POST_GROOVE_C/_P = (wire + 0.1, +0.30 out) and SLEEVE_GROOVE = (wire + 0.35, 0).
**Round 3:** `coupons/spring_thread_combo.step`, both threads on one part as the collar carries them
(stop flange, lip band, post, outer wall; the Ø10 screw bore; printed +X face down like the collar):
`combo_solid` (no cut-outs) and `combo_collar` (the stack channels, insert pockets, post splits with their
45° edges and the bumps, cut by direct_bench's own code). Print the collar one in PCTG (the collar's material).
**PCTG first (11-29):** `coupons/spring_thread_pctg.step`, print in PCTG. Row 1, posts: the +0.10 groove
moved out 0.20 / 0.25 / 0.30 / 0.35 / 0.40 (`post_010_up20..40`); row 2, sleeves +0.25 / 0.30 / 0.35 /
0.40 / 0.45 (`sleeve_025..045`), smallest at -X in each row. The combo above waits for the PCTG result.
**PCTG post result (11-29):** `post_010_up35`, one step bigger than PETG-GF's up30, now `POST_GROOVE_C`
(wire+0.1, 0.35). PCTG sleeve: `sleeve_030` (second tightest), so the sleeve groove is now per material:
`SLEEVE_GROOVE_C` +0.30 (collar, PCTG), `SLEEVE_GROOVE_P` +0.35 (plug, PETG-GF). `spring_thread_combo.step`
rebuilt with the PCTG collar values; print it in PCTG.

### Drill press v4 (11-30): rods on the bit's line, no bridge
- The rods stand at (0, ±53), either side of the drill, so the bit is on the line between them. The bridge is gone: across that line it would cross the drill's path. The rods stand free from the base's bosses.
- Rod bores are drawn 8.85 and LM8UU bores 15.85 (shaft + 0.85, the measured snug slide for upright holes). The pinch screws then grip. If a bore still binds, use a round file. Do not ream.
- All pinch screw heads face outward, away from the drill, so the key reaches them.
- Up top there are two parts: the clamp (the drill's part) and the sled (the rods' part). The clamp drops into the sled's cradle between its cheeks; one M4 × 10 through the tab into the back wall's insert holds it.
- Assembly: rods into the base bosses and pinch them. Press the bushings into the sled, slide it onto the rods and pinch the housings. Drop the drill into the clamp, set the clamp on the sled, fit the tab screw, then tighten the collar and wall screws.
- Hardware change: the two bridge pinches (2 × M4 × 20 + inserts) are no longer needed.
- (11-30) The bushing housings are open at the top, with a 1.6 mm lead-in at the mouth, and keep only the bottom lip. Before the sled goes on the rods, press both bushings in from the top: the first goes down onto the bottom lip, the second sits flush with the top. Then fit the pinch screws, which hold the upper bushing.

### Drill clamp v3 (11-30): two collars on the head, no handle grip
- The side plates, grip pads, cross wall and its screw are removed. There are two collars on one bore (Ø60.5) and one +X slit:
  - The upper collar is on the silver ring, as tested, and is open on -X for the handle neck.
  - The lower ring is on the clear band 30–38 mm under the body face and is closed all round.
  - Each collar has its own M4 × 20, with an M4 insert used as a nut, through the lug. The flex back and hold-down tab are unchanged.
- Fitting: lower the drill straight down into the clamp, chuck first; no spreading is needed. Then seat the clamp on the sled with the tab screw and tighten both collar screws.
- Hardware change: the wall pinch (1 × M4 × 20 + insert) moves to the lower collar, so the count is unchanged.
- (11-30, later) The lower ring's pinch moved to its -X side, with its own slit (3.2 mm) and lug under the trigger, using an M4 × 20 and an M4 insert as a nut. The +X lug keeps one M4 × 20 for the upper collar. The clamp now starts 6.4 mm below the band, as a skirt that does not touch the drill, so the -X screw head fits.
- (11-30) THE CLAMP–SLED JOINT replaces the hold-down tab and its screw.
  - A fitted slide joint (cadkit fitted_joint, N/N, 0.55 per side) sits on the clamp's +X face, full height. Its neck is 4.8 mm wide and leaves the flex beam at its still middle.
  - The clamp drops straight down into the socket in the sled's back post and lands on the cradle.
  - Keeper: before assembly, heat-set an M4 insert into the tenon's tip. After the clamp is seated, drive an M4 × 10 through the post's +X wall into it. It only stops the clamp lifting out on the return stroke and pulls the joint's flanks tight; it carries no working load.

### Horizontal drill press (11-30): replaces the vertical press
The drill lies along the table, handle up, and feeds sideways along X. `src/drill_press.py` was rewritten from scratch in table coordinates; the vertical sources are in `coupons/drill_press/_superseded/vertical_src/`.
- Printed parts: head, tail, sled, clamp, bar guide ×2 (one per end hole), bar rest ×2, backstop. Two plates: `dp_plate_1.step` and `dp_plate_2.step`.
- Hardware:
  - 2 rods, 8 × 200, and 4 LM8UU bushings.
  - 10 × M4 × 20: 4 block pinches, 4 housing pinches, 2 clamp pinches.
  - 5 × M4 × 10: 2 keepers, 1 stop lock, 2 fixture screws.
  - 1 × M4 × 40 for the depth stop.
  - 18 M4 inserts: 16 heat-set (8 pinch, 2 keeper, 2 stop/lock, 2 in the head sill, 2 in the head posts' outer faces), and 2 used as nuts in the clamp.
- Assembly:
  1. Set the inserts.
  2. Press the two bushings into each sled housing from the rear, then fit the housing pinches.
  3. Stand the head and tail with the sled between them. Slide each rod in from behind the tail, through the sled, into the head's blind socket. Pinch all four rod ends.
  4. Clamp the feet of both blocks to the table.
  5. Tighten the clamp's two pinches on the drill: the main one under the collar, the low one on top of the front ring.
  6. Slide the drill and clamp forward (+X) into the sled until the clamp seats on the sled floor, with the tenon in the keel socket. Fit the two M4 × 10 keepers from the front of the floor.
- Depth stop: the M4 × 40 in the sled's ear lands on the head's -Y post. Set it with the 2.5 key from the front, then lock it with the M4 × 10 from the -Y side.
- Wall bar end holes: bolt the bar guide for that hole to the head's sill with 2 × M4 × 10. Guide 0 is for the low hole, 5.5 mm above the bottom edge; guide 1 is for the high hole. Stand the bar on its bottom edge on the shelf with its marked face on the fence, put the far end on the matching rest, and clamp the bar to the fences. Touch the bit to the end face to set the stop.
- Nut-block bar face holes: bolt the backstop's arms to the head posts' outer faces with 2 × M4 × 10. Lay the bar across on the ledge, against the wall, and clamp bar and wall together from above.
- Checks: `python -m src.drill_press`, `tools/dp_overlaps.py`, `coupons/drill_press/export.py`.

## Drill press, low version (2026-11-30)

Replaces the horizontal press above. The drill's axis is 49.2 mm over the table (was 100).

- **Printed parts:** `dp_base` (one piece: rod posts, rails, well with the cradles' key, shelf, fence), `dp_sled` (carries the clamp's fixed jaw), `dp_jaw` (the loose jaw), `dp_rest`, two beds, four cradles, and three anchor-hole blocks.
- **Hardware:** 2 rods (McMaster 6112K44, 8 x 200), 2 LM8UU, 7 M4 heat-set inserts (5 base, 2 sled) plus 2 M4 inserts slid into the loose jaw as nuts, M4 x 20 x 4 (two housing pinches, two clamp screws), M4 x 10 x 4 (the rod set screws), M4 x 40 x 1 (the depth stop).
- **Inserts:** one down into the top of each of the four posts; one up into the underside of each housing lug on the sled; the depth stop's in the front face of the -Y head post, under the rod.
- **Assembly:**
  1. Press one LM8UU into each sled housing from behind and nip its pinch screw (from the top).
  2. Hold the sled between the posts, slide both rods in from behind the tail, through the bushings, into the head's blind sockets. The rods stick out about 61 mm behind the tail. Tighten the four set screws onto the rods.
  3. Hang the loose jaw on its two M4 x 20 (heads on the fixed jaw's side: one over the drill, one under it), a few turns only.
  4. Slide the drill in from behind, handle up, until the body's lip meets the jaws. Tighten both clamp screws. The lower one is reached from the -Y side, over the flat rail.
- **The jaws bear on the clear band and the silver ring only.** The bore is relieved over the torque ring between them.
- **Calibrate once:** drill a test hole in scrap on the shelf and measure it off the fence. The fixed jaw is drawn 0.5 mm toward the drill to put the bit on centre for a bore that prints 58.9; if yours differs, the bit sits off by half the difference, the same for every hole. Shim the spacers (or reprint the tile) by that much.
- **Setups.** One printed piece places each cut. The base is no wider than the posts (130 mm) and has no clamp pads: clamp across the shelf, or work and shelf together, to the table.
  - *Wall bar end holes:* a BED on the shelf, the slot under it over the shelf's rail, slid back until it stops on the rail's front end; push it toward -Y each time so the slot bears on the same side of the rail. Bar flat on it, an edge against the bed's ridge, its end flush with the bed's front edge (4 mm off the retracted bit); far end on `dp_rest`. `dp_bed_a` (1 notch in its front edge, ridge 6.5): the bar's BOTTOM edge on the ridge, the hole 5.5 off that edge. `dp_bed_b` (2 notches, ridge 4.0): the TOP edge on the ridge, the hole 8.0 off that edge. The bar overhangs the shelf's +Y edge by about 18 mm.
  - *Datum bar tie holes:* a CRADLE on the floor of the well, its slot dropped over the key (the rib on the floor under the bit's line), its back on the shelf's front face. Bar standing on the cradle's ledge, counterbore face toward the drill, back on the shelf's front face, its end against the cradle's tower. `dp_cradle_datum_a` (1 notch in the ledge's far end, ledge 12.1): the bar's +X edge UP, the holes 5.0 off that edge. `dp_cradle_datum_b` (2 notches, ledge 24.49): the +X edge DOWN, the holes 20.71 off it. Tower toward -Y, the hole nearest the bar's -Y end is on the bit; lift the cradle, turn it end for end on the key, and the hole at the other end is. Push the cradle toward its tower each time so the slot bears on the same side of the key.
  - *Floor bar tie holes:* the same with `dp_cradle_floor_a` (3 notches, ledge 16.35; +X edge UP, holes 9.25 off it) and `dp_cradle_floor_b` (4 notches, ledge 20.25; +X edge DOWN, holes 24.95 off it).
  - *Wall bar anchor holes* (four, 157.5 from the +X end): bar standing in the well, back on the shelf's front face, its +X end toward -Y and flush with the far face of the anchor end gauge (92.5; it stands on the table against the base's -Y side, in front of the bar). Bottom edge down on riser A (4 chamfers): 41.7 up for the hole 3.5 off the bottom edge, 19.39 up for the one at 25.81. Then turn the bar bottom edge UP, same end still on the gauge, on riser B (the thin one): 26.74 up for the hole at 70.44, 4.43 up for the one at 48.13.
- **Adjusting a cut:** reprint its one piece. A bed's plate thickness (6.0) is the hole's height in a flat bar and its ridge width the hole's place across the bar; a cradle's ledge height and its tower's distance from the slot (6.5) do the same for a tie bar.
- **Back stop:** fully back, the sled's housings land on the tail posts. That is the position the 4 mm bit gap is measured from.
- **Depth:** feed is 19 mm: 4 mm of approach and a 15 mm cut (a 12.7 tie bar and the bit's point out its back). Pushed right up, the sled's housings land on the head posts: that is the deepest hole. For a shallower one, turn the M4 x 40 in the -Y head post (its head is on the post's front face, reached from the front) further in: each millimetre its tip stands out behind the post is a millimetre less depth (the wall bars' end holes are 10.5 at most). Nothing locks it but its thread.
- (11-30, off the first clamp print) The lug over the drill ends 3 mm further forward (u 78.6, was 81.6), and so does the ring under the handle's neck: the handle's LED stands in front of the neck and the lug was on it. Its screw moved 1.2 forward with it. Reprint the sled and the loose jaw together.
- (11-30, off the first clamp print) The jaws bottomed out on each other before they gripped. The bore is now Ø59.5 (was 60.5) and the slit between the jaws 4.2 (was 3.2). The fixed jaw's offset follows: 0.5 (was 1.0).

## Drill press, chuck version (2026-11-30, replaces the drill clamp)

The Makita is no longer clamped. The hex-shank chuck (McMaster 28055A72) runs in the sled between six 608 skate bearings, and a drill or impact driver on its hex turns and feeds it. The base, rods, shelf, beds, cradles and depth stop are as before (the base is 48 mm shorter; the tail's tie is straight).

- **Hardware added:** 6 x 608 bearing; 3 x M4 x 40 and 3 M4 inserts used as nuts (the roller pins); 1 x M4 x 20 and 1 M4 insert as a nut (the arm's pinch). No heat on these four: they slide into their pockets. The clamp's two M4 x 20 and two nut inserts are gone.
- **Roller nuts:** slide an M4 insert, cold, into the end of each printed barrel that has the wider hole.
- **Rollers:** on each of the three pins on the sled's back, slide two 608s, then a barrel (plain end on the bearing), and run an M4 x 40 in from the plate's front. Snug only: it clamps the inner races.
- **Arm:** slide an M4 insert, cold, into the lower lug's pocket (from the lug's outer face), M4 x 20 through the upper lug. Leave it slack.
- **Chuck:** slide it in from behind, bit end first, until the silver ring's front edge stops on the plate. Turn the arm's screw until the ring has no play and still turns freely. Do not crush it: the slit should stay open.
- **Drilling:** push the driver; the chuck carries the sled forward by its seat on the plate. Pulling back, only the rollers' grip on the knurl brings the sled with it. If the chuck slides back out of the rollers, add a turn on the arm's screw.
- **Bit changes:** hold the silver ring through the gaps between the rollers and turn the black sleeve, or slack the arm and take the chuck out.
- **Unproven:** the ring's seat on the printed bore (steel rubbing plastic whenever the sled is pushed), tilt with rollers only 7 mm apart, the hinge strip's life.
- The pins are drawn Ø8.2 (2026-12-01: 8.0 fitted well but a little tighter was wanted; 8.1 printed still loose. The retractable cable spool's axles are 8.0, and 7.95 was a touch loose there).
- 2026-12-01: the arm bottomed out before the rollers pressed. The slit is now 4.0 (was 2.4) and the arm's roller sits 0.25 nearer the chuck (touching it as drawn), so the chuck is a close slip fit with the pinch screw loose: spread the arm a little by hand if it will not go in.

### Drill press: the keeper and the arm roller's nut (2026-12-01)

- The two FIXED rollers (the lower pair) share one thin plate, `dp_keeper`, in place of their two nut barrels. Its face sits 0.6 mm behind the chuck's silver ring, so the chuck cannot be pulled out past it; the hex shank passes through its hole. The arm's roller (the top one) keeps its own barrel, `dp_roller_nut`, because the arm moves.
- Slide an M4 insert into each rear pocket, knurled end first, no heat: two in the plate, one in the barrel. The pockets are only as deep as the knurl (3.3 for its 3.0), so the insert's plain end stands 1.4 mm out. That is as designed.
- Fit the chuck, then the plate and the barrel, then the three M4 x 40 from the sled's front. The two screws through the plate come out about 6 mm behind it.
- **Check:** with everything tight the chuck must turn freely by hand and must not pull back more than about 0.6 mm.
- M4 clearance holes printed upright are drawn 4.7 (they were 4.4 and the screws had to be threaded through).
- Not yet printed: the ring rubbing the plate while a bit is withdrawn, and the plate held by two screws only, are unproven.

### Drill press: the sled prints with its arm open (2026-12-01)

- The sled is designed CLAMPED: with the arm's pinch tight on the chuck the hole round the chuck is round and the slit's two faces are parallel, 2.4 mm apart. As it comes off the printer the arm is swung 1.2 degrees open, so the hole looks slightly out of round and the slit is a taper (about 3.0 at the hole, 3.5 at the rim). That is as designed.
- The slit does NOT close when clamped. If its faces meet before the chuck is held, the rollers are not pressing: say so, do not shim.
- The guide bushings' bores are now drawn to print at 15.0, line to line on the bushing. Push each bushing in from behind with its pinch screw slack (the slit lets the housing open), then tighten. **Check:** a tightened bushing must not slide by hand.
- Each housing's pinch screw now sits 12.45 from the rod's centre (it was 17.8).

### Drill press: the rear clamp replaces the keeper and the top roller's nut (2026-12-01)

Supersedes "the keeper and the arm roller's nut" above.

- Each roller pin is now in two halves that do not touch: the sled's pin carries the FRONT bearing, and a second plate behind the chuck's silver ring, `dp_rear_clamp`, carries the REAR bearing on its own pin. The rear plate has its own arm and its own M4 x 20 pinch, like the sled's.
- Slide an M4 insert into each of the three pockets in the rear plate's back face, knurled end first, no heat. The plain end stands out; that is as designed.
- Order of assembly: chuck into the sled; three bearings on the sled's pins; three bearings on the rear plate's pins; offer the rear plate up and start the three M4 x 40 from the sled's front, LEFT SLACK.
- Tighten the sled's pinch until its three bearings bear on the ring. Tighten the rear plate's pinch until its three bear. Only then tighten the three M4 x 40: they lock the rear plate where it centred itself. The screw holes through the sled's pins are oversize (5.2) so the rear plate can find its place.
- **Check:** all six bearings turn when the chuck is turned by hand; the chuck does not pull back more than about 0.6 mm.
- Not yet printed. Unproven: that the three M4 x 40 hold the rear plate's position by friction alone under drilling.

### Drill press: a TPU band under the rollers (2026-12-01)

- The roller pins now stand 0.8 mm further out, for one bead of TPU between the rollers and the chuck's silver ring (steel on the knurled steel ring was loud).
- EITHER `dp_band` (one): print in TPU, standing on an end, one wall, spiral (vase) mode. It is 43.8 inside; stretch it over the 45 mm ring and centre it under the six rollers, clear of both plates.
- OR `dp_tyre` (six): the same, 21.4 inside, one stretched over each bearing. Not both: the plates leave room for 0.8 mm only.
- Without either, the rollers cannot reach the ring.
- Not yet printed. Unproven: the TPU warming or walking at drill speed.

### Drill press: the clamps are drawn fully closed (2026-12-01)

Supersedes "the sled prints with its arm open" above where they differ. Applies to the sled and to the rear clamp, from the next print on.

- Each plate is designed with its pinch screw run RIGHT HOME: the slit's two faces flat on each other, the hole round. Tighten each pinch until its slit is shut. (The pair printed before this had a 2.4 mm slit that was meant to stay open; the user ran those shut and that is the hold this version is drawn to.)
- As they come off the printer the arms are swung about 3.5 degrees open: the slit is a taper, about 3.7 mm at the screw, and the holes look out of round. That is as designed.
- With the slit shut the arm's roller is 1.1 mm inside where it would just touch the TPU band. The band, the pins and the hinge take that up; the chuck turns with noticeable drag.
- **Check:** after the first few holes, feel the TPU band. If it is warm or has crept along the ring, say so: the 1.1 is one constant (ARM_SQUEEZE).

### Drill press: rod seats 8.30, the press plate, the pins' holes (2026-12-01)

- The guide rods' seats in the base's posts are drawn 8.30 (cadkit `shaft_hole`, from the `coupons/shaft_fit` coupon: the second tightest of 8.25 / 8.30 / 8.35 / 8.40 fitted best). The rods push in by hand with no play. They were 8.45.
- Plates: `dp_press_1.step` is the base ALONE; `dp_clamp_1.step` is the sled and the rear clamp. (All three miss one plate by about 1 mm, so the base is not shared.) The TPU band and tyres print on their own.
- The screw holes through the sled's three roller pins are 5.0 (were 5.2): the pin's wall is then two whole beads (1.6). The rear clamp still floats +-0.5 on its screws before they are tightened.
### Brain board: ribbon stripes to way 1, and the pickup plug (2026-11-30)

The brain board's three ribbon headers are plain 1.27 mm pin headers. None has a shroud or a
key, so an IDC plug fits either way round. The cable's stripe is the only guide.

- **Stripe to way 1, at both ends, on all three ribbons.** Each header has a "1" printed beside
  way 1 on the component side. The full pinout is printed on the back of the board.
  - **J4 -> optical board J4**, 20-way. Way order: `OPT_RIBBON` in `elec/harness.py`.
  - **J205 -> UI board**, 16-way. Way order: `UI_RIBBON`.
  - **J240 -> connector board J1**, 30-way. Way order: `CONN_RIBBON`.
- **J4 must not be turned.** A turned plug puts the ribbon's 5 V on the optical board's ground
  and I2C clock wires. The brain board survives that; the optical board's converters do not.
  Check the stripe at both ends of J4 before the first power-up.
- **J240 survives a turned plug** (every rail lands on its own rail), but nothing works until
  it is put right.
- Plug all three with the power off, and plug the optical board before the first power-up.
- **Pickup (J8)** is a 2-way pluggable screw terminal: unplug it, wire the pickup on the bench,
  plug it back.
  - Pin 1 is AGND, the coil's return. Pin 2 is PICKUP_HOT.
  - The words are printed under the pins on the back, and a "1" marks pin 1 on the front.
  - The screws are M2 slotted (2.0 mm blade), the same as the motor terminals.

## Brain board: slides in from the +X end, no screws (2026-11-30)

The brain board has no mounting screw. It is held by the body and by the +X endplate.

- **Before the board:** the four anchor screws on the -Y wall go in first. They stay reachable
  afterwards (the board's holder is scalloped round their heads), but it is easier with the
  board out.
- **To fit:** take the +X endplate off. Stand the board on its bottom edge in the groove in the
  body floor, beside the -Y wall, parts facing +Y (toward the motors), jack and USB-C end
  toward you. Push it along the groove (-X) until it stops. The last 2 mm of the far end goes
  into a slot between the wall and a post; the stop is the fin behind that slot.
- Plug the ribbons and the pickup lead, then slide the endplate back on over the board's
  near end and screw the endplate down. The endplate's pocket holds that end in every
  direction and keeps the board against the stop.
- **Check:** with the endplate on, the board must not move along X by more than about half a
  millimetre and must not rattle sideways at the far end. The far end may lift about 1 mm
  before the deck panel's rib stops it; that is by design.
- **To remove:** J5's panel nut off first (it clamps the endplate's boss to the jack: see the fit steps above), then the four M3 endplate screws and the endplate, unplug, and pull the board straight out +X. No screw holds the board itself.
- The first board to go in should be pushed home by hand before anything is plugged: if it
  binds in the last 2 mm, the slot printed tight -- say so before forcing it.

## Connector board R1: two hooks and one screw (2026-12-01)

- The board lies flat on the body floor at the nut end, parts up, motor plugs facing -Y. It
  sits on five posts: the screw boss near its +X edge and four plain posts under its middle.
- Fit the M4 insert into the boss first (heat-set, from above).
- Tilt the board, -X edge down, and push that edge under the two hooks on the floor. Then
  lower the +X end onto the boss and fit one M4 x 6 button screw with an M4 washer through the board's hole
  (the generator's `mount_screw`; an M4 x 10 bottoms in the insert).
- **Check:** the -X edge must not lift more than about 0.3 mm under the hooks, and the board
  must not rock on the posts. If the edge will not go under a hook, say so before trimming.
- Plug the motor leads after the board is screwed down. The front row's headers stand 1.9 mm
  past the board's -Y edge; that is as designed.
- **To remove:** unplug, take the screw out, lift the +X end and draw the board out +X.
- Not yet printed: the hooks' 0.3 mm gap and the post heights are unproven on a real board.

### Motor plugs: which wire goes where (2026-12-01)

- Each motor plug is named on the board beside it: `STR1` .. `STR10` = string 1 .. string 10. The
  key in the board's corner gives the order for all ten, counted from the end marked `1`:
  **1 A+, 2 A-, 3 B+, 4 B-**.
- A+, A-, B+, B- are the motor maker's own names for its four leads. For the official motor
  (Leadshine 42CM06) the maker's sheet gives **A+ black, A- green, B+ red, B- blue**. NOT YET
  CHECKED ON A MOTOR IN HAND: meter one before wiring ten -- black to green must read about
  1 ohm, black to red open.
- Wire all ten the same way and every string turns the same way for the same command. One coil's
  two wires swapped (or the two coils swapped) only reverses that motor; nothing is damaged, and
  the string's direction setting in firmware puts it right. A coil split across the pairs (one
  wire on 2, one on 3) does not run: the motor buzzes.

## Optical board R2: the ribbon header moved to the +Y end, and it is not keyed (2026-12-02)

Replaces the header position in "Optical ribbon: plug it under the board" above; the three steps
there still hold.

- J4 is on the board's underside at its **+Y end** now (centre x -26.46, y +54.0 in the instrument),
  way 1 toward -Y. The red stripe is way 1.
- **The header has no shroud and no key: the socket goes on either way round.** Turned round it
  puts the brain's 5 V on this board's ground, and the optical board is not built to survive that.
  Check the stripe against the `1` mark on BOTH boards before pressing the socket on, and fit the
  ribbon with the instrument unpowered. The brain only switches the optical board's 5 V on when its
  firmware asks, so a first power-up with a turned ribbon shows as OPT_FAULT_N, not smoke -- but
  do not rely on it.

### Endplate: the axle seats are 8.30 (2026-12-01)

- The endplate's bores for the 8 mm bridge and bend axles are drawn 8.30 (they were 8.40, which was a touch loose on the wood bench). A printed coupon with holes at 8.25 / 8.30 / 8.35 / 8.40 picked 8.30 for an 8 mm ground rod.
- Expect the axle to push in by hand with no rattle. If it will not go in by hand, say so: do not ream the plastic.
- Nothing else moved: the endplate's top and the string lanes are where they were.

## Body: three sections, printed along X (2026-12-02)

- The body prints in **three equal sections**, `body_0`, `body_1`, `body_2`, from -X to +X. Each one prints **-X face down on the bed**, building toward +X, so every seam is a bed face against a top face.
- Section lengths: 210.4 mm each, a whole number of 0.4 layers. The body's -X face sits 0.15 short of the nut endplate's joint so that the total lands on the layer grid; the endplate screws pull it closed. With its keys, a section stands up to 216.4 on the bed. The footprint is 116 x 178, so two fit side by side on one X2D plate (232 across X), and the third goes on another plate.
- **Assembly:** each seam has two square keys, one in each wall under the bar channel. Push the keys on one section's +X face into the sockets of the next section. The steel wall bars run through all three sections, and the endplate screws pull the stack tight.
- **Anchor screws, depth guides:** under each screw head there is a bump that ramps 45 deg up off the wall from just past the tray's end fold. Drive each screw until its head stops on the bump. The head only catches the bump with its +X edge (1.2 mm), so stop when it touches, and don't crank it down. The fold bears on the bare shank -X of the bump, as before. The reference rib still places the tray and stops it falling back -X before the drivetrain is in.
- **Antenna tab:** it is now square-topped with a cheek on each side. The cheeks lean down to the floor on the tab's -X side, 8 mm off the antenna axis. Tighten the nut with an 8 mm nut driver along the axis before the dipole goes on. An open-end wrench will not fit between the cheeks.
- **Walls: 10.25 mm** (the channel for the thickest Metals Depot bar, 6.35 + 0.30, plus 0.2 clearance a side, and two beads of skin each side), down from 10.4. If a 1.6 skin does not print true over a section's height, go to three beads (11.85).
- **Deck joint:** the groove down each wall top is now nozzle-made (the body prints along X), so it is cadkit's minimum for that pair: 5.4 wide and 9.1 deep at 0.30 clearance, with 2.4 lips. The panels' tongues are narrower to match. The clearance is extrapolated from a 12 mm coupon: print a deck-joint coupon first.
- **Bars lower:** the bars now sit two beads under that groove, about 2 mm lower than before. Their holes moved with them (see Wall bars).

### Wall bars: hot-rolled bar bought cut to length, drilled with jigs (2026-11-24, confirmed 2026-12-02)
- **Buy:** Metals Depot F214312, 1/4" x 3-1/2" hot-rolled A-36, **cut to 25-1/4"** (641.35,
  `direct_bench.bar_order_l`; their cut is +-1/16"). Two a instrument. Replaces the JLCCNC
  laser-cut 6 mm bars (JLCCNC publishes no thickness tolerance for its sheet).
- **Mill tolerances are designed in:** each channel fits the thickest bar (+0.30) and the widest
  (+1/16"). The bar sits on its channel's floor; any extra width rises into the channel.
- **The two datums:** mark each bar's **+X END** and **BOTTOM EDGE** before drilling, and fit
  it that way round. Every hole is measured from those two.
- **Length tolerance goes to the nut end:** the anchor screws hold the bar along X, and their
  holes are measured from the +X end. So the +X end always stops 1.0 short of the +X endplate's
  back wall. The nut end stops 2.5 to 5.6 short of the nut endplate's, depending on the cut, and
  sits 3.4 to 6.6 into its pocket. Don't file the bars to length.
- **Anchor holes:** use the drill plate `tools/wall_bar_drill_plate.step` (PETG-GF, printed face
  down).
  1. Lay the bar flat on the drill press table.
  2. Push the plate onto the bar's face, its stop on the +X end and its lip under the bottom edge,
     and clamp it.
  3. Drill the four holes 3.3 through, oil, slow.
  4. Tap them M4.
- **End holes:** use the end cap `tools/wall_bar_drill_cap.step` (printed standing on its back).
  1. Slide it over a bar end, the grooved wall held to the bar's face.
  2. Drill the two holes 2.5 to the depth in `direct_bench._wall_bar` (11.5 at the nut end).
  3. Tap them M3.
  4. Repeat at the other end.
  - The nut end's screws are M3 x 20, which reach 6.4 into the shortest bar and 9.5 into the
    longest.
- **Finish:** wire-wheel off the mill scale and spray cold-galvanizing paint before fitting.
- **Tools:** a 3.3 and a 2.5 cobalt bit, M4 and M3 hand taps, cutting oil.
- **Hole heights** (2026-12-02, the bars now sit lower, under the deck groove): the anchor holes
  are 3.5, 26.5, 49.49 and 72.49 off the bottom edge, 157.5 from the +X end; the end holes 5.5
  and 80.9 off the bottom edge. The drill press's anchor-hole risers were cut for the old
  heights (3.5, 25.81, 48.13, 70.44): use the drill plate, or reprint the risers.

### Nut datum and floor: stock 304 flat, cut to length (2026-11-24, ordered; confirmed 2026-12-02)
- **Buy:** Metals Depot F512112, 1/2" x 1-1/2" 304 stainless flat, **cut to 3-1/2"**, two per
  instrument (one datum, one floor). The model uses the bar exactly as bought: 12.7 x 38.1.
  Was a JLCCNC-machined 12 x 32 datum and a 14 x ~37 floor.
- **Datum:** the +X face stays on the fret-0 bar clearance, so the extra 6 mm sticks out -X,
  over the strings. Grind the underside and the +X lower edge's R1.5 as before.
- **Floor:** the -X face sits on the printed wall, as before.
- **Holes only, no sawing:** drill the tie-screw clearance holes and counterbores in 304 with a
  cobalt bit, cutting fluid and a slow speed. Don't file either bar to length.
- **Checks** (`src/test/nut_flex_study.py`), all OK:
  - The datum's bar force to level at fret 1 is 0.98 N (was 1.39).
  - Stresses: datum 110 MPa, floor 115 MPa.
  - The weakest clamp after 4 passes is 526 N (slip is 447).
  - Tie threads go 9.7 and 11.1 into the standoff.
- **Antenna moved 0.4 mm +Y** (base at y -73.6, was -74.0): the thicker, lower Metals Depot bar came within 14.8 mm of the dipole (the gate needs 15). It now sits about 15.2 from both the -Y wall bar and motor 8.
- **All three sections print the same way again** (2026-12-02): `body_0`, `body_1` and `body_2` each print **-X face down**, building toward +X. (The middle section was briefly flipped; that is undone and the antenna is back at its old spot, x -238.0, still 15.2 mm from the nearest metal.)
- **Seam keys at both seams:** two square pegs on each section's +X face go into sockets in the next section's -X face. Seat the pegs fully before tightening the endplates; they keep the sections lined up if the endplates come off.
- **Antenna tab:** its -X face is a bridge between the two cheeks, so the hole there is not round for the first two layers. The first layer has a slot right across between the cheeks, and the second a square 6.5 mm on a side; the D-hole starts behind them. This is expected: the nut bears on the edges of the slot and the square, and the D still keys the thread. Tighten the nut with an 8 mm nut driver along the axis before the dipole goes on. **Unverified:** print `src/test/test_antenna_dhole.step` (`python3.12 -m src.test.antenna_dhole --export`, -X face down) to check the bridge holds and the thread passes.
- **Connector board posts and boss:** each is now round with a 45 degree ramp down to the floor on its -X side. Built along X, the old teardrop-in-plan posts started as a 4.9 mm edge with nothing under it. The ramps are under the board, below the boss top, and do not change where the board sits.
- **print_check:** a narrow ceiling (one bead or under) now counts as a ledge only if a wall runs down from it along at least half its length, or it is a bridge held at two separate places. Otherwise it is reported as UNANCHORED. The old checker called the posts' tips ledges.

### Optical R2: the board's -X strip and the endplate shelf (2026-12-02)
- **The optical panel now reaches -X under the board's -X strip** (x -42 to -32, over the pickup piece). A thin plate the board's whole length runs out from the panel 0.3 mm above the pickup piece's top. It passes 0.4 mm under every part on the board's underside there.
- **Five posts rise from that plate to the board's underside** where its -X edge is bare: y -46.7, -28.5, 11.75, 28.7 (4 mm wide) and 63.35 (1.9 mm wide). Each has a 1.3 mm flat pad under the board's edge and a 45 degree ramp on its +X side. Pick strikes on the -X edge now land on these posts instead of on a free edge 113 mm long.
- **The pickup piece still slides through all three slot positions** with nothing touching the plate (0.0 mm3 swept, checked in 1 mm steps). Nothing on the piece stands above the deck top under the strip. The +X jack's key hole is outside the board's -X edge and stays open.
- **Unverified: install order.** The plate overhangs the pickup piece's +X end when the piece is in slot 0. Sliding the piece along X under it is clear. If the piece is ever lowered straight down into slot 0, put it in before the optical panel.
- **The endplate shelf is real now:** the 1.6 mm shelf over the board's +X strip is part of the bridge endplate (`direct_bench._endplate`, shape from `optical_comb.shelf()`). It runs from the joint face to the comb's rim, its top level with the endplate's top. Over the +Y regulators it is 1.0 thick (one bead) and clears the parts by 0.30. The separate `optical_shelf` stand-in is gone.
- **print_check:** slivers narrower than 0.1 mm are no longer reported as UNANCHORED.

### Optical R2: the narrow board's pocket, posts and endplate seat (2026-12-02)
Replaces the -X plate, its five posts and the endplate shelf above: the board is narrower now (bronner),
x -33.76 to -17.50 (`deck_v2_region.OPT_R2_X`: 1.6 mm -X over the pickup piece, 3.25 mm +X over the
bridge endplate). Everything below is read off `elec/geom/optical_board.geom.json` and `OPT_R2_X`, so a
change to the board's layout or its -X edge redraws it.
- **The pocket under the board's underside parts** is open to the optical panel's -X edge, as before. When the parts reach within 1.5 mm of the panel's +X edge, the pocket runs through that edge too, and the board's +X end rests on the endplate instead of the plinth.
- **The endplate seat:** from the endplate's joint face to 0.3 mm past the board's +X edge, across the board's length, the endplate is cut down to the board's underside (it gives up its comb bridges there). Any underside part that reaches past the joint face gets the pocket carried on into the endplate. The build stops if the board rests on less than 1.5 mm of seat.
- **Posts at the panel's -X edge** go wherever the board's underside leaves a gap at least 1.6 mm wide in Y for a post and its ramp (a part over the ramp only counts where it stands lower than the ramp there; on the finished narrow board that is ten posts, one between each pair of strings) (up to 4 mm wide, clear of the J4 slot): a 1.3 mm flat pad under the board, 1.6 mm in from its -X edge, with a 45 degree ramp on its +X side. There may be none if the parts leave no gap.
- **No more endplate shelf:** the comb's lid covers the board's +X strip (bronner).
- **Install order:** with the -X plate gone, the pickup piece can go in or out with the optical panel in place.

### Pickup tray sits +X in its piece, 1.6 end walls (2026-12-03)
- **The pickup now sits 9.02 toward +X inside the pickup piece.** Its end walls are 1.6 thick (no light flange; the body is not lit). The tray fills the opening with 0.75 of air each side in X. The +X jack is 21.68 off the pickup centre on the +Y side, and its key hole is 2.9 clear of the optical board's -X edge.
- **Sliding the tray in from +Y:** keep it about one bead (0.8) lower than its resting height while it passes under the +Y tenon, because the -Y retention boss is 0.22 too tall to pass level. Lift it to resting height before its X edges reach the rails, then push home. The rails stop it lowering below its lowest setting, as before.
- **The pickup piece is trimmed to the pickup** (62.80 wide, was 73.34): the 1.6 end wall +X of the opening, and -X of it the -X jack's head pocket and a 1.6 wall. The boss relief under that jack opens out the -X face. The rest of the region is 4 small filler panels, each 11.76 wide. Move fillers from -X of the piece to +X of it to move the pickup -X in 11.81 steps. At each step the pickup's own ±6 slide on its plate covers the gap, so its +X edge can sit anywhere 26.6 to 85.8 mm from the string's termination.

### Pickup: both +Y jacks off the opening's +Y edge, piece 55.30 (2026-12-03)
- **The -X jack mirrors the +X one**, off the opening's +Y edge at 21.68 -X of the pickup centre. The piece is now only the opening plus a 1.6 end wall each side: 55.30 wide.
- **The -Y jack is 5.6 +X of centre (was 11.2), and the -Y retention grub is 5.6 -X of centre (was centred).** With both +Y jacks pulled in, a jack at 11.2 let a pickup slid fully -X tip the plate: its weight fell 0.41 outside the three jacks. Now it is at least 2.26 inside at any slide, and the grub meets the pickup at least 7.7 in from its edge.
- **The region is now the piece plus 5 small panels, each 10.90 wide, giving 6 positions.** The pickup's +X edge can sit anywhere from 26.6 to 93.3 mm from the string's termination.

### Fret panels end on fret 24 (2026-12-03)
- **The deck's fret panels now end exactly on fret 24's +X edge** (x -152.55), 10.3 further -X than before. Fret 24 is the twin of fret 0. Its window is the band at the panel's edge, its LED row stands 0.2 inside the LED board's +X end, and the board ends 0.5 short of the panel's face. There is no stop wall past the board any more, because it would stand under the window; the board is held by its screws. Fret 24's LED row is 2.55 -X of its fret line. Fret 23's row is stepped 1.11 -X so that a 1.6 cell wall still fits between them.
- **The UI station moved 7.2 -X with the edge:** the knob body is 1.6 + 1.0 short of the panels' end.
- **The pickup region is now the piece plus 6 small panels, each 10.78 wide, giving 7 positions.** The pickup's +X edge can sit anywhere from 26.6 to 103.6 mm from the string's termination.
- **Done 2026-12-03 (rows only):** the routed fret_led_mid board now ends at -153.05 with fret 24's row at -156.30 and fret 23's at -164.00. It is still the 70.4 wide board with an ear; see the section below before fitting it.
- **The LED board's +X stop (corrected 2026-12-03; the cradle is screwless, it was never held by screws):** two corner tabs hang off the rails' inner faces at the panels' +X end. They sit in 2.0 x 2.0 notches in the board's +X corners, outboard of the LEDs, and their tops ramp 45 degrees up to the rail just over the board. Slide the board in from -X until its corners meet the tabs (0.5 of play).

### Fret light mid board: rerouted to the deck's rows, and it does not fit the new rails yet (2026-12-03)
- **The mid board now ends at x -153.05** (207.45 long, was 210.80), with fret 24's LED row at -156.30 and fret 23's at -164.00, as the deck draws them. Its generator reads those from `src/deck_v2`, so the two move together.
- **Do not fit this board to the new deck as it is.** The board is 70.4 wide with an ear off its +Y edge at the +X end (x -162.65 to -153.05, out to y +48.8) carrying the far M4 at (-157.85, +44.0). The new deck's rails have their inner faces at y +-40.3, so the ear and that screw would stand in the +Y rail. The deck draws an 80.0 wide stand-in instead of the real board.
- **Fret 0 has no LEDs on any board.** The deck lights a row at x -608.9; the keyhead board ends at -607.5.
- **Next:** both boards are respun to the screwless cradle: 80.0 wide (y +-40.0), no ear and no M4s, a 2.0 x 2.0 notch in each +X corner for the stop tabs, the first board starting at the nut block face (x -612.15) with fret 0's row, and the supply parts off the top face at that end. The quality items newer than these boards are closed in the same pass.

### Optical board R2: pins, lid tab and one screw (2026-12-03, with bronner, quality A35)
- **The board locates on two printed pins on the optical plinth.** The +Y pin goes through the round 3.00 hole at (-25.63, +67.25) and sets X and Y. The -Y pin goes through the 3.00 x 4.0 slot at (-25.63, -51.75) and sets rotation. The pins are 2.80, so there is 0.10 a side nominal. They are printed, so check that the board drops over them without forcing; shave a pin if it is tight. The plinth now runs out under both of the board's grown ends (y -54.5 / +70.0).
- **The comb lid clamps the board.** Hook its +Y tab under the plinth's lip at the +Y end. Swing the -Y end down onto the board, then fit one M3 x 10 socket through the lid's -Y ear into the heat-set insert in the plinth's boss (axis -25.63, -58.75). Nothing screws through the board.
- To remove it: undo the one screw, lift the -Y end, and slide the lid -Y off the lip.

## Lever sensor boards from 2026-12-03 on: screw plugs, no switch to set

This replaces the PH leads and the TERM switch in the lever sections above (KL-6, PB-0 and the
2026-11-03 notes) for the respun board (67.0 x 16.9, parts on one face).

- **Mounting.** The board lies bare-back on the lever housing's +Y face, terminals up, and
  slides in from the housing's -X end under the clips until it meets the +X stop. The end cap
  goes on after it and its tab closes the board in. No screw through the board.
- **Wiring.** Each board has two 4-way plug-in screw terminals: **IN** (J1, the -X one) from the
  connector board or the board before it, **OUT** (J2) to the next board. The four ways are
  printed in front of each header: 5V, GND, H, L. A hop is four wires, way n to way n. Wire the
  plug in your hand (M1.6 slotted screws, 26-20 AWG), then push it into its header; the leads
  leave the plugs downward.
- **IN and OUT are not interchangeable**: each board switches the 5 V of the next one.
- **Do not put a lever plug in a motor header or a motor plug in a lever header.** They are the
  same 4-way plug. The connector board names its ports in silk; check the name before the plug
  goes in. (Open for review: a different way count would make this impossible.)
- **No terminator switch.** The last board of each arm is terminated by firmware: the Pi learns
  the chain order as the boards power up one after another and tells the last one. Nothing to
  set on the bench, and nothing to forget.

## Fret LED board v2 (2026-12-03): one board, slid in, no screws

This replaces the two-board fret light (keyhead + mid, a seam of spring pins, two M4s each) in
the sections above. One board, 459.1 x 80, lights frets 0 to 24.

- **Before the nut endplate goes on**, slide the board into the deck from the nut end, LEDs up,
  notched corners first, on the two rails' lips until the notches meet the deck's two corner
  tabs at the bridge end. Nothing on top stands over 1.6 mm, so it passes under the comb walls.
- **The supply is on the underside**, between fret 0 and fret 1: the harness socket J1 (mouth
  toward -Y), the fuse, the regulator and its inductor, and three bare test pads (+24V, +14V5,
  GND). Nothing there reaches past the lips.
- **Plug J1 from below**, with the board in the deck: the 4-way lead from the connector board's
  FRET LED plug (J4) rises to it. Push the housing in toward +Y until it latches.
- **Fit the nut endplate.** Its face closes the end the board slid in from; that is what holds
  the board along its length. There is no screw to fit and none to forget.
- To take it out: nut endplate off, unplug J1, slide the board out toward the nut.

### Fret LED board: the routed one in the deck (2026-12-03)
- **The deck now draws bronner's routed fret_led board** (459.1 x 80, one piece) in place of the slab. It clears all three panels where it sits, and nothing touches it anywhere along its slide in from -X (checked every 10 mm). Its supply bay hangs under the -X end, x -605..-591, down to z -12.95. Nothing is under it there.
- **Install:** with the keyhead (nut endplate) off, slide the board in from -X, +X end first, LEDs up, along the lips, until its corner notches meet the stop tabs. Plug the connector board's FRET LED lead into J1 from -Y before the keyhead goes back on. The keyhead's face then closes the -X end.
- **Its leading (+X) bottom edge wants a 0.5 x 45 degree chamfer** to ride over a lip step between panels: a fab edge-bevel note, or file it by hand.

## Grip threads and leadscrew model built by the shared helix helper (2026-12-03)

Nothing changes at assembly. The collars' and plugs' spring grooves, and the drawn leadscrew, are now built by `cadkit.threads.helical_body` instead of a groove cut from the wall one turn at a time.

- The groove is the true round arc now (it was 32 flats). Each part's volume moved by under 0.6 mm3, so already-printed collars and plugs are the same parts.
- The thread fits (groove diameters and clearances) are unchanged.
- All ten collars and ten plugs build in about 70 s where they took about 20 minutes.

## Optical comb: the screw moves to the +Y end (2026-12-04)

Owner: the screw that holds the comb goes to the +Y side, so the -Y side stays clear for the picking hand.

- The lid now hooks at -Y (a flat tab, 1.2 thick, under a printed lip on the plinth) and screws at +Y (one M3 x 10 into a heat-set insert in a boss, world (-25.63, 72.25)). Fit it: hook the -Y tab, swing the +Y end down, one screw.
- The -Y lip reaches 4.2 past the board's end (the old boss reached 13.4) and tops out 3.0 over the board, under the lid's own top.
- The board ends 2.0 earlier at +Y (world y 68.0) and its round locating hole is at world y 65.25 (bronner, agreed 12-04; in `elec/geom/optical_board.geom.json` since 86a083a4).
- Checked on that board: no overlap between lid, deck piece and board; the insert keeps 1.6 of plastic on both sides.

## Spring gauge: relieved ends, use it mouth down (2026-12-04)

Found on the wood bench: with the screw tip set on the first gauge, the keyplate stopped about 10 mm from the endplate; it should reach 16.5.

- **Cause:** the collar's grip wall has two bumps at its sides (the stack screws' channels), outside the gauge's bore. The gauge could not pass them and stopped on their ends, 9.6 mm short of the collar's stop flange.
- **Fix:** over the last 10.6 mm at each end the gauge keeps only its crown (about 120 degrees of arc), which passes between the bumps and bears on the flange. Both ends are alike, so it cannot go on backwards.
- **Use:** saddle it on the spring from above, mouth down, so the crown sits between the bumps. Both grip walls disappear inside it and each end touches a flange: flange face to flange face is 110.1 mm. The keyplate then stops 16.5 mm from the endplate (15.5 after the half-turn back-off).
- **A gauge of the first kind** can be kept: saw it to 100.5 mm. Resting on the bumps' ends it then sets the same position.
- **Checked:** `python3.12 -m src.spring_gauge` reports 0 mm3 of the placed gauge inside string 6's collar and plug (the first gauge: 189 mm3).

### Nut end: datum and floor come machined and drilled (2026-12-07)
- **Changed:** the datum bar and the floor block are ordered from JLCCNC, CNC-machined in 304 with every hole and counterbore in them (38.1 x 88.93 x 12.7 each). Nothing on them is drilled by us.
- **Why:** the Metals Depot hot-rolled 304 flat arrived with its wide faces crowned, about 1 mm low over the outer 6 mm each side. The edge tie holes and the clamp faces are there.
- **What falls away:** the datum / floor drilling setup on the drill press and the two stencils (`dp_stencil_datum`, `dp_stencil_floor`). The wall bars are still drilled as before.
- **Still by hand:** check the datum's R1.5 edge on arrival; file it if it came sharp.
- **The two bench bars** already bought are crowned: use them for the bench only where the middle 25 mm of the face does the work.

## Wood bench: the nut clamp housing (2026-12-08)

Owner: a housing that puts the drilled datum and floor bars on the wood bench, as low as it goes, with the instrument's own geometry, for one string.

- **What it is:** `wb_nut_housing` (`src/wood_bench.py`) is the instrument's nut endplate cut down to the block that holds the steel, cavity for cavity (`python3.12 -m src.wood_bench --nut-check` compares the two: 0 mm3 apart). It replaces the plate holder (`wb_keyhead`) and the guitar tuner.
- **Height:** the string stays 63.6 mm over the wood, level with the bridge bearing already printed. The steel reaches 56.2 mm under the string, so the block stands on 7.4 mm of solid plastic. The +X endplate cannot come lower, so neither can this.
- **Steel in it:** datum, floor, head plate, four standoffs and their eight M4 button screws; for string 6 one the insert, one shoe, one M3 with its square nut and six disc springs. All ten slots are there, so another string can be tried.
- **Order of assembly:** all the steel goes into the housing ON THE TABLE first: the four bottom M4s go in from underneath, through holes in the base. Then the housing is screwed to the plank.
- **On the plank:** six wood screws in one flange on the +X side (toward the bridge). The block is 92.5 mm wide, the bars' own length, so it overhangs a 90 mm plank by 4.6 mm on +Y; no screw is there. Crown to bridge axle is the bench's scale span, as before.
- **Prints** -X face down (builds -X -> +X), 110 tall, about 194 cm3.
- **Coupons first** (queued in `step_files/`, same clearances as the housing, nothing stepped):
  - `petg-gf-wb-nut-coupon-frame`: the first 6 mm of the -X face, full width. Pass the floor bar and the head plate through its window: checks their length and the window's height.
  - `petg-gf-wb-nut-coupon-end`: the +Y end with strings 1 and 2's slots and one pair of standoffs, open on its cut side. The floor bar's end and the head plate's end go in from the open side. Checks the crowned bar in its pocket, the drilled holes on the standoff pockets, a standoff in its pocket, a the insert and shoe in a slot, the square nut, the screw and discs through the head plate. The datum sits on the two standoffs, so a string can be clamped in it.
- **Later the same day (owner's calls):**
  - The bench housing keeps a 1.6 mm wall at each end of the floor bar (a trim to the standoffs was tried and undone the same day): 93.5 mm wide, 5.1 mm over a 90 mm plank on +Y.
  - Instrument and bench: past the floor bar's end each slot is closed up to 0.2 mm under the insert, and below the inserts the +X face stands 2.7 mm back.
  - Instrument and bench: the floor bar's pocket is 0.7 mm a side longer than the bar (was 0.2); the head plate keeps 0.2.
  - **Order:** floor bar in, then each shoe WITH ITS NUT from -X through the window (slight tilt), then the head plate, screws and discs; inserts from the top.
  - **Discs:** two groups of three, back to back, under each screw head. Without them the screw bottoms 1.8 mm early and the clamp sits 0.45 mm low.
  - Steel: the shoe's slot runs 3.0 mm past the screw's tip at the thinnest string (was 0.5). The ten shoes on hand have 0.5.

## Nut end: the datum's rounded top, the standoffs moved (2026-12-08)

Owner: 3 mm on the datum's top edges so it is comfortable under the hand, and the screws moved so each counterbore is whole.

- **Instrument (the JLCCNC bars):** the datum's four top edges are rounded 3 mm and its four upright corners 2 mm. The standoff pairs stand 11.7 mm apart along X (was 15.7), at 7.0 and 18.71 mm from the datum's +X face (was 5.0 and 20.71); on the floor bar 11.25 and 22.95 mm from its +X edge (was 9.25 and 24.95). Still centred on the clamp's push.
- **The top counterbores:** whole on the +X side (the radius ends where the counterbore starts). At the bar's two ends the counterbore is 2.5 mm from the end, so the 3 mm radius lowers its rim there by 0.04 mm.
- **The bar at fret 0** has 2.34 mm to the datum's top corner (was 1.46).
- **Re-quote the datum and the floor at JLCCNC before ordering:** both changed after the 2026-12-07 quote.
- **The wood bench is NOT changed:** its two hand-drilled bars keep the old hole positions and square edges, the cradles printed 12-07 and the bench housing fit them (`nut_flex_study.X_TIES_BENCH`). `tools/dp_holes.py` checks the press against those.
- **Standoffs go in with a corner toward the bridge** (instrument and bench): the hex pockets were turned so they close as a peak in the print.
- **The instrument's datum is 37.6 mm along X and 12.8 thick** (was the stock's 38.1 x 12.7): whole 0.8 mm beads, 47 and 16 (owner). The 0.5 came off its -X end; its top is 0.1 higher. Tone bar levelling force at fret 1: 0.97 N (owner's limit 1 N). A trim to the jaw's 32 mm was tried the same day and undone (1.17 N). The floor bar and the bench's bars stay 38.1 x 12.7.
- **The instrument's floor bar is 12.8 mm thick** (was the stock's 12.7; 16 beads, owner). Its top is where it was; its underside, its pocket and the endplate's underside are 0.1 lower. Still 38.1 along X. The bench's floor stays the 12.7 stock bar (0.1 more room under it in the bench housing if that is printed again; the housing already exported fits it as before).
- **The instrument's floor bar is 37.6 mm along X** (was the stock's 38.1; 47 beads, as the datum; owner). The 0.5 came off its +X end, so its pocket's stop and the endplate's lower +X face are 0.5 further -X. It needs 37.34 (1.0 past a shoe at its furthest). The bench's floor stays the 38.1 stock bar and the bench housing keeps the pocket for it.


## Lever sensor boards from 2026-12-08 on: the two plugs lie along the board

This replaces the mounting and wiring points of the 2026-12-03 section for the board as drawn now
(62.0 x 16.9, was 67.0). The other points there still hold (IN and OUT differ, no terminator
switch, do not mix lever and motor plugs).

- **The terminals.** They lie back to back at the board's end away from the axle. **IN** (J1)
  opens past that end of the board; **OUT** (J2) opens toward the axle and its plug lies on the
  board. Both names are printed above the headers, a `1` marks way 1 at each (bottom at IN, top
  at OUT, because the two are turned opposite ways), and one key between the sensor parts and
  OUT reads `PLUG 1 5V 2 GND 3 H 4 L` for both.
- **Nothing hangs below the board.** The leads leave along the board's length, so the same board
  goes on the vertical lever's mirrored housing.
- **Mounting.** Still bare-back on the housing's +Y face under the clips, flat on the face. The
  housing and end cap were redrawn for it the same day (a window in the wall for the solder
  tails, two corner stops on the cap either side of IN's mouth, shorter rails on the spring
  blocks). Housings, caps and spring blocks printed before 2026-12-08 do not go with this board:
  the old block's rail reaches the tails at full throw.
- **Solder tails.** Trim any tail that stands more than 2.2 mm behind the board (as supplied
  they are 1.9 to 2.2). They pass 0.5 to 0.7 mm from the adjustment rod's thread.
- **Debug pads.** Four bare pads under OUT's plug: pull that plug to reach them. Top row, left to
  right from the sensor side: `DIO`, `CLK` (lettered under each). Bottom row: GND under DIO, RST
  under CLK (not lettered: no room for a second row of words). They are only for a probe on the
  bench; the board is flashed over its bus wires.

## Lever v2: the 62 mm sensor board, terminals back to back (2026-12-08)

Owner: the board lies flat on the housing's face, no axle change, open pockets for the solder tails accepted, no solder may touch an adjustment rod.

- **Board:** 62 x 16.9 (was 67), from x -55 to +7 in the lever's frame; its far end is 8 mm onto the cap's side. It still slides in along +X under the clips to the stop at the front.
- **Terminals:** the input terminal's mouth is on the board's far end and its plug stands 7.3 mm past it, beside the cap; the output terminal's plug lies on the board toward the axle. Put the board in BEFORE the plugs.
- **Solder tails:** both rows of four stand through one window in the housing's board-side wall, just ahead of the cap, into the main spring lane. Trim no tail longer than 2.2 mm behind the board. At the longest tail the adjustment rod is 0.7 mm away (0.3 with the rod pushed hard toward the wall).
- **Main and half spring blocks:** the rail is 26.1 mm long (was 28.5). Blocks printed before this date are too long for this board: at full knee throw the old rail reached the solder tails.
- **End cap:** two corner stops close the board's far end, above and below the input terminal (was a full tab). The cap goes on after the board, as before.
- **Width:** unchanged, 59.7 of 62 mm; 2.3 mm between a plug and the next unit at 62 pitch, 2.7 at 62.4.

## Vertical knee lever: the board on the other face (2026-12-08)

Owner: move the board to the opposite side so it can turn over and stop adding depth under the lever.

- **The vertical lever is the standard unit turned half round its own length**, board, magnet, dowel and bearings with it. It was a mirrored housing with the board left on the old face, hanging 5.3 mm under the housing on an apron. The apron is gone: nothing but the lever arm is below the housing's underside.
- **Board:** the same 62 mm board as every lever, on the face that is -Y in the unit's own frame, its long part upward. Its plugs and leads are on that side now.
- **Dowel and magnet:** the magnet is at the board's end of the dowel, as always; on this lever that is the other end from before, so the dowel goes in from the opposite side.
- **Jack:** its tab moved to the face the board left.
- **Assembly order is the standard lever's:** board in along the housing under its clips, then the cap, then the plugs.
- **Housings and caps printed for the vertical lever before this date do not fit** (board clips on the wrong face).

## Lever v2: bearing seats and sideways holes are teardrops (2026-12-08)

Owner: the bearing holes were not cut with cadkit's hole cutter.

- **Bearing seats (694ZZ, both cheeks of the housing):** were round holes 11.1 across lying sideways in the print. Now teardrops 11.3 across, the size measured for a shaft sitting in a sideways hole without play. Not yet printed against a bearing: check the first housing's seats by hand before pressing the dowel in, and report if a bearing is loose or will not go in.
- **Magnet pocket** behind the +Y bearing: a teardrop now, same width.
- **Spring blocks:** the roller pin's hole and the spring's seat are teardrops (the peak is on the block's upper face as printed). Same widths.
- Every other hole in the lever runs along its part's build direction and is unchanged.
- **Housings and spring blocks printed before this date** keep their round holes; they are not wrong to use if the bearings and pins fit.

## Lever v2: the cap prints adjuster face down; tongue on the cap (2026-12-08)

Owner: the alignment tongues on the housing's end stopped it sitting flat on the plate.

- **Housing:** its cap end is now one flat face (the print's first layer). The two tongues are gone; in their place are two pockets 2.4 deep in that face.
- **Cap (standard lever):** prints with its adjuster face on the plate. That face is flat: the block is 9.6 mm longer (29.6, was 20) and the two jacks stand inside it, where the tabs were. The unit's overall length is unchanged. The two tongues are on the cap's housing face, the last thing printed.
- **Reaching the heads:** the tension, rod and clamp screw heads sit where they did, so they are 9.6 mm deeper from the face. The 2.5 key reaches them down the same bores; a short-arm key may not, use the long arm.
- **Jacks:** each M4 x 8 goes in from below through an 8.4 bore under its nut, and is turned from below as before.
- **Cap (vertical lever):** same tongue change and print direction; it has no jack, so it keeps its 20 mm length.
- **Old and new parts do not mix:** a housing with tongues does not meet a cap with tongues.

## Datum: string edge 2.0 mm over the strings only, upright corners 3 mm (2026-12-08)

- **The string's edge on the datum (+X, underside) is rounded 2.0 mm** (was 1.5, owner). At about 130 N and this break the .010 settles to a 1.9 mm bend of its own and every heavier string to a wider one, so no string is bent tighter than it bends by itself.
- **The round runs over the strings only:** 33.25 mm each side of the middle (4 mm past the outer strings), then about 3.2 mm of cutter run-out, then a square edge for the last 8 mm at each end, so the bar's end shows a square corner against the plastic (owner).
- **The datum's four upright corners are 3 mm**, as its top edges (were 2 mm, owner).
- **What moved with the 2.0 edge:** the datum's underside and the whole clamp stack under it sit 0.13 mm lower; the jaw and the clamp's push point are 0.5 mm further -X; the -X tie pair moved 1.0 mm -X. Tie holes: 7.0 and 19.67 mm from the datum's +X face, 10.26 and 22.94 mm from the floor bar's +X edge, 12.7 mm apart.
- **The bench's hand-made bars and printed housing are as they were made** (1.5 mm edge ground end to end, the old stack height); the drawing of the bench now follows the 2.0 layout, 0.13 mm off the parts on the bench.
- **JLCCNC quote re-read from this shape:** datum $308.00 and floor $267.00 per 10 on the 6-day build, $499.30 together on the 11-day build; the round end to end reads the same price. Nothing ordered.

## Bench nut housing: two diagonal standoffs, placed from the bars as drilled (2026-12-08)

- **Why:** the hand-drilled bars' holes are up to 3.5 mm off their drawn places and the floor bar's rows stand about 1.4 mm further apart than the datum's, so four standoffs cannot go in straight. One string needs two (owner).
- **Reprint the bench nut housing** (`petg-gf-wb-nut-housing.step`). It has two standoff pockets, on a diagonal, where the measured holes are. The bars get no work but their holes (owner): no ground string edge, so the datum goes in photographed face up and the string bends over the bar's as-rolled corner.
- **Hole names** (the photo of 2026-12-08, bars with their long axis up the page): A top right, B bottom right, C top left, D bottom left. The datum is the bar whose holes stand 3.5 / 4.3 mm off its left edge.
- **Drill four holes out to 5.5 mm (7/32 in):** datum C and B, floor D and A. Each stands 0.5 mm off its standoff; at 5.5 the M4 screw has 0.25 mm to spare.
- **Datum:** photographed face up, its left edge toward the bridge (+X), its top end at -Y. Ties through C and B.
- **Floor bar:** turned over end for end from the photo (photographed face down, left edge still toward the bridge). Its D goes under the datum's C, its A under the datum's B.
- The datum sits 0.3 mm further -X and 0.3 mm toward +Y of its drawn place; the other four holes stay empty.


## Drivetrain: 30 mm travel and the stiff spring (2026-12-08)

Owner's decision 2026-12-08: go to 30 mm of keyplate travel with the thicker spring, and assume the
motor handles 115 N. Drawn in `src/direct_bench.py`; NOT yet built or bench tested, and no print
files queued.

- **Spring stock is McMaster 9664K28** (0.625 in OD, 0.080 in / 2.03 mm wire, 36 in sticks, $11.29,
  11 pieces a stick). Cut every piece to **40 coils** (~81 mm closed): 28 working + 6 turns screwed
  into each end. One spring, one plug, the same in all ten slots. It pulls **115 N with the keyplate
  on the endplate, 47 N at the end of the travel** (2.28 N/mm). The 9664K27 pieces (1.6 mm wire) do
  not fit the new plugs and collars: the posts are smaller (seat 11.8, was 12.7).
- **The grip threads are a first guess.** The clearances are the 1.6 mm wire's bench-proven ones
  carried over to the 2.03 wire. Print the plug and collar as a pair and screw a cut piece on before
  printing ten; expect one round of adjustment.
- **Where a string sits in the travel sets how much the spring helps it.** Heavy strings start near
  the endplate, light ones further along. The software is to park each keyplate from the copedent
  before the string is locked (not written yet). Until then: a string locked with its keyplate on
  the endplate gets the full 115 N.
- **The yoke is 15 mm longer** (37.5 from the nut flange to the plate; owner 2026-12-08: "Go with
  M3 x 50"), so the leadscrew keeps 13.5 of the nut's 15 mm of thread when the keyplate is on the
  endplate, and all 15 from 1.5 mm into the travel. (A 5 mm longer yoke was drawn first: it left
  3.5 mm, the spring's 115 N on under two turns.)
- **Stack screws are M3 x 50 now** (were M3 x 35): two per string through the keyplate, yoke, nut
  flange and collar lip. A new length to buy, 20 an instrument: McMaster 91292A026, $5.65 a pack of 25.
  The anchor ties stay M3 x 40.
- **Everything behind the nut sits 15 mm further from the endplate**: springs, plugs, anchor plate
  (web at x -209.7..-205.7), thrust housings and all four motor rows. The body's anchor ribs, screw
  bosses and motor seats move with them; the body is no longer. The last motor's driver ends at
  x -544.2, the nut block starts past -607.
- **Guide rods are 217.5 mm** (were 202.5): buy **3 ft lengths** of 89535K84 (owner 2026-12-08) and
  cut FOUR from each -- three cuts, the last piece comes out ~41 long and is trimmed in the jig like
  the others. 4 lengths an instrument (16 rods, 13 needed). Anything from 216 to 219 fits.
  **Old 202.5 rods still work for a bench test:** push them fully home in the endplate (onto the
  crush ribs). The far end then stops level with the anchor plate's near face, held by the plug
  only and not reaching the plate's hole or the housing's lip. Do not seat them shallower. The saw jig's stop moves
  with it: reprint `guide_rod_saw_jig` before cutting. Existing 202.5 rods are too short.
- **Leadscrews are 1 mm LONGER** at every station than the old cut lengths (the tip stands 14 back
  for the travel, the motor end moves 15), so screws already cut to the old lengths cannot be reused.
  Cut lengths: `python3.12 -m src.direct_bench`.
- **Setting the screw tip:** unchanged method, with a NEW spring gauge (its length follows the new
  plug and collar): reprint it. The tip is set with the nut 0.5 mm past the end of the travel.
- **Spring-to-spring scatter** (stock rate about +-10 %): find each string's balance point with the
  motor instead of a pull test -- pluck continuously while the motor steps the nut back and forth
  at a few positions; where reversing no longer moves the pitch, spring and string are even (owner's
  idea, 2026-12-08; not written yet).
- **Checked 2026-12-08 (the 15 mm yoke):** see the commit; print check: yoke and plug no new
  findings; the collar's post edge beside each insert channel is 0.56 wide over the 12 mm grip (was
  0.81): it prints as one bead, slightly fatter than drawn, so the collar thread may run tight --
  part of the grip trial.
- **The Wi-Fi antenna sits 15 mm further from the endplate too** (base at x -253, was -238): it
  follows the anchor and motors so it keeps its 15 mm from metal (15.2 to the steel wall bar). Its
  tab and saddle clip in the body's middle section move with it.

## Lever v2: the 66 mm sensor board (2026-12-08, night)

Owner: the board goes to 66 mm so nothing stands in the way of the output plug going in.

- **Board:** 66 x 16.9 (was 62), from x -59 to +7 in the lever's frame; 12 mm of it lies on the cap's side (was 8). The sensor end and the front stop did not move. It still slides in along +X under the clips.
- **Terminals:** both moved 4 mm toward the cap with the board's end. The input plug stands to 66.4 mm behind the axle, beside the cap (the vertical lever's cap ends at 67).
- **Solder tails:** both rows are now behind the CAP, not the housing. The pocket for them is 4.3 mm long in the cap's board-side wall (was 0.6) and 0.8 mm in the housing (was 4.6). Trim no tail longer than 2.2 mm behind the board, as before.
- **Adjustment rod:** the pocket opens 0.2 mm into the main rod's bore in the cap, along 4.3 mm. The rod is 0.7 mm from the longest tail, and held by its bore it cannot reach one (0.14 mm left with the rod forced against the bore's side). The edges of that opening are feather thin as drawn; expect the slicer to leave it about 3 mm wide.
- **Reprint the caps** (standard and vertical): a cap printed for the 62 mm board has the short pocket and its clips 4 mm too near.
- **Housings printed for the 62 mm board still fit** the 66 mm board (their longer window covers the tails' new place). Spring blocks are unchanged.
- **Checks:** no overlaps on the knee, vertical and pedal levers at every throw; width unchanged, 59.7 of 62 mm.

## Nut clamp: 3.0 mm of room for the shoe (2026-12-09)

Owner, from the wood bench: the shoe reached the head plate before the insert reached the datum; go to 3.0 mm.

- **What changed:** at the thinnest string and full clamp the shoe now stops 3.0 mm short of the head plate (was 1.0). That is 0.75 mm of spare lift for height errors between the floor bar and the datum (was 0.25). The slot in the shoe already ran 3.0 mm past the screw's tip, so the two stops now come together.
- **The instrument is 2.0 mm longer** at the nut end: head plate, clamp screw heads and the endplate's back face are 2.0 mm further -X.
- **Floor bar: 40.0 mm along X** (was 37.6; 50 beads): 2.0 more at its -X end, 0.4 at +X. Its tie holes stay under the datum's, so they are now 10.66 and 23.34 mm from its +X edge. **Re-quote the floor at JLCCNC before ordering** (priced at 37.6). The datum is unchanged.
- **Clamp screw: M3 x 30** (was M3 x 25), one per string, same McMaster part as the bench yoke's (91292A022).
- **Shoe:** its slot is 22.2 mm long from the -X end (was 19.2); 2.8 mm of the shoe is left past it. The ten shoes cut 2026-11-25 are the old pattern (0.5 mm past the tip).
- **Endplate (printed):** 2.0 mm longer in its thick band; reprint with this change.
- **Checks:** clamp study 0 FAIL; endplate overlaps steel: none.
- **Wood bench as built is NOT changed by this:** its printed housing and hand-drilled bars keep 1.0 mm of room. For the bench, lay a 0.3 to 0.5 mm feeler blade under the shoe, or cut the datum's standoff seats deeper (0.1 mm deeper gives the shoe 0.4 mm back).
- **The bench housing's drawing follows the instrument**, so it is no longer the housing on the bench. Printed again with the hand-drilled bars it would give the 3.0 mm room, but the bars sit 2.0 mm further -X in it (the datum's edge 0.3 mm inside the jaw's +X end) and the 38.1 floor bar ends 1.2 mm short under the shoe at the thickest strings. Nothing exported.
- **Still open:** the wedge locked dry on the bench (the screw only pulls). Lithium grease on the ramp, the insert's foot and the shoe's underside is the bench trial; a lip over the screw heads is the fallback.

## Wood bench: the nut housing printed again (2026-12-09)

Owner, from the bench: the datum's seats are about 5.5 mm deep, so let the plastic set its height; the floor bar had to be hammered in; one size of opening.

- **Reprint `petg-gf-wb-nut-housing.step`** (queued 2026-12-09, replaces the 12-08 file). Prints as before, -X face down.
- **The datum lies on the housing's top, 0.8 mm lower than the instrument's datum** (re-queued later the same day; the first file of 12-09 had it at the drawn height). The housing is 0.6 mm lower than the 12-08 print. That is 3.2 mm more shoe travel in hand, and string 3 bends 17.6 deg over the crown (17.35 on the instrument). The heaviest string (.080) no longer threads under the datum. The standoffs do not reach the bottom of the 5.5 mm seats (0.9 mm short with the bar on the pocket's bottom). Tighten both ties firmly before clamping a string.
- **Floor bar:** 0.5 mm more room OVER it, in the pocket and in the window (third file of 12-09; the first two had it under the bar, so the bar lay 0.8 mm low with the ties out and the standoffs stood about 1 mm less proud). The bar lies on the pocket's bottom; the ties can lift it up to 0.7 mm.
- **Margin to look for:** shoe against the head plate, no string, the insert's jaw stands about 1.0 mm over the housing's top with the bar lying on the bottom (2.0 mm if the ties lift it). The standoffs stand 0.6 mm prouder than in the 12-08 housing.
- **One window:** the opening in the -X face is the floor bar's length over its whole height (the head plate now has 0.7 mm a side along Y; its screws place it).
- **3.0 mm of room for the shoe** (the instrument's change of the same day). With the hand-drilled bars this puts both bars 2.0 mm further -X than in the 12-08 housing; the string leaves the datum 2 mm further from the crown.
- **Use the M3 x 25 clamp screw with the shoes cut 2026-11-25**, six discs, nothing else under the head. A longer screw bottoms in the old shoe's slot. The M3 x 25 leaves 2.5 mm of slot and 3.0 mm to the head plate at the thinnest string; it is short of the nut only at the heaviest strings.
- **Not for the heaviest strings as built:** the 38.1 mm floor bar ends 1.2 mm short under the shoe there.
- **The drawing shows the standoff seats in the floor bar, 3.76 deep; on the bench they are in the datum's underside, about 5.5 deep.**
- Checks: housing against the instrument's endplate over the comb 0 mm3 apart (but for the three changes above), no overlap with its steel, print check: one new 0.5 mm ledge at the end of the room under the floor bar.


## Optical pickup R2: the lid's screw goes through the board (2026-12-09)

Owner: instead of a printed pin and a screw further +Y, the M3 goes through the board.

- **One screw, three jobs.** The comb lid's single M3 x 10 at the +Y end passes through the lid, through the board's round hole (3.10 mm) and into the heat-set insert in the plinth under it. It holds the lid, clamps the board, and locates the board in x and y. The printed pin at the -Y end (in the board's slot) still stops the board turning.
- **The insert sets where the board sits.** Press the plinth's insert in square and to depth: the board has 0.14 mm of play a side on the screw, so an insert 0.2 mm off puts the photodiodes 0.2 mm off their strings (firmware calibrates per string, but keep it square).
- **Order.** Board onto the -Y pin and flat on the plinth; ribbon plugged in underneath first; lid's tab under the lip at -Y; then the screw. Snug only: the screw clamps on the board.
- **Board length.** 124.5 mm again (instrument y -54.5 to +70.0); boards made before this date (122.5 long, 3.00 hole 2 mm nearer the middle) do not fit this plinth and lid.
- **Nothing stands past the board's +Y end** any more (the old ear and its 8 mm of plastic are gone).
- **Fourth file of 12-09, less plastic (owner):**
  - **Down to the wood:** the 7.2 mm slab under the block is 0.5 mm; the two bottom tie heads end 0.9 mm off the plank. The crown stands 6.7 mm lower, 56.9 mm over the wood, so the string slopes 0.6 deg down to it from the bridge bearing and bends about 17.0 deg over the crown (string 3). The steel still goes into the housing before it is screwed down.
  - **Bed face at the head plate:** the 4.8 mm that made the clamp screw heads flush is gone; the discs and heads stand out of the -X face. The block is 102.5 x 93.5 x 51.5, 155 cm3 (was 202).

## Nut endplate: deeper tail channels (2026-12-10)

- **Tail channels** (the string's cut end runs -X out through the bed face under the datum): the floor is now 3.33 mm under the datum, 0.5 mm below the insert's jaw fully backed off for an .080 string (owner: "a touch below the lowest insert position"). Was 2.23, which left a printed push fit for the .080.
- **Instrument and bench alike.** The wood bench housing printed 2026-12-09 still has the old channels, 1.43 mm tall under its lowered datum: strings over about .052 do not thread there. Reprint it, or file the channel floors down, before trying a heavy string on the bench.

## Nut clamp: 4.0 mm of room for the shoe (2026-12-10)

Owner, after the laser-cut shoes and inserts on the bench measured about 0.5 mm short each: "Let's do 4mm".

- **Spare lift at the thinnest string: 1.0 mm** (was 0.75). The shoe can travel 4.0 mm past string 1's full clamp before it meets the head plate, and the screw tip has 4.0 mm of slot left there, so the two still stop together.
- **Shoe: unchanged.** M3 x 30, slot 22.2 mm from the -X end, 25 mm long.
- **Insert: new pattern.** The tab at its -X end that stops it against the head plate is 1.0 mm longer.
- **Floor bar: 40.8 mm along X** (51 beads; was 40.0). Its +X end is 0.2 mm further -X than at 40.0. Re-quote at JLCCNC before ordering.
- **Datum and head plate: unchanged.** The nut end's -X face is 1.0 mm further out (bed face, world x -675.6).
- **Wood bench drawing follows** (its bars 1.0 mm further -X again); the printed bench housing is not changed.

## Brain board: fitting the CM5 (2026-12-10)

Owner: no new tool; the CM5 is held with slotted screws turned by the 2.0 x 0.4 mm flat blade the motor terminals already need.

Do this on the bench, before the brain board slides into the body.

- **Parts:** four M2.5 x 6 slotted cheese-head screws (DIN 84), four M2.5 hex nuts, four printed rings 4.5 mm across x 1.5 mm tall with a 2.7 mm hole.
- **1. Rings.** Lay the board parts-up. Put a ring over each of the four 2.7 mm holes round the two 100-way sockets (J201, J202).
- **2. Seat the module.** Line the CM5's four holes up over the rings, its U.FL socket at the corner nearest the middle of the board, and press down over each socket in turn with a thumb until both click. Press on the module's board over the sockets, not on the chips.
- **3. Screws.** Drop a screw through each corner, hold a nut behind the board with a fingertip, and turn the screw with the flat blade until it just stops. Snug only: the ring is plastic and the module is thin.
- **Do not use a longer screw.** The x 6 stands 1.7 mm behind the board and the nut 2.0 mm; the body's wall is 4.2 mm behind the board there.
- **To take the module off:** screws out, then lift one short end a little at a time and the other, so the two sockets come apart evenly.

## Nut steel: the files in the JLCCNC cart (2026-12-10)

The four STEP files put in the JLCCNC cart on 2026-12-10 (not paid) are in the branner worktree's `steel/ordered_2026-12-10/` (STEP files are git-ignored, so they are not committed). They are `nut_flex_study`'s `datum()`, `floor_bar()`, `insert()` and `shoe(0.0)` at this commit (SHOE_ROOM 4.0), exported unchanged. The old nut_floor / nut_datum cart lines were deleted first.

| File | Process | Size | Qty | Cart price |
|---|---|---|---|---|
| nut_datum.step | CNC, SUS304, no finish, ISO 2768 medium | 37.6 x 88.93 x 12.8 | 1 | $43.63 (6 days) |
| nut_floor.step | CNC, SUS304, no finish, ISO 2768 medium | 40.8 x 88.93 x 12.8 | 1 | $38.66 (6 days) |
| nut_shoe.step | laser-cut 304, 4 mm, no finish | 25 x 15.23 | 10 | $5.60 (2 days) |
| nut_insert.step | laser-cut 304, 4 mm, no finish | 52.64 x 31.05 | 10 | $7.70 (2 days) |

## Plug threads for the 9664K28 spring (2026-12-13)

- **Settled in PETG-GF** (the plug): outer thread (sleeve) +0.50 over the wire, the largest of the 0.30 / 0.40 / 0.50 coupons; inner thread (post) +0.1 groove moved out 0.05 (up05). Two wood-bench plugs were printed with the +0.50 sleeve: up15 was tight, up05 fits perfectly.
- **Next: PCTG** (the collar). Plate `pctg-spring-thread-k28.step`, printed 2026-12-13: posts up05 / up15 / up25 / up35, sleeves +0.40 / +0.50 / +0.60. The coupon sleeves now sit on a flange one bead wider each side (25.6): at the sleeve's own OD the export carried zero-area slivers that Bambu reported as 3024 open edges; every coupon now passes a closed-mesh check before it is queued. The collar keeps its 1.6 mm wire fits (post up35, sleeve +0.30) until this plate is tested.
- **Settled in PCTG** (the collar, 2026-12-13 plate): inner thread (post) up15, since up05 was a bit too loose; outer thread (sleeve) +0.40, the tightest tested, called ideal. PCTG wants the post 0.1 bigger than PETG-GF (up15 vs up05) and the sleeve 0.1 tighter (+0.40 vs +0.50), the same direction as on the 1.6 mm wire.

## Spring saw jig base for the 9664K28 (2026-12-14)

- **New base, same cap.** The K28 stock has the same 0.625 in OD as the K27, so the tunnel, the V and the cap are unchanged. The stop moves to 81.3 from the slot: 40 close-wound coils of the 2.03 mm wire (28 working + 6 grip turns each end). That gives 11 pieces from a 36 in stick.
- Print `petg-gf-spring-saw-jig-body.step` flat, table face down. Reuse the existing cap.

## Lever v2: 695 bearings everywhere (2026-12-14)

Every bearing in a lever or pedal unit is now a **695ZZ** (5 x 13 x 4): the two axle bearings and the two spring rollers, 4 per unit. The sensor board is unchanged and sits where it did.

- **Axle:** a **Ø5 x 40 stainless (304) dowel** (was Ø4). Same install as before: lever up between the bearings, dowel in from -Y, then the M5 set screw onto it through the lever's front with the 2.5 key. It must be stainless, not steel: the magnet sits on its +Y end.
- **Rollers:** each block carries a 695 on a **Ø5 x 10 pin** (was a 684 on Ø4). The roller is taller than the block; its rim runs in a slot through the block behind it.
- **Housing:** 1 mm taller on top (19.5 mm overall, was 18.5) and 1.8 mm longer at the front. The lanes have a slot through the floor just behind the bay, where the rollers run back at full press.
- **Wave washer** behind the -Y axle bearing: now sized for the 695 (about 12.8 OD x 10.6 ID). Still not sourced.
- **Feel unchanged in the model:** 0.80 kg to the half stop and 1.81 after it on the knee lever, 1.85 at full press (was 1.81). The springs and their preloads are the same.

## Lever v2: pressed-in steel axle, no set screw (2026-12-15)

- **Axle:** a **Ø5 x 40 ground 440C shaft** (JLCMC BACA-S6W-D5-L40, arrives cut to length). It replaces the 304 dowel. It is magnetic; that is accepted (the sensor offset is calibrated out). Check the sensor's field reading on the bench.
- **No set screw and no square nut.** The shaft is a **press fit in the lever's bore**. Install: lever up between the bearings as before, then press the shaft in from -Y through the bearings into the lever. Back the lever while pressing, not the bearings.
- **Removal:** the 2.5 key through the +Y skin pushes the magnet and shaft out, as before. It is now a press, so back the lever.
- **The bore size is not proven.** It is drawn 0.6 over the shaft (an upright bore prints about 0.6 under). Print a fit coupon first; it should be hand-pressable, not turn by hand, and come back out with the key.
- The pedal's key groove along its top is gone; it was only for the set screw.

## Lever v2: roller pins stopped by a lip (2026-12-15)

- Each spring block's roller-pin hole is now closed on the side facing the lever by a 0.8 mm lip (one bead) with a 3.2 mm hole through it. The roller pin is **9.4 mm long** (was 10.2) and sits flush with the block's outer face.
- **Install:** put the 695 roller in the fork, then press the Ø5 pin in from the block's OUTER side (the side away from the lever) until it stops on the lip. Do this before the block goes into its lane.
- **Removal:** with the block out of its lane, push the pin out from the lever side through the lip's hole with the 2.5 mm key.
- Why: the main lane's pin had nothing beside its lever-side end at rest. A pin that crept 0.3 mm there would run into the lane wall's edge on the next press and jam the lever. Now it can only move outward, where the housing wall stops it 0.3-0.5 mm out.
- The hole is drawn at 5.0, a light press (0.3 under the measured sideways slip fit). Unproven: test it on the press-fit coupon.
- **Spring seat (same day):** on each block, the seat's upper corner on the side away from the rail is now cut open to the top (it was a 0.8 mm ledge with nothing under it). The spring is centred by the other three corners and its end coil sits on the seat floor as before. Nothing changes in assembly.

## Lever v2: jacks removed (2026-12-15)

- The lever units no longer have jacks: no M4 x 8 button screws or M4 inserts in tabs pushing on the body's underside.
- The standard unit's cap is 9.6 mm shorter (it ran out past the adjuster heads to hold the jacks) and loses about 5.1 cm³ of plastic. The vertical unit's housing loses its jack tab (about 1.4 cm³).
- Nothing locks a unit along its rails now except the rails' fit in the body's slots.

## Lever v2: hook rails redrawn (2026-12-15)

- The hook rails on every lever housing and the body's slots have a new section: a 1.6 mm stem wall under a 1.6 mm hook (both were 0.8-0.95), a flat top 2.8 mm off the face (the slanted top is cut off), and the 45° ramp on the other side. Rails are 4.8 mm across (were 4.0).
- Slots are 2.95 mm deep, leaving 1.85 mm of the body's 4.8 mm floor over them (was 2.1).
- Corners are drawn as the slicer lays them: on parts printed along the rail or slot (the body, the standard housings) the outside corners of the section are rounded r 0.41 (half the slicer's bead); the vertical housing's rails print across the layers and stay square.
- Sliding fit unchanged (0.15 a side). Not printed yet: the fit coupon (`joint_coupon()`) is redrawn to match.

## Plug: thin walls that printed with slits (2026-12-17)

String 6's plug printed with five full-height slits. Each was the end of a 0.9 mm wall laid as a short stroke of its own, starting and stopping at the same spot on every layer.

- **Tube round the leadscrew:** two beads all round, 13.2 mm across (was 11.8).
- **Tie ears next to another string's plug** (strings 2, 4, 5, 6, 7 and both of 8's): the insert's bore has a 3.6 mm slot on the neighbour's side. Put the insert in from the spring's end as before; it sits on the same floor and cannot come out through the slot.
- The wood bench uses the instrument's plug. Still 0.8 nozzle. Old plugs without slits are fine to keep.

## Plug and collar: one diameter; lining the two ends up on the spring (2026-12-17)

- **One OD:** the plug's and the collar's stop flange is now as round as the grip, two beads (1.6 mm) past the spring: 19.3 mm (was 22.45). Nothing needed the step. Threads, lengths and screws are unchanged, so old and new parts mix and the same spring jig fits both.
- **Lining the ends up:** screw both ends home, then unscrew them until the guide-rod tab lines up with the plug. Share it between the two ends. At most one full turn in all is ever needed: one turn is 2.03 mm of spring and about 4.6 N less pull (of 115), which the tuning absorbs.
- **Why they do not line up by themselves:** a whole turn is only 2.03 mm of length, so 0.1 mm of wire or cut length over the 40 coils is 18 degrees. How the spring lies in the saw jig's trough makes no difference.

## Spring jig (the "spring gauge"): a saddle pushed straight down between the two grips (2026-12-17)

The earlier jigs slipped, or had to pass the collar's bumps. This one spans only the bare coils, 66.4 mm from the end of the plug's grip to the end of the collar's. It fits plugs and collars from before and after the single diameter.

- **Order in the instrument: the bottom row first (strings 3, 6, 9), then the middle (2, 5, 8), then the top (1, 4, 7, 10).** A fitted row blocks the way down to the one under it.
- **Use, no string on:** pull the collar back, push the jig straight down over the coils, open side down, until it clicks. Let the collar come onto it.
- Thread the screw in until it touches the keyplate, back it off half a turn, clamp the collars, pull the jig off upward. The nut then stands 0.5 mm past the end of its travel, as before.
- **Before each use:** clear any strings or blobs off the two grip ends and the jig's ends. They are what sets the length.

## Levers: slots in the body's floor, multi joint, lock screw (2026-12-17)

- **The body's floor is 5.6 mm thick (was 4.8)**, so the instrument's underside is 0.8 mm lower. Seven slots run the body's whole length under it, 12 mm apart, at y -47.3 to +24.7, their hooks toward the player. Reprint all three body sections together; old and new sections do not match at the floor.
- **To fit a lever or move it to other slots:** take off the nut-end (-X) endplate and the two body adapters at that end, then slide the unit in along its slots from that end. A unit can sit anywhere along the body's length.
- **Positions across the body:** a knee lever takes four neighbouring slots, so it has four places, 12 mm apart. The vertical lever lies turned and takes six.
- **Rails:** 4.0 mm tall, 0.40 mm clear of the slot on every side (picked from the printed coupons). Knee lever and pedal units carry four, on housing and cap; the vertical lever carries its own across six places, one of them on its cap.
- **Lock screw:** one M3 x 10 socket head (2.5 mm key) in the housing's front corner on the side away from the sensor board, 20 degrees off upright, reached from below. Its tip presses into the shallow scoop that runs between two slots. Its nut is an M3 brass insert dropped into the pocket in the housing's top face before the unit goes on. No heat.
- The lock screw has not been printed or tried yet.

## Lever v2: hook rails ready for fit coupons (2026-12-17)

- Rails are 5.6 mm across and 3.2 tall (were 4.8 and 2.8); the hook reaches 2.0 mm (was 1.6). Every lever still fits every slot.
- Knee lever and pedal rails: inner corners r 0.95, outside corners r 0.55. Vertical lever rails print across the layers, so they stay square; their hook ends in one 0.4 mm layer, 0.8 mm high.
- The body's slots are 3.2 mm deep, leaving 1.6 mm of the 4.8 mm floor (was 1.85). The slot alone carries the clearance, on every face including between the housing and the body: 0.30 a side for now (was 0.15, and 0 at the face). A unit can move twice that up and down until something clamps it.
- **The clearance is picked from coupons:** `src/test/lever_joint_coupon.py`, queued as `petg-gf-lever-joint-1-short.step`. One strip with slots 1-5 = 0.25, 0.30, 0.35, 0.40, 0.45 a side (slot 1 at the cut-off corner), a knee/pedal rail (short handle) and a vertical-lever rail (tall handle). Try both rails in every slot, from the strip's top end as printed.

## Lever v2: 10 mm roller pins, wider blocks, 41 mm axle, 29 mm lever pin (2026-12-15)

- **Roller pins are Ø5 x 10 ground 440C** (JLCMC BACA-S6W-D5-L10), the shortest JLCMC cuts. Install and removal are unchanged: press in from the block's outer side until the pin stops on the 0.8 mm lip, flush with the outer face; push out through the lip's hole with the 2.5 mm key.
- **Spring blocks are 10.8 mm across** (were 10.2) and their lanes 11.2; height unchanged. Each lane sits 0.3 mm further out, so a unit is **1.2 mm wider** (housing 48.8). A pedal with its sensor end is 60.9 of the 62 mm pitch: 1.1 mm between neighbours (was 2.3).
- **Lever axle is now Ø5 x 41** (JLCMC BACA-S6W-D5-L41; was 40): both bearings moved out 0.6, and 41 runs 0.3 past the -Y bearing's face.
- **Lever pin is Ø4 x 29 ground 440C** (JLCMC BACA-S6W-D4-L29; was 28 in the model, never bought), keeping 2.2 mm of it in each outer eye.
- All three come from JLCMC in one parcel. Old printed blocks, housings and caps do not fit the new pins: reprint them together.

## Lever v2: wave washer and magnet picked (2026-12-15)

- **Axle preload washer:** McMaster **9714K392** wave disc spring (9.8 x 12.7 mm, 0.13 thick), one per unit, in the -Y bearing's pocket behind its outer race. The pocket is 0.1 mm shallower to suit it (0.6 mm working height, about 7 N). Drop it in before the -Y bearing.
- **Angle magnet:** Radial Magnets **8996** (DigiKey), Ø6 x 3 mm diametric, the size the model is drawn for (the BOM had the 6 x 2.5 8995).
