# Build the current Core private backend

The explicit `build_hia_core_private_backend.py` command builds the current
127-function Core, its HIA module object producer, and its HIA module linker
as callable Linux x86-64 private images. It uses the existing 28-operation
module profile. It does not change the ordinary `hia_emit` or `run` defaults.

Run the command from a checkout containing the matching source profile:

```sh
python -I -S -B tools/build_hia_core_private_backend.py \
  --seed /absolute/path/to/current-compiler.flat \
  --check-inputs

python -I -S -B tools/build_hia_core_private_backend.py \
  --seed /absolute/path/to/current-compiler.flat \
  --output /absolute/path/to/new-build-directory
```

The seed must be the exact retained 650,904-byte compiler with SHA256
`ec1517bb81ae24c2d562ab7a7639127e213ce01b85b05a01cf7e2c290be4e15d`.
The command does not download or accept a different executable. A seed must
come from a separately established trusted bootstrap; matching the pin does
not prove that the historical bootstrap was mathematically correct.

`--check-inputs` reads the complete seed and ten source dependencies, generates
all four module packets, and checks their interfaces and exact expected bytes.
It makes no native call and creates no output directory. An optional `--output`
also checks that the proposed directory is new and has enough available space.

The native build requires Linux x86-64, Python 3.11 or newer, and at least
192 MiB free for complete retained process observations. It creates a new
directory and refuses an existing directory, altered source/profile/seed,
symbolic input paths, or an unsupported platform. Source and seed identities
are checked before every call and again after the build. No failed call is
retried automatically.

## What the build executes

The command makes exactly ten successful native calls for a successful build:

| Calls | Work |
| --- | --- |
| 1–2 | The pinned compiler emits the HIA object producer and linker |
| 3–6 | The producer emits Core library, Core entry, producer, and linker objects |
| 7–9 | The linker creates the Core, producer, and linker private images |
| 10 | The linked private Core rebuilds the complete starting compiler |

Every resulting artifact must match this profile's previously observed full
hash and size. Independent readers validate each complete object and each
link/image relationship. The final private call repeats that full relationship
validation immediately before execution. The rebuilt flat compiler must equal
the complete seed bytes.

The existing process owner remains unchanged: each target has 20 seconds of
work and 3 seconds of cleanup. The disposable native child retains its
10-second CPU, 256 MiB address-space, and 8 MiB stack limits. Compiler calls
retain 1 MiB input/output/workspace; the separate linker retains its existing
8 MiB input/output and 16 MiB workspace. The Python build code frames packets,
checks data, and copies completed products. HIA code emits instructions and
performs relocation; no Python instruction emitter or system linker is used.

## The resulting bundle

A successful output contains:

| Path | Purpose |
| --- | --- |
| `bundle/manifest.json` | Relative paths, complete identities, entry signatures, and link dependencies |
| `bundle/images/` | Callable Core, module producer, and module linker images |
| `bundle/objects/` | The four native module objects |
| `bundle/packets/` | Complete source packets retaining every function body |
| `bundle/links/` | Complete object/link inputs for independent image verification |
| `bundle/bootstrap/` | Producer/linker flat images and the reproduced starting compiler |
| `BUILD_RESULT.json` | Compact outcome of this build invocation |
| `records/` | Complete local process, request, output, workspace, and owner records |

The portable bundle manifest is written last, after the complete postflight.
An incomplete output without that manifest is not a successful build. Retain
the local records for review; they are not a public source artifact.

These images have an ELF process entry that executes UD2. They are **private
ABI products**, not standalone SysV programs or six-argument flat entry points.
Their appended `HIACPAB1` descriptor names the actual private entry: RDI points
to 16-byte argument slots, RSI points to result storage, and RDX contains the
remaining packed stack/depth budget. The owner initializes that budget once;
private calls preserve its current value. RAX is not the result convention.
Consumers must validate the full retained object/link/source relationship and
use an owner adapter that supplies these three registers and retained buffers.

The existing qualification controls exercise the bounded native module cycle
and intentional traps. This build command provides a reproducible source-tree
entry for that fixed profile. Its bundle does not itself prove complete
source-to-ISA refinement, arbitrary pointer authority, whole-tree release
readiness, other architectures, or universal performance superiority.
Catalog and Worker consumption of this explicit private bundle remains a
separate integration step.
