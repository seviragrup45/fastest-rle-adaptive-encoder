# Fastest Run-Length Encoder — adaptive RLE

[![make.fun · u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![rank](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/seviragrup45/fastest-rle-adaptive-encoder/rank.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![reward](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/seviragrup45/fastest-rle-adaptive-encoder/reward.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)

Entry for the make.fun bounty: https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58

`main.py` (Python 3.13, standard library only) reads the single input file
from `/input/<id>.in` (or `$MAKEFUN_INPUT_DIR`) — one line of 1 to 900,000
lowercase letters — and writes its run-length encoding as one line to
`/output/<id>.out` (or `$MAKEFUN_OUTPUT_DIR`). Example: `aaabbc` becomes
`a3b2c1`.

The encoder is adaptive: it samples the input once and picks the fastest
strategy for its shape — a chunk cache for periodic data, C-level
interleave-and-replace passes for small alphabets with short runs, a direct
answer for a single repeated letter, and a tight plain loop otherwise. A
cap-hit check falls back to the plain loop whenever a run is longer than the
replace passes cover, so every input is encoded exactly.
