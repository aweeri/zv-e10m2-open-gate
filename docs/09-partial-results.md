# 9. What the misaligned states actually look like

None of these is open gate. They are the states the camera produced on the way, and they are
worth recording because each one tells you which part of the pipeline agreed and which did not.

## State 1: the 3:2 container with a 16:9 picture

Measured with `tools/clip_flatband.py` on the file itself:

```
3840x2560, SAR 1:1, DAR 3:2, 23.98 fps
black top 200   black bottom 200   picture rows 2160
```

The encoder was told the output is 2560 rows, the sensor still delivers 2160 rows of picture, and
the scaler centres what it has. Nothing is broken, nothing is gained.

This is the state most "open gate" screenshots on the internet actually show, so it is worth
knowing the number: 200 + 2160 + 200. If you see that, you have the container half and nothing
else.

## State 2: the window moved down

Pushing the window origin (row 406 to row 214) does move the picture. More of the sensor is
visible than stock, and the frame fills from the top down.

Two things go wrong at once:

* the bottom of the frame fills with **white**, about 17 % of the height, and it appears at the
  same position whether the window height is 3480 or 3700. That is the read-out and the matrix
  disagreeing about where the picture ends, and the camera filling with the brightest value it
  has rather than black.
* video mode restarted the moment recording began, because the movie raw write buffer was still
  sized for the stock window. Growing it (see `03-flash-patching.md`) stopped the restart, which
  is how that rule was confirmed.

## State 3: the extreme, when the origin goes too far

Pushing the origin beyond what the phase-detect row spacing allows gives a white monitor with a
thin strip of picture along one edge. It is not a crash, the camera keeps running, and it is the
clearest signal that an origin is invalid: the sensor is reading rows that contain no picture.

## State 4: what "no effect at all" looks like

Identical to stock. That is the state worth recognising, because it is much harder to notice you
are in it: change a field, reboot, record, and the clip is 2160 rows with no bars. Every entry in
`07-negative-results.md` from 4 onwards ends here, and it is why the write-up insists on
measuring rather than eyeballing.

## Reading these images

If you reproduce any of this, take the same four shots and compare the flat-band numbers rather
than the pictures. The eye is very bad at judging "did the window move" when the framing also
changed by two hundred rows, and very good at being fooled by a 3:2 container into thinking the
job is done.
