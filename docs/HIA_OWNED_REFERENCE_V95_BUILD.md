# Explicit v95 owned-reference CLI build

`tools/build_hia_owned_reference_cli.py` connects the retained owned-reference
HIA and syscall adapter to the existing source-built v95 compiler reader. It is
a source-checkout build route, not a replacement for the default CLI, installed
resources, Store admission, or release qualification.

The builder requires four explicit inputs: `--output`, `--compiler`,
`--cold-report`, and `--v95-compiler-directory`. The compiler and cold report
are the current complete cold B3 pair. The v95 directory must contain the
original G0/G1/G2/G3 producer evidence accepted by
`tools/hia_store_v95_compiler.py::admit`. The builder never rebuilds a missing
producer, selects a cached historical executable, or falls back to the current
bare-entry compiler.

## Source and producer chain

The original reader requires the complete current source map to equal the
outer and nested cold source maps. It captures the actual named B1/B2/B3 bytes,
all four v95 input/output/request/stdout/stderr/receipt/image records, and the
canonical build report. G1, G2, and G3 must be identical complete byte arrays.
The explicit selection rereads that reader before and after build stages;
constructing a Python selection value does not replace admission.

| Bound input | Exact identity |
| --- | --- |
| Complete v95 HIA source | `examples/hia_bootstrap/agent_store_compiler_v95.hepta`, 474,960 bytes |
| HIA source SHA-256 | `4280fe2c1b14ee1345e92dd55927b5f4dc2cca35f34da02cca85832151a61359` |
| Historical source Git blob | `d798af72bcb3614b871c940291a3ff0407216927` |
| Actual source-built G3 | 641,344 bytes |
| G3 SHA-256 | `acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9` |

The five original experiment readers are part of `SOURCE_FILES`, alongside the
new builder, observer and regression test. The complete source contract remains
the authority. The descriptor additionally names an exact 29-file reader/build
subset; the disposable child checks those actual bytes without importing any
HIA compiler module. The parent performs original producer admission. Neither
layer recreates old cold process/inode custody or replays its export directory.

## Separate fixed ABI

The existing `compiler_function_observation=True` continues to mean the current
bare-entry compiler observation. The owned-reference builder uses the separate
`owned_reference_v95_compiler` argument and the closed descriptor
`hepta.hia.owned-reference-v95-observation.v1`. Arbitrary workspace offsets,
caller-provided layouts, and simultaneous observation profiles are refused.

Both transports retain the complete 1 MiB workspace, original request and output
bytes. The parent compares every function table row with the actual parsed
source order. Each recorded start must point to the full original v95 guard,
including all stack probes and the saved remaining budget; it is never advanced
to a later bare `rbp` prologue.

| Private ABI field | Fixed requirement |
| --- | --- |
| Function ordinal | `f3`, record `4096 + 3 * 320` |
| Parameters | one `readbuf`, six `mutbuf` |
| Result | one `u32` |
| Frame | `(variables + 2) * 16 + 640` |
| Packed charge | `((frame_bytes + 16) << 9) \| 1` |
| Call budget | depth 256, stack 6 MiB, packed `0xc0000100` |
| Workspace/output | unchanged 1 MiB each |

The real builder performs the original three stages: compile the owned source,
compile the retained packer, and run that packer on the image plus the observed
private entry. The original per-call wall limit remains 20 seconds and CPU
limit remains 10 seconds. The existing adapter-binding reader checks the
retained assembly source; publication independently checks the ELF envelope,
both application relocations, the exact private-call budget, full application
bytes, and unchanged compiler/source inputs. No no-op release context is used.

## Validation scope

The new source tests use original fixed ABI byte fixtures, complete workspace
data, the actual source parser, and original invalid-cold rejection. A builder
`--help` child uses the ordinary 30-second entrypoint bound with opaque inherited
environment. Those tests do not execute a compiler image, ELF, private entry,
VM, assembler, Lean solver, or a successful current-cold/v95 admission.

Source tests alone do not establish that a matching current cold or G3 producer
exists for a changed tree. Actual native compilation, CLI behavior, retained
state, install/platform compatibility and release qualification remain separate
gates. This source integration does not turn an earlier result into a result for
a new commit and does not change any previously stopped execution gate.
