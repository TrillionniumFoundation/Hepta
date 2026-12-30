# One-process HIA text assembly across the checked tree

The Linux x86-64 static [text assembler](../hia_native_pipeline) reads
HIA v1 and v2 from stdin. It does not launch a shell, write intermediary
files or use libc. Its build and this test use external supervision.
The native command is run here with an empty environment. Only known
tool binaries execute. Each successful output is checked for byte count
and SHA-256 and then discarded.

Use the original [13127fd checkout](https://github.com/TrillionniumFoundation/Hepta/tree/13127fddfeb53bae9c595f2df8f5b1cc92237fd9)
as BASE and this newer checkout as TREE. Set APP to g3/hia-assemble
from the text assembler build and PAIRS to the 441-line
[native-pairs.jsonl](../hia_x64_additional) with SHA-256 starting
271a1cdb. The newer experiment files supplement the clean base.

~~~sh
set -euo pipefail
E="$TREE/experiments"
D="$E/hia_single_corpus"
python3 -IB "$D/replay.py" --root "$BASE" --pairs "$PAIRS" \
  --products "$E/hia_x64_additional/products.json" --assembler "$APP" \
  --pipeline "$E/hia_native_pipeline" --shorten "$E/hia_v2_corpus/replay.py" \
  --delta "$TREE" --jobs 3 | cmp - "$D/observed.json"
~~~

This pinned set covers 437 baseline v1 paths, five existing v2 paths
and seven subsequent tool sources through revision 0db818f. For all
444 v1 paths the test also constructs v2 and compares its complete
output to the same frozen digest. The seven new paths have separate
provenance in [extra.json](extra.json). The last two expected results
are the raw prefix checker and the executable object packer from g3.
The 893 invocations produced 449 checked paths and 73,306,178 bytes
counting each path once. This test excludes four v6 paths, 51 primitive
JSON paths and five composite paths. Other tests exercise those bridges.
A successful hash comparison makes no claim about semantic correctness.
