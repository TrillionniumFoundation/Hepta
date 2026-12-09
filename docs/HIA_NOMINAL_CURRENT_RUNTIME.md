# Complete nominal runtime and ordinary diagnostic contract

The historical runtime module remains unchanged at 57,259 bytes,
SHA256 `d67c72e54b71ee17e4bf945ec868e6f485eaed03a8e2814bf2052f419c369811`.
It is the actual test blob `2350e00bb00097fd88eb49dcc7368c44b4471075`
from commit `969fcd6c37f487738a4046a84b0cf50b7c069834`.
Its two silent-output expectations are retained as historical evidence.

Commit `969fcd6c37f487738a4046a84b0cf50b7c069834` introduced the
complete, validated Core diagnostic trailer and its HIA JSON presentation.
Commit `e73deace6706a865b455d5227ba28543302246dd`, parent
`1579491a65d3b7b1b119f908580227e8964c7af2`, then explicitly routed
ordinary nominal Core refusals through that same presenter while preserving
raw handoff refusal frames. The present constructor assembly is exactly its
blob `c26f2491c2798f795552c7a69db256f7e7210a7f`; the runtime test did not
change in that commit. Both commits and the full before/after source bytes
were recovered from their actual Git objects.

The current runtime selector changes only the two expectations for the
unverified nominal input in `check_render_assembly` and `check_publication`.
Each compares the complete native status, stdout and stderr with the
independent existing `hepta.cli._reference_hia_main` result. Each also
requires the fixed complete diagnostic object:
`E_DRIVER`, phase `driver`, message
`E_HIA_EFFECT: missing effects ['alloc']`, status `error`, and `ok: false`.
No native output is filtered or used to construct an expected result.

All original functions, cases, native arguments, 20-second child limits,
empty PATH native calls, target absence checks, symlink refusal, competing
writers, no-overwrite behavior and final byte comparisons remain in the
complete derived module. The two expectation replacements and one reference
launch replacement have a full-file inverse.

The original `check_argument_cli` starts a Python reference subprocess with
a deliberately minimal environment. Its command did not inherit the outer
`-B` option or `PYTHONDONTWRITEBYTECODE`. The first full current-domain run
completed all business checks but correctly failed its final directory
identity check after that child created five `.pyc` files. Those generated
files and the failed run remain preserved as evidence. The successor adds
only `-B` to that same reference command. The entire enclosing function has
an inverse AST proof, and a fresh-directory actual Python subprocess test
verifies that the complete source and directory identity remain unchanged.
The reference function, environment keys, expected output and child limit
remain unchanged; no source identity check is relaxed.
The original file is neither overwritten nor patched in an imported module.
The independent reference function is checked against its physical source,
and all Hepta Python sources plus fixed producer inputs are read completely
before and after execution, including modes, inode identity and directory
identity. Exceptions still fail the gate.

The Core workflow selects `tests.test_hia_nominal_current_runtime` for its
existing final nominal command. A complete workflow inverse proves that the
only workflow change is that explicit entry. Source and archive catalogs
include the selector, runner, declaration, controls and this document.

## Running the complete current domain

```sh
python -B tools/run_hia_unittest_gate.py tests.test_hia_nominal_current_runtime_sources
python -B -m tests.test_hia_nominal_current_runtime \
  /path/to/installed/hia-nominal-constructor \
  --oracle-images /path/to/actual/constructor-images \
  --ordinary /path/to/installed/hia
```

The twenty oracle images must come from the actual source constructor build
and remain bound to the corresponding installed executable. See
`HIA_NOMINAL_CONSTRUCTOR_ORACLE_IMAGES.md`.

This is an explicit successor for the existing ordinary CLI contract.
The old silent-output domain is not reported as passed. Source-control
success does not confer native qualification, and a development run using
a retained compiler does not transfer cold qualification to a new source
tree. Final release qualification must use the actual new public source
identity and its fresh original cold and publication gates.
