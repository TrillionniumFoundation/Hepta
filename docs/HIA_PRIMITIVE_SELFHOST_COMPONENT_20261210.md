# Primitive v1–v9: separate native selfhost component

The new explicit component compiles raw primitive Core JSON into scalar ELF
objects through three embedded HIA images. Its actual component qualification
passed 13 tests, with no failures, errors or skipped tests. The retained record
contains 24 public object builds, 35 executions after native HIA shared linking,
17 native refusals and one actual remote execution trace. The accompanying JSON
binds every source, input report and evidence file to its exact bytes.

This is an additional native entry, not a completed default-distribution or
Worker qualification. The original `build_program_selfhost` API, default CLI,
1912/1924 source authority, release DAG and previously frozen manifests are
unchanged. Their original primitive v6–v9 selection boundary is preserved.

## Reproduced missing behavior and implementation

For each of primitive v1 through v5, a standalone scalar `main` returning 42 is
accepted by the current complete HIA Core-admission image. The original public
selfhost API rejects those same inputs with `E_HIA_SELFHOST_PROFILE` before
selecting a compiler. These five actual before observations are retained in
`before.json`; they are not inferred from Python file counts.

The separate executable performs these steps on the same original input:

1. `core_admission.hepta` verifies the original declared version, complete
   declarations, instructions, effects, CFG and resource flow.
2. `core_primitive_json_frontend.hepta` parses the original bytes and writes
   assembly. Primitive v1–v5 use the additive v6 assembly grammar after their
   original-version checks have passed. Versions v6–v9 keep their respective
   grammar. The frontend also infers scalar public exports, sorts actual name
   strings, or retains an explicit export subset.
3. The unchanged 646696-byte B3 compiler verifies and emits the scalar ELF
   object. Its input, output and workspace remain bounded by 1 MiB.

The syscall-only container keeps the original JSON bytes intact until admission
finishes. It clears the checker's scratch before the frontend and clears the
original 1 MiB compiler workspace before B3. It emits no object on refusal.
All role calls, complete embedded images, fixed transport bytes and input source
identities are checked against the explicitly pinned component manifest.

The actual container is **1474104 bytes**, SHA256
`b826355a5b67646b088c8b6e37cf60349b45fad69b59ea5fcf37f5389aaa0c27`.
Its separate container bound is 2 MiB. The HIA packer produces it through two
windows, each using the original at-most-1-MiB native observer input/output
domain. The host only joins these already-produced windows and checks a full
independent byte oracle; it does not author the delivered ELF or relocations.

The operator-pinned manifest is 2024 bytes, SHA256
`b1bbd6e94946b4b3b9d9e88ec41837137095a7b1fd0b6e7b93bbb2fb804575c0`.
It explicitly requires `cold_report_sha256: null` and
`whole_native_delivery_qualified: false`. An earlier cold report cannot be
attached to this component by changing that field.

## Actual controls

| Boundary | Actual observation |
| --- | --- |
| Primitive v1–v9 | Nine `main42` objects linked with the current HIA shared linker and executed successfully. |
| Versioned resource operations | Byte storage, fill, overlap move, swap, offset copy, range fill, chain ownership, returned loans and v9 word memory changed independently specified results correctly. |
| Original version admission | Each of the eight newer features was rejected in its preceding primitive version, before frontend or code generation. |
| Public ABI | Implicit sorted exports, explicit subsets, ordinary scalar calls, complete u32 boundary values, 128 exports and 129-function refusal were exercised. |
| Invalid programs | Duplicate JSON keys, truncated JSON, future schema, legacy nominal collision, undefined SSA values, undeclared effects and an owner dropped with an active loan were rejected without publication. |
| Host semantic implementations | Program decoding, Core verification, assembly parsing, nominal elaboration, machine emission, ELF writing and VM functions were replaced with throwing controls during a successful actual build. Submitted JSON was not decoded by the host. |
| Custody and publication | Wrong operator pins, modified fixed transport, modified embedded image, wrong profile, invalid input representations, input byte limit and a preexisting output were rejected. The existing output retained its inode and bytes. |
| Actual process trace | AI395 ran the exact sealed ELF through the unchanged original trace observer: one `execve`, zero `execveat`, zero stderr, terminal process group, and an output object identical to the local actual product. |

The compiler executable itself has no host-language parser, interpreter,
assembler or linker dependency. The Python API retains source custody, process
supervision and local file publication. Generated objects that allocate owned
buffers retain B3's existing `calloc`/`free` foreign imports; the independent
execution controls resolve those through the ordinary native dynamic loader.
This finite witness set is not a proof of all accepted programs or all targets.

The actual AI395 trace job was `1a25ea4cdc7-10ced-1734`, with terminal status 0
and complete durable output. Its original 1301-byte report has SHA256
`487ca5dc4235e44967fecb0fc44a6c7b66084e8aa242709f1ac5502c814d50ff`.
The trace is 94 bytes, SHA256
`66ffa4161d13d8574b258c918e53bbc8af00c48abf5ae4110e7b92be2c1bd1fd`.
Local ptrace was denied by the execution environment, so the test retains and
checks that genuine remote trace and recompiles the same exact object locally;
it does not report a local ptrace pass.

## Build and use

Build a new component directory with the exact retained compiler:

```sh
python -I -B tools/build_hia_primitive_selfhost.py \
  --compiler /absolute/path/to/B3.image.bin \
  --output /new/private/component
```

The built `hia-primitive-selfhost` executable reads raw primitive JSON from stdin
and writes an ELF object on stdout. No checkout, `tools` directory or Python
process is needed to execute that binary. Direct stdout use leaves publication
to the caller. The following API provides bounded execution and create-only
publication:

```python
from pathlib import Path
from hepta.hia_primitive_program_selfhost import build_primitive_program_selfhost

result = build_primitive_program_selfhost(
    Path("program.json").read_bytes(),
    "/existing/private/directory/program.o",
    manifest="/new/private/component/manifest.json",
    manifest_sha256="<the exact freshly built manifest SHA256>",
    timeout_seconds=30,
)
```

The API deliberately accepts immutable raw bytes. It does not accept a
caller-created `VerifiedProgram` or use an ambient fallback. Its accepted
program scope is primitive v1–v9 with scalar public objects and the original
B3 bounds. Nominal inputs, public borrowed-byte exports, automatic shared
output and other targets remain separate explicit profiles.

Run the actual component controls against the freshly built manifest and retain
their raw products with `HIA_PRIMITIVE_COMPONENT_EVIDENCE`. The optional
`HIA_PRIMITIVE_COMPONENT_TRACE_RECEIPT` selects an original remote trace only
when it binds the same executable, submitted bytes and actual output; the
original report and trace bytes are verified again.

```sh
HEPTA_HIA_PRIMITIVE_COMPONENT_MANIFEST=/new/private/component/manifest.json \
HEPTA_HIA_PRIMITIVE_COMPONENT_COMPILER=/absolute/path/to/B3.image.bin \
HIA_PRIMITIVE_COMPONENT_EVIDENCE=/new/private/qualification \
python -B -m unittest tests.test_hia_primitive_program_selfhost -v
```

## Remaining production integration

The component is not in the current default native source authority or release
product table. Its two new HIA sources, complete fixed-transport declaration,
adapter and build support need an explicit complete source/profile successor.
The native release owner needs actual recipe/product registration and installed
command routing. Fresh matching source construction, cold replay, distribution
installation and whole Worker qualification must follow that integration.
None of those results is supplied by this component report or by the retained
8e wheel's separate successful artifact installation readback.

All failed attempts remain in the evidence inventory: the first oversized pack
transport, the first multi-export ordering defect, and the first test run's
local ptrace and mock-alias failures. The final tests use the corrected native
sources, original observer bounds and a genuine remote trace of the exact
produced container.
