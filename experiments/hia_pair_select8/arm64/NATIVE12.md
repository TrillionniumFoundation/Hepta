# Native HIA encoder for AArch64 select

The [recorded run](native12.json) starts from the Linux x86-64 compiler B3
qualified at Hepta commit `e34644b877621cb6e549c15f2cfd2f894d1b24ae`. B3 built
[the HIA encoder](pair_select12.hepta) as a 2,475-byte static **x86-64** ELF.
That executable wrote the twelve distinct AArch64 instruction sequences seen
in the [earlier cross-check](matrix.json). Each sequence contains three
instructions occupying **12 bytes**. The host also regenerated 36 relocatable
objects with the same hashes as the earlier Android, iOS 16 and macOS 13 objects.

## Reproduce

Use the trusted Linux checkout and Python environment in [the cross-check](README.md),
including Unicorn 2.1.4 and Z3 4.15.4. Use a successful cold replay of the
current compiler source contract. Record the SHA-256 of that outer report
at qualification time and keep its evidence in place. From the repository root,
run the following commands.

```sh
d=experiments/hia_pair_select8/arm64
python -I -B "$d/test_native12.py" -v
python -I -B "$d/native12.py" --cold "$COLD" --cold-sha256 "$COLD_SHA256" > local-native12.json
```

The tests check the committed receipt and rejection controls without executing
a compiler or encoder. The second command performs the live replay. Reusing
the same report, inputs and tools should reproduce the receipt exactly.
A separate cold replay has new timing and process metadata, so its report and
nested report digests will differ. Matching a local digest establishes file
identity. Trust in the qualification process and the local source checkout
is still necessary.

## Evidence and assumptions

1. The [shared cold reader](../cold_native.py) checks the report chain, compiler
   images, observer, phase reports and archives against the current compiler
   sources. The AArch64 encoder was **outside** the 2,098-file cold manifest.
   The pinned prior matrix independently binds its source, canonical Core,
   Clang reference table and fifteen source files. All inputs are checked again
   before returning the result.
2. A freshly executed, sealed observer loads B3 twice with workspace fills
   0 and 90. The two builds must preserve the source and unused output tail
   and yield exactly the same pinned ELF. Its digest was recorded from two
   matching B3 builds. This checks reproducibility of the reviewed binary.
   It gives no independent proof of compiler correctness.
3. The hosted parser verifies the twelve v2/v9 Core graphs and derives their
   two-byte requests. The encoder itself is v1/v8 `selfhost_exec`. Each call
   uses a new process with a sealed ELF. Eight malformed requests must produce
   exit 2 and empty stdout and stderr. For every accepted request, exact bytes
   must match both its Clang reference and its entry in the prior matrix,
   even when another encoding has equivalent behavior. The hosted ELF and
   Mach-O writers and object readers bind the exported symbol to those bytes.
4. For all 144 Core/code pairs the [three-instruction model](pair12_model.py)
   recomputes whether any 64-bit input registers can yield different X0 results.
   In 40 cases no such inputs exist under this model. In 104 cases a witness
   exists. For each of these, the Core VM and Unicorn replay the stored witness
   and the newly obtained witness, which can coincide. There are 72 additional
   emulator checks against the matching source. The Core VM evaluates the
   source functions only. The native Linux executable emits all ARM bytes.

The trusted dependencies include the hosted frontend, object tools, Python,
the local OS, the observer and compiler, Z3, the model and Unicorn. This run
does not relink the target libraries or rerun Clang. Only code bytes enter
the emulator. No AArch64 hardware, OS loader, mobile application, signing
identity, network or deployment service participates. The result covers the
fixed twelve programs and confers no release or execution authority.
