# macOS arm64 hardware replay

A connected Apple silicon host ran the twelve selector objects twice in two
separate temporary workspaces. Both runs gave the same [report](apple_hardware.json)
including all twelve executable hashes. Each run used macOS 26.6.2, macOS
SDK 27.3 and Apple Clang 21.0.0 with a deployment target of macOS 13.

## What was executed

1. Pin the previous [B3 encoder run](native12.json), [matrix](matrix.json),
   [instruction vectors](reference.json) and the repository Mach-O writer.
   Match each emitted text to the same v9 Core and source identity on both
   architectures. Reconstruct each macOS MH_OBJECT with the original writer
   and require both prior object hashes. This consumes recorded instruction
   bytes. It does not rebuild the encoder on the Mac.
2. Build one C caller with the system SDK and link each object separately.
   The C compiler builds the caller only. Inspect the linked arm64 MH_EXECUTE,
   LC_BUILD_VERSION, symbol table and executable read-only section. Require
   the one external definition of `_calculate` to identify precisely the
   12 recorded bytes. Check all 132 other label assignments and all 1,152
   individual bit changes in memory. No altered executable goes to disk.
3. Execute 12 fresh native processes. Each checks the translation indicator
   using the platform API. Pass 256 ordered pairs of boundary words and
   65,536 deterministic pairs including forced equalities to each public
   `uint32_t calculate(uint32_t, uint32_t)` function. Compare every output
   word against an independent Python unsigned comparison and selection.
   The 789,504 calls per run gave 40 equal output columns in the 144 ordered
   comparisons. The separate formal analysis covers the finite selector
   domain. Testing on hardware is a sample of that domain.

## Replay

From a clean checkout with macOS arm64, Command Line Tools and Python 3.9+
run the script in an ordinary temporary-build environment.

```sh
python3 -I -B experiments/hia_pair_select8/arm64/apple_hardware.py
```

The toolchain, input set, source pins and outputs are explicit in the report.
Compare the per-subject object, instruction and output digests across systems.
SDK or system linker changes can alter executable digests. The checked process
uses an ordinary macOS environment, not an application sandbox or a trusted
boot measurement. This test does not exercise iOS, Android, a network
transport, persistent installation or mobile signing. It grants no deployment
authority and reports no timing.
