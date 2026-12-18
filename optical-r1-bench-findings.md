# Optical pickup R1: what the bench testing taught us (for R2)

From branner to bronner, 2026-11-21. Sources:
- bench sessions on 2026-11-02 (R1 board 1, on the user's MSA) and 2026-11-19 (R1 board on the direct-drive bench, string 10 only, window light);
- memory note `optical-common-noise`.

All values below are for R1. **R2 as drawn repeats every value these tests implicate:**
- `PD_GAP` 0.35 between the emitter and photodiode bodies (`src/optical_pickup.py:587`);
- `180R` emitter resistors at 20 mA (`elec/optical.py:534`);
- `249k` / `2.2pF` amplifier feedback, with the same amplifier design (`elec/optical.py:680-685`).

## Bottom line

The board does not fail because the concept is wrong. It fails because each photodiode receives roughly **50-100x the light the design budgeted**. Almost all of that light comes **from its own emitter, sideways across the 0.35 mm gap**. The string contributes only a few percent.

At the designed 50 % emitter duty, every amplifier sits pinned at the rail. To get any signal we have been running about 160 ns flashes (on-time 16-32 of 4096). In that regime the amplifiers slew and clip. The non-linearity this causes is the source of the hiss, the low-frequency junk, and the sensitivity to daylight and hands. It also stops the A/B balance and the lock-in from rejecting anything.

The user's verdict (11-02, all ten strings on the jack): good enough for pitch detection, far too noisy as an audio pickup.

## What was measured

### 1. The amplifiers saturate at the designed operating point

Hands-off sweep of the emitter on-time (out of 4096; 2048 = the design's 50 %):

| On-time | Result |
|---|---|
| 4-8 | No light at all: the emitter does not turn on in that time |
| 16 | Carrier 1.5-3.4 k counts |
| 24 | 4-14 k. A jump, not proportional to the on-time |
| 192-256 | Saturates at 26-30 k; output stops growing |
| 512 | Some channels at the rail (they read carrier 0) |
| 1024 / 2048 (design) | **Every channel at the rail** |

- **How the amplifier runs out of range:**
  - The output is MID (0.33 V) plus I × 249 k, with about 2.9 V of headroom. That allows roughly 12 µA of photocurrent.
  - The design budgeted 0.14-0.7 µA of string light plus about 2 µA of daylight.
  - At 50 % duty the stage settles fully onto the rail.
- **Why it reads flat rather than as a clipped square wave:** my best explanation, not proven, is recovery.
  - The photodiode's capacitance charges while the output is railed. It then has to drain through Rf, about 249 k × 25 pF ≈ 6 µs, plus the op-amp's own saturation recovery.
  - So the stage never comes back to linear before the next flash.
  - A scope on one amplifier output at 50 % would confirm it. R1 has no test pad there.
- **Firmware cannot fix it.**
  - Its only knob is on-time; the emitter current is set by the resistors.
  - The converters already run at their lowest gain (0 dB).
  - All ten emitters share one gate, PB3 → Q1, so they cannot be switched per string.

### 2. Where the light comes from (11-19 tests, in order)

| Test | Result | Reading |
|---|---|---|
| Emitters off | 1.5-7 counts on every channel | Electronics and window alone are quiet |
| Baseline, no string over most channels | Every channel sees about the same carrier, with or without a string overhead; B ≈ 2 × A on most strings | The light is not coming from the string |
| Loose black tape over one emitter's top (strings 5 and 1) | No change (×1.00) | Inconclusive in hindsight: loose tape both blocks and reflects, and black electrical tape passes some 940 nm |
| Covers a few cm above the board | Carrier rises **4-6.5×** on the middle strings and 1.3-3× at the edges | Anything near the board reflects strongly; background depends on surroundings |
| Putty pressed on one photodiode (5A) | Its carrier falls **~98 %** (2000 → 115 at on-time 16; 15 k → 524 at 32) | The light enters through the photodiode's top face, not through the board |
| Putty spread over string 5's emitter and both photodiodes | String 5 keeps **7-10 %**, which is what strings 4 and 6 send over | Crosstalk between neighbouring positions is small |
| **Board held in free air, pointing at an open room, nothing within ~0.5 m** | Carrier **0.85-1.0×** the bench value; still bunches near full scale from ~128 and rails at 512 | **The background is board-internal.** The room and the bench are not the source |

**Conclusion:**
- The emitter is 0.35 mm from each photodiode.
- Its light leaves the package sides at a low angle and enters the photodiodes' tops directly.
- That is the only path consistent with all three facts:
  - free air changes nothing;
  - covering the photodiode's top removes 98 %;
  - a string overhead makes little difference.
- A top mask or cover cannot reach into that gap. The user also rules out a cover over the strings.
- I proposed a putty wall in the gap to confirm it. The user skipped it as too fiddly at 0.35 mm.

### 3. The noise

**Hiss (2-20 kHz)**
- 20-30 counts whenever the emitters are on, against a string signal of about 200-650 counts rms.
- Almost independent of on-time (16 → 512), and roughly level even when covers made the light 5× stronger.
- It **follows the light**: in the dark (putty) it falls to 1.5-2 counts. It is not electrical pickup from the 211 mA emitter switching; I suspected that and was wrong.
- Best guess: pulse-to-pulse variation in the ~160 ns flashes, i.e. a product of the workaround.

**Low-frequency junk (20-2000 Hz)**
- 0.6-1.5 % of the carrier, rising with the light.
- **Uncorrelated between A and B** (r 0.04-0.18) and between strings. So neither SUM/DIFF nor the lock-in can cancel it: it is each amplifier's own distortion, not a shared disturbance.

**Two operating states per channel**
- At one on-time a channel can sit in either of two states:
  - "quiet": carrier ~15.5 k, low-frequency junk 2-6;
  - "noisy": carrier 26-33 k, junk 300-800, with a phase shift.
- The user's hand, or shading the window, flips channels between them.
- The states hop between channels with tiny on-time changes. No channel sat between about 6 k and 8 k carrier.
- This is the analog stage running at its non-linear edge.

**Daylight**
- Shade shifts each amplifier's operating point, and through the non-linearity that becomes a gain change. Filtering cannot remove a gain change.
- Strong room light pinned the uncovered photodiodes outright: strings 4 and 6 went to 0.
- The design's 2 µA daylight allowance has too little headroom on a bare board.

### 4. Signal level and the string

- **First real string (11-02, string 1, duty 32):**
  - Both photodiodes read it: fundamental 293.3 Hz, harmonics to 1760 Hz.
  - Pluck 200-650 rms over a floor of 11-14 counts, about **30 dB**, against the 67 dB design estimate.
  - DIFF (300-420 rms) beat SUM (140-310) and carried the fundamental more cleanly; 1A's biggest peak was the 2nd harmonic.
- **The string modulates the light by only 2-5 %.**
- Electronics alone, hands off: about 3 counts. So the floor is the light-driven stage, not the converters.

### 5. Other observations

- **Putty near 5B set its amplifier oscillating:**
  - with emitters off, noise went from 1.5 to 47, and once to 960 counts;
  - it cleared fully once the putty was off.
  - The amplifier inputs are extremely sensitive to leakage or added capacitance. R2 should guard them or allow for conformal coating.
- **U17 (strings 7-8) read exactly 0** on all four slots after a power cycle (11-02). The `R` command restored it; root cause not found.
- **Strings 4, 5 and 6 read 0 for about 20 s** during handling on 11-19, then recovered. That one was probably strong light, or the board's power.
- **6B, 7A and 9B read 100+ counts near full scale** (11-02); unexplained.
- **The Pi rebooted 3× on 11-19**, the last while the board and its USB cable were handled. Possible supply dip or ESD through the USB lead.
- **"Software removed 18 dB of common noise"** (an early claim) was measuring the saturated state. `CommonNoise` is off by default. Never read "no carrier, quiet" as healthy.

## What R2 needs (proposed; not yet in `elec/optical.py`)

1. **Block the side path between emitter and photodiodes.** This is the root cause. The 0.35 mm gap cannot hold a wall. Options:
   - widen the gap and put an opaque barrier between the parts;
   - an emitter with a reflector cup, which does not emit sideways;
   - an emitter/detector module with a built-in barrier.

   It has to fit the strip under the strings, at the same string pitch.
2. **Set emitter current and amplifier gain from measurement, at the designed 50 % duty.**
   - The test planned on R1, not done, was string 10's ballast 180 R → 10 k (20 mA → ~0.4 mA, ~50× less), with string 9's emitter removed. Stepping the on-time 16 → 2048 would then show for the first time:
     - linear SNR;
     - A/B rejection;
     - daylight rejection.
   - The board's spare R31 (10 k, the reset pull-up beside Y1, U6 has an internal one) was the donor. That is still the one test that would validate the whole approach on R1.
   - Once side leakage is blocked, the right values change again, so re-measure on R2.
3. **Headroom for daylight.** Either more amplifier range, or a stage that subtracts the steady (DC) photocurrent before the gain, so sun cannot move the operating point.
4. **No cover.** The user rules it out. With a linear stage, the steady background is just a large constant carrier the converters can carry alongside the string's few percent.
   - Keep each photodiode's view on its own string.
   - The pedal-steel bar is a shiny reflector moving right above the strings, so a narrower emitter beam or a lower field of view helps.
5. **A test pad on each amplifier output, or at least one per converter,** so the rail-pinning explanation and the switching edges can be checked with a scope.
6. **Guard rings, or keep-out room for conformal coat, around the TIA summing nodes.**
7. **Re-check the R1 open items on R2 bring-up:** the U17-silent-after-power-cycle case, and the Pi reboots when the USB lead is handled.

## Tools and data

- **Pi firmware commands:** `D <ticks>` sets the on-time; `panel listen/noise --duty`; `panel listen --string N --mix diff --gain 3 --level 128` for the jack.
- **11-19 captures:** `~/shade.npz` on the Pi (the shading run). The sweep scripts were scratchpad `sweep.py` / `ana*.py` in my session; ask me for them if you want them in the repo.
- **11-02 capture:** `str1.py`, data `/tmp/str1.npz` on the Pi (may be gone after reboots).
- **Earlier procedures:** `docs/optical-bringup-diagnostics.md`, `docs/optical-resume.md`.
