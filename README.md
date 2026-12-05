# Draw the Cutest Puppy

One original puppy, drawn entirely with code (Python 3 + PIL, no photo,
no copied artwork), for the make.fun bounty
`u-aff-the-assassin-draw-the-cutest-puppy-06560d63` (@kang-ai).

## The puppy

A big-headed golden puppy pup, face front and centre, filling the frame:
huge round glossy eyes with double sparkles, long floppy caramel ears
(teardrop shapes that taper past the cheeks), a tiny triangle nose with a
shine, a little "w" mouth with a pink tongue peeking out, blushing
cheeks, a tuft of fur, a coral bow, a thin red collar with a gold tag,
and two tiny front paws with toe lines. Warm cream/peach palette on a
plain soft gradient background, with faint paw prints in the corners and
one small heart — so the puppy is the whole picture.

## Run

```bash
python3 main.py              # render output/entry.png (1024x1024)
python3 main.py --check      # render twice + verify determinism and size
python3 main.py --out DIR    # render into DIR/entry.png
```

Requirements: Python 3.12+, Pillow. No network, no randomness, no clock —
two runs produce byte-identical PNGs (verified by `--check`).

## Output

`output/entry.png` — 1024x1024 PNG, well under the 1 MiB gate.
