# 6. The discovery that explains everything: runtime state is encrypted

For a long time every attempt to fix the sensor window failed in a way that made no sense. The
fields that should control it were either inert (change them, nothing happens) or fatal (change
them, video mode dies). Nothing I read out of memory looked like a record.

The cause is simple and it took a method change to see it.

## The method

Instead of searching memory for a structure, I compared the camera with itself.

1. Take a hash of every 64 KB page of both reserved windows, with the body in one mode.
2. Do the same with the body in another mode.
3. Diff the two lists.

The pages that differ are exactly the pages that hold mode-dependent state. No signatures, no
guessing at values, no knowledge of the structure required.

`tools/page_diff.py` does the diff, and the helper that takes the snapshots is described in
`02-service-mode.md`. Two notes on cost: 64 KB pages over 393 MB took about 15 minutes, and the
helper must write to the same path the runner reads back, or you get
`result status 0x10000006, 0 bytes` and think the helper crashed.

## The result

| | |
|---|---|
| pages in each snapshot | 6144 |
| pages that differ between video and photo mode | 600 (9.8 %) |
| one contiguous video-only block | **31.7 MB at `0x0429B00000`** |

Then I profiled the mode-dependent pages for the geometry values I cared about: 3348, 3382,
5952, 3840, 2160. Four 4K geometry values turned up, clustered in about 300 KB.

**The bytes around every one of them were high entropy.** Random-looking data with no
structure, no neighbouring fields, nothing that could be edited as a record.

## What that means

The camera keeps the video pipeline's state **encrypted or compressed in memory**. So:

* there is no plaintext record to find. Searches by value fail because the value is not there
  in a form you can match; `3348` occurs 573 times in the first window for unrelated reasons,
  but none of those is the record.
* the image copy of the tables (`0x41A000000 + file offset`) is the **input** to that
  encryption, not the built result. Editing it and reading it back proves nothing about what the
  camera will do with it.
* any plan that goes "dump memory, read the record, copy the good values" is dead on arrival on
  this body. The published kits never do it either: they *compute* records from a model.

This is the single most useful thing in this repository. If you are debugging a Gen5 Sony body
and your field edits are inert for no reason, this is probably why.

## What this does not prove

The diff compares photo mode with video mode, and between those two states the camera has also
filled different frame buffers. Any page holding picture data differs by definition, so a
contiguous 31.7 MB block of high-entropy data is at least as likely to be a buffer pool as an
encrypted table: `6016 x 3356 x 1.5` bytes is 30.3 MB, which is close to the block measured.

The control that separates the two is cheap and has not been run. Snapshot video mode, wait,
snapshot video mode again in the same session, and diff those two. What churns is a buffer. What
is stable across both video snapshots and differs from photo mode is state that was built once.

Until that runs, treat "encrypted" as the best available explanation, not as a measurement. It
does not change the plan, because the control is upstream of memory and the records are computed
either way, but it does mean "nothing can be read back" is not yet a closed door.

## A second consequence, less obvious

Because you cannot read the result back, every test has to be a real recording. That changes how
you should plan: build the measurement first (a container you can see the window in, a flat-band
scanner), then spend a boot on the change. A "looks fine" after a single-field change is not
data, because a taller window inside an unchanged 16:9 output is cropped away and looks exactly
like stock.

`tools/clip_flatband.py` is the measurement I used: it decodes one frame and reports how many
rows at the top and bottom are black, so "did the window move" becomes a number.
