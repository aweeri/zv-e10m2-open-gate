# ZV-E10 II open gate

This is a research journal, not a release. There is no patch here that gives you 3:2 open gate
on a ZV-E10 II, because I did not get one working. What is here is everything I established
along the way, with the measurements, so the next person does not repeat the dead ends.

It covers:

- unpacking and decrypting firmware 1.02 for the ILCE-ZVE10M2
- the service-mode USB route and the helper injection it uses
- what a flash write to the coprocessor image actually costs, and why it is survivable
- the full sensor mode table of this body, including the fact that it has 3:2 modes built in
- the picture-record structure the camera builds its drive modes from
- the single most useful discovery: the video pipeline's runtime state is encrypted in memory,
  so nothing can be read back out of a running camera
- a complete list of every experiment and what it measured, negative results included

Camera used: a retail ILCE-ZVE10M2 on firmware 1.02, my own body, bought with my own money. Nothing here is derived from leaked material. No Sony firmware is redistributed in this
repository, only offsets, structures and values read out of a copy you have to supply yourself.

Read `docs/07-negative-results.md` first if you only have five minutes. That file is the value.

## The short version

Stock 4K on this body reads a 5952 x 3348 window (16:9) and writes 3840 x 2160. The whole task
is to make it read the taller 3:2 area instead. Every published open gate kit does that by
computing new per-mode records from a model of the sensor, not by editing a field.

I got the container half working: with a RAM patch applied over USB after boot, the camera
writes a genuine 3840 x 2560 file with the right aspect ratio. The picture inside it is still
the 16:9 image with black rows top and bottom. Cosmetically 3:2, functionally 16:9.

The sensor half never moved. Seventeen different changes to the obvious fields, including
pointing five movie modes at the body's own binned 3:2 sensor modes, produced either no change
at all or a crashed video mode. The reason, as far as I can tell, is that the camera derives
the sensor window from encrypted runtime state that no amount of memory reading will reveal.

## The misaligned open gate

This is what I actually got, and it is worth being precise about, because "3:2" is doing a lot of
work in the sentence above.

A real 3840 x 2560 file, tagged 3:2, 23.98p, with correct geometry. Inside it the stock 16:9
window sits in the middle with 200 black rows above and below. The frame changed, the picture
did not.

<img width="500" alt="vlcsnap-2026-11-29-16h06m45s977" src="https://github.com/user-attachments/assets/25b19150-4650-4723-afa3-eb9ace8dee94" />


Move the window origin and you get the other half of the effect: the picture really does move,
you see more of the sensor than stock, and the bottom of the frame fills with white because the
read-out and the matrix disagree about where the picture ends. Video mode also restarted on
record until the movie buffer was grown to match.

<img width="500" alt="image" src="https://github.com/user-attachments/assets/8039e57d-0efe-4c08-9f21-7d76b6094696" />


So the pipeline will move the window when I push the origin, but it will not accept a taller
one, and everything above the origin is computed by something I could not reach. That is the
whole state of the art here: half a move in one direction, a smear of white in the other.

## Repository layout

```
docs/
  01-firmware-unpacking.md      getting cpapp-b.bin and friends out of BODYDATA.DAT
  02-service-mode.md            talking to the camera over USB, and the helper trick
  03-flash-patching.md          writing to /cp, why it persists, and the restore discipline
  04-sensor-modes.md            all 31 modes of this body, including its 3:2 modes
  05-picture-records.md         the 13-entry record table at 0xbc25a0 and what it means
  06-encrypted-runtime-state.md the page-hash diff and why read-back is impossible
  07-negative-results.md        every experiment, in order, with the measurement
  08-next-steps.md              the two paths I did not finish
  09-partial-results.md         what the misaligned states actually look like
  10-record-families.md         the fourteen record sets, and what fits on the sensor
  11-set-diff.md                which of a set's 251 fields move with height, and by how much
tools/                          the scripts that produced the numbers above
data/                           mode table, record sets and firmware identifiers, as CSV/JSON
```

`docs/10-record-families.md` corrects part of `docs/05-picture-records.md` and the height
arithmetic in `docs/08-next-steps.md`. Where the two disagree, 10 is the newer measurement.

## Running the tools

Everything expects a copy of the firmware you unpacked yourself, pointed at by
`ZV_CPAPP` (coprocessor image) and optionally `ZV_AVCAM`:

```
export ZV_CPAPP=~/fw/zve10m2_102/extracted/dev/n8/cpapp-b.bin
python3 tools/extract_modes.py > /tmp/modes.csv
python3 tools/check_facts.py        # re-derives the numbers quoted in the docs
```

`check_facts.py` is the cross-check: if the firmware version is not 1.02 the numbers in
`data/` will not match, and it will say so instead of failing silently.

## Safety

The one thing worth knowing before you touch a camera: writing to `/cp/cpapp-b.bin` is
permanent until you write it back. It survives battery pulls. It is not checked at boot on
1.02 (I proved that with a single inert byte), so a bad write can stop the body from starting.
Every experiment here had a matching restore set, generated from the same file, before anything
was written. Do the same or do not start.

## Licence

Text and data: CC BY 4.0. Code in `tools/`: MIT. See `LICENSE`.
