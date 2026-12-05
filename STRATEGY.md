# Strategy — Draw the Cutest Puppy

## The judge's game

An AI judge compares images pairwise and picks the cuter one at first
glance, weighing in order: (1) cuteness at first glance, (2) craft —
composition, colour and detail, (3) originality, (4) fit to the theme.
There is no tie and every pair is judged in both orders, so the image
must win on instant charm, not on a clever idea that needs explaining.

## What we built

A pure-stdlib Python rasterizer that draws one big-eyes cartoon puppy
close-up: the face fills most of the 1024x1024 frame so the judge meets
the puppy immediately, with no scenery competing for attention.

Cuteness levers, in priority order:

- **Huge glossy eyes** — oversized white sclera, big dark irises, two
  white highlights each, plus lashes. Big eyes are the single strongest
  first-glance "aww" signal.
- **Asymmetric eye patch** — one caramel patch over the left eye gives
  the face a distinctive, memorable character instead of a generic puppy.
- **Floppy ears + forehead tuft** — long droopy ears frame the face;
  the tuft adds a scruffy-puppy imperfection.
- **Smile with tongue out** — a rounded pink tongue peeking below the
  smile reads as happy and playful at a glance.
- **Blush + collar** — pink cheek blush and a red collar with a gold
  heart tag add warmth and a finished, cared-for feel.
- **Warm pastel world** — peach-to-pink gradient, floating hearts and
  sparkles, soft glow behind the head; nothing harsh or dark anywhere.

## Selection process (tournament)

Five style variants were rendered from the same engine and judged
against the rubric before the entry file was finalised:

1. **portrait** (champion) — close-up, biggest face, glossiest eyes.
2. **meadow** — full-body sitting puppy in a flower meadow; pretty
   scene, but the face is smaller and the butterfly reads as a bow.
3. **watercolour** — soft and dreamy, but washed out and low contrast;
   the head floats disconnected from the body.
4. **basket** — bow and basket are charming, but a visible gap between
   head and basket breaks the composition.
5. **pixel** — chunky pixel art, but the pointy ears read as a cat and
   the nose is a flat dark block.

The portrait was then refined once more: the tongue was rounded into a
proper U-shape, a thin darker outline ring was added around the head
for a clean edge against the background, and the forehead tuft was
shortened so it reads as scruffy fur, not horns.

## Risks and mitigations

- **Generic puppy**: the eye patch, tongue and collar keep the image
  from being the first puppy every entrant draws.
- **Determinism**: fixed seed, no clock or network input; two runs are
  byte-identical, so the grader's two runs match.
- **Gate caps**: 1024x1024 PNG, ~41 KB, far under the 1 MiB limit.
- **Originality**: every pixel is drawn by our own code (shapes and
  polygons); no photo or artwork is copied.
