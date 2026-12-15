# Paired HIA trial

[配套版本、独立工具入口及复验步骤](HIA_R2_INTEGRATION_ZH.md)

The fixed, byte-identical JSON catalog is the public boundary. Compare the
installed Worker manifest to the release pins, then compare every tool and both
schemas with the live Rust router. A matching list only establishes discovery.
Require a completed call through the same endpoint before declaring service
availability. An unknown operation retains its original key and body.

## Local staged release

The Linux x86-64 trial contains two native ELF tools, three HIA helper images,
a Python Worker wheel and the hepta-hia Rust launcher. It uses MCP over stdio,
protocol version
2025-03-26. The administrator selects one profile when starting the server.
A tool caller cannot select paths, executable options, or a different host.
The local adapter has no remote job controller and no network listener.

Use Python 3.12 with venv, pip, GNU binutils, a C linker and an operator-owned
deployment directory. Set PIN to the independently reviewed release.json
SHA-256. The installation command uses only local wheel files.

```sh
python3 tools/hia_pair_release.py bundle --root "$ROOT" --sha256 "$PIN"
python3 tools/hia_pair_start.py --root "$ROOT" --sha256 "$PIN" --profile selfhost
```

The direct profile uses the hosted direct producer and supports the lifecycle
exercise. The selfhost profile selects the pinned HIA ELF compiler for canonical
v8 object emission. It does not enable evaluation or adoption. All three profiles
serve the same catalog. Retrieve the selected capabilities before issuing work.
The typed profile selects graph resolution, scalar object emission and ELF
linking by three pinned HIA images. Python plans function boundaries and
captures input. Only the operator imports files. An Agent works with opaque
references. The executable remains unlaunched. Rust and Python independently
derive the installed backend identity from the release template and the six
absolute paths. State is separated by release hash and profile. The typed
journal also binds the installed backend identity. Restarting the same
installation reuses its journal. Reinstalling into another directory creates
a new typed identity even when release bytes match.

With SERVER_PIN set to the separately reviewed Rust binary digest, run

```sh
python3 tools/hia_project.py --preview examples/preview-*.hepta \
  --root "$ROOT" --sha256 "$PIN" --output project
python3 tools/hia_pair_compile.py project/core.json --entry entry --root "$ROOT" \
  --sha256 "$PIN" --server ./hepta-hia --server-sha256 "$SERVER_PIN" \
  --check-elf --output result
```

Use a fresh output directory on each run. The opt-in hia-asm.v2-preview
front end translates constant and call spellings plus whole-line comments
to v1, preserving source line numbers. V1 fragments need no preview flag.
Use at most 64 ordered fragments of one v8 module, with explicit exports only
in the first. Per-fragment limits still apply. The project budget is 8 MiB.
The optional final-byte check needs libz3. It covers this pure unsigned
acyclic single-block profile with a zero-argument entry and at most 16 scalar
arguments per callee. It checks the original verified Core against the ELF
under a hand-written x86 model and the declared stack budget. It issues no
production approval and does not update the Worker proof flags.

For upgrades, keep the complete previous selection record outside the target
directory and pass it via `--previous`. To recover the same typed journal, pass the complete older selection via
`--restore` and the current selection via `--previous`. The installer probes
the retained environment, rechecks the manifests and sample object, then
selects the older folder with an incremented generation. A fresh installation
of older bytes has a separate typed identity. No hot handoff, database migration,
or rollback of effects in external applications is provided. The operator must
protect installed files and compare release pins via a trusted channel.
A manifest hash alone does not identify the publisher.

## Compiler and tests

The CLI accepts raw `hia-asm.v1` and Core JSON by wire content. Explicit exports
retain source order. The bootstrap call checker permits a repeated mutable
actual only with shared formals and still checks live roots and ownership.
The monolithic compiler accepts up to 8,576 operations subject to the other
independent limits. Parallel qualification uses two reference workers, serial
generation chains, four independent post-chain workers and one archive writer.

```sh
python3 -B -m tools.hia_closed_units input.hepta --manifest "$MANIFEST" \
  --manifest-sha256 "$COMPILER_PIN" --output units
python3 -B -m tools.hia_portable_matrix --output matrix
cc -O2 matrix/driver.c matrix/linux-x86_64/*.o -o matrix-trial
./matrix-trial
python3 -B -m tools.hia_add_kernel checked
python3 -B -m tools.hia_add_experiment checked
```

The closed-unit builder groups entire connected call components. Its default
per-unit budget is 8,192. A component that cannot fit is rejected. The separate
keyword bootstrap builds an initializer and a semantic compiler. Neither
mechanism supports arbitrary external symbols or an unbounded program.
The typed route separately cuts a connected scalar DAG across call edges.
Each function must fit one object. Its default object budget is 4,096 and
maximum 8,192. An 18,432-operation program spans five objects at the default.

The add-bytes experiment is independent of production admission and requires
Linux x86-64, GNU ld, libz3 and a C++17 compiler. The six plans accept exactly
one verified Core identity. The caller must supply equal-length valid spans and
separate the writable span from the inputs and stack. The two read spans may
coincide. Only run AVX2 on supporting processors and operating systems.
The decoder checks all bytes and relative transfers. Solver obligations check
selected induction steps under handwritten instruction semantics. They do not
certify general HIA programs. The advisory policy uses the repository's bounded
hosted cache selector, with prebuilt artifacts, warm timings, zero switching cost
and a fixed length universe. It is unsuitable for general deployment decisions.


An explicit terminal E_HIA_BUDGET expiry permits a separate compilation
using a new `--session trial-2` and output directory. Reuse the same session
for recovery and unresolved calls. The client never changes keys on its own.
