# One Core program on x86-64 and AArch64

See also [the Linux AArch64 static writer and QEMU replay](LINUX256.md).

This Linux-hosted experiment rebuilds twelve pure u32 selectors from the same
[minimum source](../../../benchmarks/hia_checked_plan/minimum.hepta). The test
changes only the six comparison names and two select operand orders. For each
case the same verified v9 Core feeds both instruction encoders. The experiment
does not expand the public target set, the MCP contract or execution authority.

| Output | How the bytes are checked |
| --- | --- |
| Linux x86-64 ELF | Rebuild the existing 8-byte profile. Check the original Core against the object and final ELF with Safe Core and the reviewed Lean literals. |
| Android AArch64 ELF | Write a 12-byte leaf, bind its object and cross-link an ELF shared object with LLD. |
| macOS 13 and iOS 16 device Mach-O | Write the same 12-byte leaf into two different platform objects and cross-link unsigned libraries. Require the opposite platform link to fail. |

## What was tested

The [HIA encoder](pair_select12.hepta) takes a comparison number and an operand
order. A bounded Core VM writes CMP W0,W1, CSEL W0, and RET X30 into the caller's
buffer. Tests cover all 65,536 two-byte requests, all 144 undersized buffers
for valid requests and preservation of unused bytes. The twelve valid encodings
match the [Clang reference](reference.json). The production AArch64 scalar
validator has its own instruction subset. This experiment uses a separate
three-instruction model.

The [matrix](matrix.json) records the resulting code, source and image digests.
Two independent section readers check the exported text before and after
linking. LLVM also disassembles all three instructions. Each of the 36 objects
is tested against two wrong platforms and 96 single-bit text changes. The
exact encoding check matters because even valid instruction substitutions
can select the same value. These controls test the combined parser and
literal checks.

The [symbolic model](pair12_model.py) reads the verified Core graph separately
from the machine words. It models subtraction by adding the complemented
operand and carry-in. It tests whether the 64-bit X0 result can differ for
any two 64-bit input registers, including unconstrained upper halves. In the
144 comparisons, 40 queries have no unequal output. For the other 104, both
Core programs and the ARM emulator reproduce the model's witness. With
unsigned inputs there are four functions, returning x, y, min or max.

For each of 36 objects and 36 linked images, the [Unicorn test](emulate12.py)
runs 64 boundary input pairs under four upper-bit patterns. It checks all
18,432 outputs, three instruction addresses, no data access, return PC,
X1–X30, SP and D8–D15. The emulator maps only the extracted code. Neither
the system dynamic loader nor a device participates. The result does not
establish stack or memory safety for arbitrary instructions, end-to-end
compiler correctness, speed, signing, app installation or LAN reachability.

## Reproduction

Use the trusted Linux x86-64 environment described in the
[ARM cross-check](../../../docs/HIA_ARM64_SCALAR_CROSS_CHECK.md) and the
[checked x86-64 profile](../../../docs/HIA_PAIR8_CHECKED.md). Install Unicorn
2.1.4 from the pinned wheel. The optional Clang comparison uses the exact
Debian Clang 20.1.8 build pinned in test_encoder12.py. Use the following
commands from the repository root with an empty output directory.

```sh
d=experiments/hia_pair_select8/arm64
python -m pip install --only-binary=:all: --no-deps --require-hashes \
  -r experiments/hia_arm64_scalar_emulation_4a83936/requirements-x86_64-linux.txt
python -I -B "$d/test_encoder12.py" -v --clang /usr/bin/clang-20
python -I -B "$d/test_model.py" -v
out=$(mktemp -d)
python -I -B "$d/check_pairs.py" \
  --llvm /usr/lib/x86_64-linux-gnu/libLLVM.so.19.1 \
  --lld "$(rustc --print sysroot)/lib/rustlib/x86_64-unknown-linux-gnu/bin/rust-lld" \
  --output "$out/matrix.json"
cmp "$d/matrix.json" "$out/matrix.json"
```

The recorded run used CPython 3.12, Z3 4.15.4, GNU ld 2.44, LLVM 19.1.7
and LLD from Rust 1.90.0. The report includes local checker source identities.
Changes to those sources or the solver can change the bytewise comparison.
