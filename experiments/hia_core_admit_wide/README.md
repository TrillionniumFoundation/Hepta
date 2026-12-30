# Wider native HIA Core admission

[The build](build.sh) makes two standalone Linux x86-64 commands.
Each reads one raw JSON Core document from stdin, takes no arguments
and reports the decision by exit status only. There is no schema
conversion, fallback or payload execution. Neither the host verifier
nor a host assembler, compiler or linker participates in admission or
machine code emission. This is an opt-in experiment.

## Use

From a trusted checkout use the original pinned HIA compiler or the
installed [unified launcher](../hia_unified_x64/README.md). Set `HIA`
to the absolute path of one of the two registered inputs.

| Build input | SHA-256 |
|---|---|
| HIA compiler | `763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60` |
| Installed `hia-x64` | `f7cf410f37e742b1597c956464b2ee1c65693f922b8a02d30afa981e5db09c74` |

~~~sh
set -eu
d=experiments/hia_core_admit_wide
base=$(mktemp -d)
bash "$d/build.sh" . "$HIA" "$base/wide"
bin="$base/wide/bin"
(cd "$bin" && sha256sum --check --strict commands.sha256)
"$bin/admit4" < tests/fixtures/hia_payload_bound/legacy_core.core.hepta
~~~

For a larger state allowance explicitly select `admit8` instead.
Both commands have the same 1 MiB input ceiling. A 1,048,577th byte
is a refusal even when the first 1 MiB is valid. A caller must require
status zero and empty output before continuing.

| Status | Meaning |
|---:|---|
| 0 | Accepted |
| 2 | Malformed document or rejected Core policy |
| 3 | Input, decoder or workspace limit, including ABI refusal |
| 4 | System error |
| 64 | Unexpected argument |

## What changed

The frozen [admission source](../../examples/hia_bootstrap/core_admission.hepta)
uses the second buffer as private verifier state and the third as the
decoder arena. The installed `admit` gives each 1 MiB. Recompiling it
with `exec-wide` gives the third 3 MiB while leaving the second at
1 MiB. Both return 3 on the 143,935-byte
[legacy fixture](../../tests/fixtures/hia_payload_bound/legacy_core.core.hepta)
and its schema-only v8 variant. Both inputs have 14,763 JSON value
nodes. The admission body's state requirement for `N` value nodes is
`128 + 24 * next_power_of_two(4*N) + 4096*40 + 120*N` bytes.
This gives 3,508,392 bytes for each fixture.

Two source patches specialize `f107` of the existing
[HIA executable emitter](../hia_wide_direct/wide.hepta).
[The first](state4.patch) changes the packed literals for mapping size,
state length, arena offset and arena length. State begins at offset
1 MiB. The arena follows the state without overlap. The remaining edits
route `0xfffffffd` and `0xfffffffe` to exit 3 and all other nonzero
Core results to exit 2. Setting the comparison at file offset `0x19c`
to zero prevents the generic byte-output loop from writing private
state. [The second](state8.patch) changes only the three packed constants
for the larger layout. Neither patch edits a compiled image.

| Command | Input | State | Arena | Total mapping | State node ceiling |
|---|---:|---:|---:|---:|---:|
| `admit4` | 1 MiB | 4 MiB | 4 MiB | 9 MiB | 16,384 |
| `admit8` | 1 MiB | 8 MiB | 8 MiB | 17 MiB | 32,768 |

The Bash build applies the pinned HIA source patches, selects the
`selfhost_exec` module name, invokes HIA commands and checks digests.
The seed route first builds the existing HIA shim. The launcher route
uses `exec-wide`. HIA generates the specialized emitters and both final
executables. Their complete 516,444-byte code bodies following the
542-byte entry prefix must equal the separately emitted flat image.
[The checksums](commands.sha256) bind the complete commands. Both
build routes produced identical files. Only the two validators and
the checksum file are installed in `bin`.

## Validation

Use an independent new output directory to build test controls. Python
only prepares sample data, inspects the entry layout and checks process
results. No Python module from the host compiler is imported.

~~~sh
bash "$d/build.sh" . "$HIA" "$base/test" --controls
python3 -IB "$d/check.py" . "$base/test" > "$base/observed.json"
cmp "$base/observed.json" "$d/result.json"
~~~

[The replay](check.py) pins all products before running any of them,
checks the actual entry operands and body bytes, and repeats the file
checks afterward. Test-only `validation/` holds the two prior entries,
the flat body and a separate comparison command produced by the
[upstream HIA packer](../../examples/hia_bootstrap/core_admission_cli_packer.hepta).
That large command uses the same verifier body and a different fixed
ELF entry with a larger input allowance. It sees only test documents
at most 1 MiB and is never called by either new command. It provides a
capacity control and shares the underlying language policy.

[The retained observations](result.json) contain 65 subprocess calls
on 21 cases per build route. Both runs agreed byte for byte. The new
commands accepted the exact legacy document, its explicitly constructed
v8 spelling and the latter padded with whitespace to exactly 1 MiB.
They rejected unsupported schema, invalid SSA, unknown operation, missing
effects, missing owner drop, missing loan end, malformed JSON, invalid
UTF-8, excess bytes and unexpected arguments. All streams were empty.
The only schema edit in these two positive fixtures occurs in the test
generator.

| Generated valid chain nodes | Required state bytes | `admit4` | `admit8` | Large comparison |
|---:|---:|---:|---:|---:|
| 16,384 | 3,702,912 | 0 | 0 | 0 |
| 16,385 | 5,275,896 | 3 | 0 | 0 |
| 32,768 | 7,241,856 | 3 | 0 | 0 |
| 32,769 | 10,387,704 | 3 | 3 | 0 |

These are measured state boundaries. All other decoder, schema and
resource constraints still apply. Admission alone establishes no
machine code generation, execution or proof for the admitted document.
Automatic promotion and production configuration remain unchanged.
