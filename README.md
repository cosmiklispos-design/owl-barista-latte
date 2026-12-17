[![make.fun](https://make.fun/badge/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db.svg)](https://make.fun/c/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db) [![rank](https://make.fun/badge/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/cosmiklispos-design/owl-barista-latte/rank.svg)](https://make.fun/c/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db) [![reward](https://make.fun/badge/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/cosmiklispos-design/owl-barista-latte/reward.svg)](https://make.fun/c/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db)

# Brewed to Perfection: A Sleepy Owl Barista's First Latte Art

`main.py` is a pure-stdlib Python program (no dependencies, no network) that
paints one picture into a 2x supersampled buffer with hand-rolled flat-shape
primitives - ellipses, polygons, capsules, arcs and stroke letters - then
downsamples and encodes a 1024x1024 PNG by hand with `zlib`.

The scene: a tiny owl barista in a slipping cap and cafe apron, one eye wide
and hopeful, the other half-shut under a heavy lid with Z's drifting off it,
standing on tiptoe on a stool at six in the morning. With enormous care it
pours steamed milk from a steel pitcher into an oversized ceramic mug,
revealing a hilariously crooked heart - plump on one lobe, tipping sideways -
while a croissant, scattered beans and one speech bubble finish the story:
FIRST TRY!

## Run

```sh
python3 -P -s main.py
```

Writes `/output/entry.png` (1024x1024, well under the 1 MiB gate), falling
back to `./output/entry.png` when `/output` is not writable.
