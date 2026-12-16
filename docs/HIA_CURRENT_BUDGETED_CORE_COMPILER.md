# Current complete-Core compiler component

This is the separately named `hia.current-budgeted-core-compiler.v1-linux-x86_64`
consumer of the existing complete current-Core module build. It adds an ordinary
compiler calling interface. It changes no old image role, loader, installed
entry, object author, linker author, capacity or source acceptance profile.

## The selected source and actual build

The compiler source remains the complete 477,114-byte `selfhost.hepta`, Git blob
`939ff2b759465793faab3d48725ef51a84fb9028`. The complete source/resource admission,
deterministic 63/64 function partition, actual import interfaces, two objects and
the existing linked payload stay separate inputs. Selection reads the original
seven phase records and output inventory and checks that its two objects and
payload are those original outputs. These are content and provenance checks;
they are not a proof of compiler implementation correctness.

The normal `prepare_hia_current_budgeted_core_compiler.py` entry captures these
existing inputs and writes a manifest. It performs no object build or code
mapping. Its caller supplies `--build-root` and a new `--output` path. There is no
implicit native selection, environment-selected image or default installation.
The resulting manifest must be selected by its complete external SHA256.

`CurrentCoreCompilerSelection` repeats complete source/request admission,
retains the manifest and all selected input files, and checks their current
physical identities before and after use. Its construction is data-only. Old
physical observations inside the original construction reports remain
historical records; they are not claimed to be current mapping identities.

## Actual ABI

The current source's f0 interface is preserved completely: three parameters
named `v0`, `v1`, `v2`, types `readbuf`, `mutbuf`, `mutbuf`, one u32 result, and
read/write/trap effects. The linked descriptor must name the existing 18-byte
public wrapper. That wrapper is called through two pointer arguments:

| Region | Physical representation | Ownership in this caller |
| --- | --- | --- |
| Arguments | Three 16-byte `{pointer, length}` slots | Private 48-byte allocation |
| Input source | Complete HIA assembly text | Private copied input, checked unchanged |
| Output | Original 1 MiB capacity, initially `0xa5` | Private mutable allocation |
| Workspace | Original 1 MiB capacity, initially zero | Private mutable allocation |
| Result | Complete 16-byte slot; native ret writes the first eight bytes | Private allocation; reserved word retained |

The wrapper's ABI status is distinct from the Core u32 result. The observation
retains the full return slot, original and final argument slots, complete input,
output and workspace. It rejects a nonzero ABI status, a u32 value with nonzero
upper bits in its physical 64-bit write, or a changed reserved result word.
Application refusal and capacity refusal retain the same byte observations.
They do not become successful empty output. A successful result must fit the
original output capacity and leave the remaining output bytes unchanged.
The last complete returned byte observation remains available even if the final
file observation fails. A final observation error does not replace an earlier
exception. Calls and mapping closure use one nonblocking lock, so a second
caller cannot close the executable mapping while the first call is active.

The old six-register, three-buffer flat-image calling convention is not reused
by changing a function-pointer type on an old selected image. This component
has its own source/request/objects/payload selection and descriptor check. Its
memory mapping uses the existing `_mapping_mprotect` owner: private RW copy,
then RX, with no RWX stage. It uses the descriptor's checked public wrapper
offset. The ELF OS entry stays UD2 and is not replaced or called.

`NativeCurrentCoreCompiler` belongs in the existing bounded component child;
the ordinary observation uses its original 30-second work deadline and 3+3
second process-group cleanup. This class is not an execution sandbox for
untrusted native files. Existing caller-side source and image custody remain
part of the trusted implementation boundary. `executed_python_code_attested`
remains false.

## Precise budget description

The emitter stores the maximum allocated **zero-based dense SSA index** in
`fb+40`. Its frame is

`(maximum_allocated_ssa_index + 2) * 16 + 640`.

This is not the numeric suffix of an original source name and is not the count
of distinct slots. In the current original source f15 has 17 distinct names,
therefore maximum allocated index 16 and frame 928 bytes; f37 has four slots,
index 3 and frame 720 bytes. The separate old word-profile description is left
unchanged. This consumer explicitly describes the actual current emitter and
does not alter the emitted instructions or its bounds.

Only the existing public wrapper initializes RDX. Internal calls pass the
caller's saved, already-debited remainder, and each callee checks and subtracts
its own `frame + 16` charge before user-memory effects. The preserved f45 self
call remains an ordinary debit-bearing recursive call. RDX limits active call
depth and stack bytes. It is not a bound on loop iterations or total execution
steps. The normal outer process owner supplies the time boundary.

## Positive semantic acceptance and remaining boundary

The first planned acceptance uses existing legal HIA source and original full
output. The original cold base journal retains the same complete compiler
source and three actual self-compilation outputs of 650,214 bytes, SHA256
`66494bfb1bd0824bf956e25c387d1cd38950a1b26445de92b685f07293dfdb9a`.
The raw source, result bytes and producer receipts must be checked independently
before they are used as a reference. A successful equality check would show that
this modular compiler produced that particular complete output. It would not
prove all-input compiler equivalence, language-wide memory safety, complete
self-hosting, or a chain from a formal ISA model to loaded machine bytes.

The eight controls here are source/data checks with actual construction inputs.
They do not map an image or call an entry. The linked compiler's first ordinary
semantic invocation must be separately observed. Output machine code is kept
as data; no generated program, standalone installed-entry fixture or old
installation chain is executed by this profile.
