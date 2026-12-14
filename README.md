# Loaf Achieved

[![make.fun](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)
[![rank](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/aam110/makefun-image-20261214-0706/rank.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)
[![reward](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/aam110/makefun-image-20261214-0706/reward.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)

A tiny, earnest kitchen robot — apron and face dusted in flour, one glowing
eye squinting with pride — hoists its first sourdough on a tilting board.
The loaf is hilariously lopsided and sagging off the right end; the flour
cloud says the bag of flour won the first round, but the robot won the loaf.

Entry for the make.fun bounty
[Loaf Achieved: A Flour-Dusted Robot's First Sourdough](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7).

## How it works

`main.py` is a pure-stdlib raster painter (no assets, no network, no
randomness): scanline ellipses, polygons, capsules and arcs with soft alpha
shading, a deterministic flour-speckle pass, and a hand-rolled PNG encoder.
It writes one 1024x1024 `entry.png` to `$MAKEFUN_OUTPUT_DIR` (default
`/output`), byte-identical on every run.

```sh
MAKEFUN_OUTPUT_DIR=/tmp/out python3 main.py
```
