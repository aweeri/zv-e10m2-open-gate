# 8. Where this leaves the problem, and the two paths I did not finish

## What is settled

* The container half works. A RAM patch applied over USB makes the camera write a true
  3840 x 2560 file with the right aspect ratio and correct geometry.
* Flash patching `/cp/cpapp-b.bin` is real, permanent and unverified by the boot chain on 1.02.
  That makes it powerful and dangerous in equal measure, and it is why every experiment here had
  a restore set built first.
* The camera's runtime pipeline state is encrypted. Nothing about the sensor window can be read
  back out of a running body, so every hypothesis has to be tested by recording something and
  measuring the frame.
* The mode tables (`crop`, `stream-0`, `stream-1`, `LC`, read-out, geometry) are **not** what
  programs the sensor on this body. Changing them, even coherently and even pointing entire
  modes at the body's own binned 3:2 modes, changes nothing.
* The table at `0xbc25a0` **is** read: messing with it crashes video mode. It is one record set
  out of fourteen in the image, and the correction is in `10-record-families.md`.

## Path A: do the model port properly

The published kits derive records from a fitted model instead of copying bytes. That is the only
approach consistent with everything above, because it never needs to read the result back.

Work, in order:

1. The body already carries ten record sets with different heights - see
   `10-record-families.md`, and `tools/families.py` lists them. So the fit does not need a second
   body and does not need the camera: fit each u16 field as a function of the set's geometry,
   hold one set out, and check whether the fit reproduces it exactly. Do that first. If the
   held-out set does not come back byte for byte, the model is wrong, and a boot would have told
   you nothing that this did not.
2. Assemble a candidate set for `5952 x 3968` from the 3348 one, moving only the 36 fields that
   are the height and leaving the 27 the camera computes. `11-set-diff.md` has the split and
   `tools/set_model.py emit --height 3968` prints the candidate. Do not move all thirteen
   `3348` values: that is what experiment 9 did, and nine of those are computed.
3. Move the origin with the height, not separately. A 5952-wide 3968-row window does not fit
   below row 406; the arithmetic is in `10-record-families.md`. Origin 80 with height 3968 is the
   pair that makes a real 3:2 window, and either alone cannot produce one.
4. Test exactly one drive mode, with the encoder patch active so the window is visible, and
   measure with the flat-band scan.
5. If it survives, move the other modes one at a time. If it crashes, the values are wrong, not
   the coverage.

Honest estimate: step 1 costs an evening and no camera time, and it either produces a model you
can trust or a clean negative. Steps 2 to 5 are days to weeks and several boots after that, with
a real chance the answer is "this body cannot do it with these tables at all".

## Path B: route a movie format at a binned 3:2 sensor mode, properly

This is the idea behind the last two experiments, and I never got past editing table rows, which
does nothing. The published equivalent (bionz-x-research `Full-FOV 2K` on the a6400) does it by
changing which record a drive mode selects, in code, not by editing geometry rows.

Work: find the code that maps a movie format to a sensor mode. My structural matcher
(`tools/match_func.py`) found the ZV counterpart of the A6700 record selector at file `0x72F3B8`
with a 0.958 score, but the disassembly there did not look like a selector, so treat that as a
lead, not an answer. Two limits of that matcher are worth knowing before trusting a score: it
only disassembles Thumb, so ARM-mode functions in a mixed image never appear as candidates, and
it collapses every register to `r`, which makes unrelated functions score high. The per-mode logging functions cluster around `0xA182xx` to `0xA191xx` if you
want a place to start reading.

The prize is a true 3:2 frame at 2064 x 1374 or 3096 x 2064, full field of view, upscaled by the
camera. Not 4K. For a lot of uses that is still the shot you cannot get today.

## Path C: accept the current state

Keep the container patch if 3:2 containers matter to your workflow (they do not add picture, so
mostly they do not), and leave the sensor alone. This is a legitimate outcome: I learned the
answer is not in the obvious places, and that is worth having written down.

## What would settle it fastest

One record from a body where open gate already works, from a mode **and** a variant, so the fit
has something to fit. If you have an A6700 or a ZV-E1 and a copy of its firmware, running
`tools/fit_rules.py` against it reproduces the published design and confirms the model is
implemented correctly. Then the only unknown left is this body's variants.
