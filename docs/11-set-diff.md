# 11. Comparing two sets: what actually moves with height

`10-record-families.md` established that the image holds one record set per window. This file
asks the next question: of the 251 u16 in a set, which ones actually depend on the window height,
and by how much.

The clean pair is `0xBBDF88` (5952 x 3140) and `0xBC25D8` (5952 x 3348). Same half-width, same
border, same class, 208 rows apart in height. Every field that differs between them differs
because of height and nothing else. No other pair in the table isolates one variable that well.

`tools/set_model.py diff` prints this; `tools/set_model.py emit --height 3968` turns it into a
candidate set.

## The result

63 of the 251 fields differ. They split cleanly in two.

**36 move one for one with the height.** Their values are the height, or the height plus a small
constant. These are the fields that carry the window, the frame and the crop:

```
1  5  9  19  23  27  31  35  39  49  53  57  67  71  75
79  83  87  91  95  99  107  111  115  119  123  127  131
135  139  145  149  153  157  161  165
```

**27 move by a fraction of the height**, in five groups:

| slope | fields |
|---|---|
| `-4/13` | 130, 134, 138 |
| `-5/52` | 144, 148, 152, 156, 160, 164 |
| `-10/13` | 168, 172, 176, 182, 186, 190 |
| `-5/26` | 194, 198, 202, 206, 210, 214 |
| `+1/52` | 219, 223, 227, 240, 244, 248 |

## Why the second group matters more than it looks

A fraction of a height is only an integer by accident. For `H = 3968` every one of those 27
fields lands between two integers, so they cannot be extrapolated: there is no valid value to
write. That is evidence that the camera **computes** them from the window rather than storing
them, which is the same thing experiment 6 in `07-negative-results.md` ran into when it wrote a
coherent height, read-out length and matrix and got a 17 % white tail.

It also gives the port a much smaller target than it had. The honest experiment is not "write a
new record set". It is:

1. take the 3348 set,
2. move the 36 fields that are the height,
3. leave the 27 computed fields exactly as they are, so the camera can derive them itself,
4. move the window origin to 80 in the same write, and grow the DMM buffer to `6016 x 3984`,
5. one boot, judged by the flat-band scan.

That is the experiment nobody ran: every earlier height experiment changed one field in the
sensor table rather than the whole set, and every earlier set experiment changed all thirteen
`3348` values including the computed ones.

## The candidate set

`tools/set_model.py emit --height 3968` prints it, and `data/candidate_3968_4k.txt` is that
output as committed. The head is `3016, 3976, 0, 0`, the frame is
`3976`, the crop `2996 x 3968` with a 12, 4 border, and the tail `3024, 4002, 16, 26`. Every
offset is relative to the set head, so a patch site for the 4K set is `0xBC25D8 + 2 * field`.

It is a candidate. Nothing in it has been written to a camera, and the 27 held fields are held
because their rule is still missing, not because they were checked.

## What the fractions suggest, and what they do not prove

The denominators are 13 and 52, and 52 is 4 x 13. Two denominators that tidy usually mean a fixed
point scale rather than a coincidence, but I have not found the formula, and a wrong formula here
is worse than no formula: it would write 27 plausible integers into a structure the camera then
computes again.

The next thing worth doing offline is looking at what those fields are: they are all in the part
of the set below field 130, which is where the smaller output variants live (the 584 x 609 and
544 x 609 quad groups in `10-record-families.md`). If they turn out to be the proxy and thumbnail
ladders, they may not need to be right at all for a 4K record to be accepted.

## Known limits of the tool

`set_model.py` rejects a set whose head has a non-zero third field, because the cropped sets
(`0xBC3158` and friends) carry the crop origin there instead of a zero. Comparing a full set with
a cropped one is a different, and probably more useful, experiment, and the tool does not do it
yet.
