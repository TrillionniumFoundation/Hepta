# Emit through a checked private backend bundle

`emit_hia_core_private_backend.py` is an explicit consumer of the ordinary
current-Core private bundle. Each invocation selects one pinned assembler,
module producer, or linker entry and makes one bounded owned native call.
It accepts file data and returns an artifact with complete local process
records. It does not execute the new artifact or change the existing defaults.

For ordinary HIA assembly text:

```sh
python -I -S -B tools/emit_hia_core_private_backend.py \
  --bundle /absolute/path/to/bundle \
  --operation assemble \
  --input examples/hia_bootstrap/private_backend_agent_math.hepta \
  --check-inputs

python -I -S -B tools/emit_hia_core_private_backend.py \
  --bundle /absolute/path/to/bundle \
  --operation assemble \
  --input examples/hia_bootstrap/private_backend_agent_math.hepta \
  --output /absolute/path/to/new-emit-directory
```

`--check-inputs` reads the complete pinned bundle and input representations,
then returns `INPUTS_CHECKED_DATA_ONLY` without starting a native target or
creating an output directory. Assembly syntax and semantics are admitted by
the native Core during actual emission; the data preflight checks the source
envelope and does not claim full language verification.

| Operation | Input | Additional input | Native entry |
| --- | --- | --- | --- |
| `assemble` | HIA assembly text, at most 1 MiB | None | Private current Core |
| `object` | Complete HIACPR01 source module packet, at most 1 MiB | None | Private HIA module producer |
| `link` | Complete HIACPL01 link frame, at most 8 MiB | One `--module-packet` for each object, in the same order | Private HIA module linker |

The link source-packet collection retains the existing eight MiB aggregate
bound. The consumer checks the count before reading any supplied packet and
checks the remaining byte allowance before opening each packet payload.

The `object` path checks the complete source packet before emission and checks
the resulting HCP1 object against that packet. The `link` path checks all
embedded objects against their complete source packets, resolves the full
typed entry and imports as data, and checks the resulting private image against
all original source/object/link inputs. A link invocation looks like:

```sh
python -I -S -B tools/emit_hia_core_private_backend.py \
  --bundle /absolute/path/to/backend-bundle \
  --operation link \
  --input /absolute/path/to/program.link-packet \
  --module-packet /absolute/path/to/library.source-packet \
  --module-packet /absolute/path/to/entry.source-packet \
  --output /absolute/path/to/new-link-directory
```

The command requires Linux x86-64, Python 3.11 or newer, a new output directory,
and at least 64 MiB of free space for complete retained records. It refuses
arbitrary executable substitutions, pointer arguments, changed source pins,
symbolic input paths, mismatched module packets, and existing output paths.
There is no fallback to a different compiler or an installed default backend.

The unchanged owner gives the single call 20 seconds for work and 3 seconds
for cleanup. The unchanged disposable child retains 10 CPU seconds, 256 MiB
address space, and 8 MiB stack. Core and producer calls retain their 1 MiB
input/output/workspace profile; the separate linker retains 8 MiB input/output
and 16 MiB workspace. Failures retain the original streams and buffers and are
not automatically retried.

The adapter owns the actual input, output and workspace buffers. It initializes
the outer packed budget once and supplies RDI logical slots, RSI result storage,
and RDX remaining budget to the decoded private entry. It reads RSI slot zero
and ignores RAX. Immediately before that call, the existing positive-call
helper independently checks the complete compiler image/object/link/source
relationship again. No user-supplied pointer or executable entry is accepted.

On success, `artifact.bin` contains the native result and `EMIT_RESULT.json`
describes its identity and representation checks. `records/` retains every
request, owner receipt, process stream, full output and workspace, plus the
postflight input identities. For assembly output, equality to a separate
reference in a smoke control establishes a specific regression result; this
consumer does not independently prove arbitrary source-to-ISA semantics.

The result keeps `new_artifact_execution_authorized: false`. The compiled
program requires its own explicit execution decision and owned adapter. This
interface is a file-based bridge for eventual catalog or Worker tools; it
does not itself install those integrations, prove arbitrary pointer ownership,
or qualify other architectures or the complete release.
