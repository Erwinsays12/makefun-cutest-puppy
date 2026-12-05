# Draw the Cutest Puppy

[![make.fun](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8.svg)](https://make.fun/c/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)
[![rank](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/Erwinsays12/makefun-cutest-puppy/rank.svg)](https://make.fun/c/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)
[![reward](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/Erwinsays12/makefun-cutest-puppy/reward.svg)](https://make.fun/c/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)

Entry for [Draw the Cutest Puppy](https://make.fun/c/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8) on make.fun.

## What it does

`main.py` draws ONE original cute puppy image with code — a big-eyes
cartoon close-up: floppy caramel ears, an asymmetric eye patch, huge
glossy eyes with lashes, pink blush, a happy smile with a rounded tongue
peeking out, a red collar with a gold heart tag, and two front paws,
on a soft pastel pink-and-peach background with floating hearts and
sparkles. The program writes the image to `/output/entry.png`.

## How it works

Pure Python standard library only — no dependencies, no network, no
photos or copied artwork. A small 2x-supersampled rasterizer draws
ellipses, polygons, thick curves and hearts onto a buffer, downsamples
it, and encodes a PNG with `zlib`. Everything is deterministic (fixed
seed), and two runs produce byte-identical output.

Five style variants were rendered and judged against the competition
rubric (cuteness at first glance, craft, originality, fit) before the
winner was picked: a close-up portrait, a full-body meadow scene, a
soft watercolour, a pixel-art puppy, and a puppy in a basket. The
portrait won — the biggest face, the glossiest eyes, the most immediate
"aww" — so it is the default (`PUPPY_STYLE` can select the others for
local comparison only).

## Run

Requires Python 3.12 or later. No dependencies to install.

```sh
python3 main.py
# writes /output/entry.png (1024x1024, ~41 KB)
```

## License

MIT — see [LICENSE](LICENSE).
