# Direct Windows x64 scalar object profile

`hepta.hia_windows_x64_scalar.emit_windows_x64_scalar_object` is an explicit
hosted producer for immutable Windows x64 COFF objects. It checks current HIA
Core and emits its own x64 instruction bytes and COFF records. Production
emission invokes no C compiler, LLVM, external assembler or linker.

The default Linux native route and existing platform gates are unchanged. This
new entry returns bytes; it does not publish a file, load an executable, select
an MCP producer or claim a self-hosted backend. A caller must not reuse the
POSIX-only artifact publication helper as evidence of safe Windows publication.

## Supported source and machine contract

| Property | Explicit scope |
| --- | --- |
| Target | `x86_64-pc-windows-msvc` |
| Profile | `hepta.hia.program.windows-x64-scalar-object-hosted.v1` |
| Core | Explicit primitive `hepta.hia.program.v8`, reverified |
| Shape | One ordinary public function, one block, one returned scalar |
| Types | `u8`, `u32`, `u64`, including mixed parameter widths |
| Parameters | Zero through six; four register parameters and at most two stack parameters |
| Operations | At most 64; `const`, `int.add.wrap`, `int.sub.wrap`, `int.mul.wrap` |
| Effects | None; no calls, allocations, pointers, foreign buffers, FP/SIMD or machine plans |
| Register writes | Volatile `RAX` and `R10`; `RSP` has one fixed prolog allocation and matching epilog |
| Stack | Eight-byte SSA slots; body alignment 16 bytes; frame 8–568 bytes |
| Object | One export; no imports; `.text`, `.xdata`, `.pdata`; three unwind RVA relocations |
| Output | Immutable in-memory bytes with Core/input/source snapshot identities |

Unsupported current Core, selected native owners, source drift, wrong targets
and export/import mismatches are rejected. No fallback path silently changes
the selected profile. Parameter high bits are normalized to the declared
unsigned width; wrapping arithmetic and the result use the same width.

Microsoft x64 uses `RCX`, `RDX`, `R8` and `R9` for the first four scalar integer
parameters. Parameters five and six are read beyond the return address and
32-byte caller shadow store. This differs from the existing SysV x64 lowering,
so the Windows lowering is a separate implementation. See Microsoft's
[x64 calling convention](https://learn.microsoft.com/en-us/cpp/build/x64-calling-convention?view=msvc-170).

The function allocates stack space even though it makes no calls. Its COFF
object therefore carries an actual `RUNTIME_FUNCTION` and version-one unwind
record, using `UWOP_ALLOC_SMALL` or `UWOP_ALLOC_LARGE` as appropriate. Three
`IMAGE_REL_AMD64_ADDR32NB` relocations bind the function start, end and unwind
address. The records follow Microsoft's [x64 exception handling](https://learn.microsoft.com/en-us/cpp/build/exception-handling-x64?view=msvc-170)
and [PE/COFF specification](https://learn.microsoft.com/en-us/windows/win32/debug/pe-format).

## API example

```python
from hepta.hia_program import verify_program
from hepta.hia_windows_x64_scalar import emit_windows_x64_scalar_object

image = emit_windows_x64_scalar_object(verify_program(core_document))
coff_bytes = image.object_bytes
assert image.target == "x86_64-pc-windows-msvc"
```

`core_document` must meet the table above. Returning bytes gives the caller no
execution or publication authority. `windows_x64_scalar_object_profile()` is
detached discovery data; it keeps `self_hosted`, `mcp_producer_available`,
`backend_refinement_proved`, `native_execution_established` and
`whole_native_delivery_qualified` false, regardless of local observations.

Ordinary hosted imports on a host without POSIX descriptor capabilities retain
no trusted loaded-source records. Explicit loaded-source/checker identity
requests still fail as unsupported, and native Capture I/O still requires its
original POSIX capabilities. This separation fixes the original Windows import
failure without substituting ordinary file hashes for source trust. The hosted
object's file snapshot does not prove correspondence to executing Python code.

## Independent observations and their limits

The new `hia-windows-scalar.yml` workflow has separate Linux and Windows jobs.
It adds a gate and leaves all original Linux, ARM64 and Mac gates intact. Each
job binds the actual clean checkout commit, retains original process logs and
generated artifacts, and keeps the qualifier's 90-second whole budget.

The workload has 38 functions. It retains the original 868 portable scalar
cases, adds all arities and widths, maximum frames, mixed widths and dirty high
bits, and executes 1,942 cases through each of two callers:

1. A compiler-generated ABI call: GCC `ms_abi` on Linux, native MSVC on Windows.
2. A register observer that checks stack restoration, all eight nonvolatile
   integer registers and XMM6–XMM15. Eighteen deliberately corrupt functions
   must fail this observer before HIA subjects are accepted.

The Linux job independently decodes COFF records, checks real instruction
execution, and exercises the Microsoft calling convention on x64 hardware.
Those observations do not establish Windows PE loading or Windows unwinding.

The Windows job links the **already emitted HIA objects** into its C test
observer. MSVC and MASM build the observer only. It compares every loaded HIA
function byte to the emitted text, checks read-execute image pages, obtains
the operating system's actual function-table entry, and compares its unwind
bytes. It calls `RtlVirtualUnwind` at the function entry, body, epilog start and
return instruction: 152 contexts in total. See Microsoft's
[RtlLookupFunctionEntry](https://learn.microsoft.com/en-us/windows/win32/api/winnt/nf-winnt-rtllookupfunctionentry)
and [RtlVirtualUnwind](https://learn.microsoft.com/en-us/windows/win32/api/winnt/nf-winnt-rtlvirtualunwind).

Run an observation from an exact clean checkout with an output directory that
does not yet exist and is outside the checkout:

```sh
python -B -m tools.qualify_hia_windows_x64_scalar \
  --mode linux-ms-abi-observer \
  --expected-commit FULL_REVIEWED_COMMIT_SHA \
  --output /absolute/new/evidence-directory
```

On actual Windows x64, select `--mode windows-x64-native` from an MSVC x64
developer environment. Host checks reject substituted platforms. A workflow
definition is a runnable gate, not evidence that it has passed: use the exact
run's original terminal and artifacts to establish its result.

## Independent finite translation validation

Every emitted object is passed to
`hepta.hia_windows_x64_scalar_verify.verify_windows_x64_scalar_object` before
the producer returns it. The checker accepts admitted Core plus actual COFF
bytes. It never calls the emitter, instruction encoder or object writer.

The checker parses the function's export, section boundaries, relocation
targets and actual unwind bytes. It decodes every instruction in the finite
integer subset, requires one aligned allocation and matching stack restoration,
and rejects calls, branches, system calls, SIMD writes and nonvolatile register
writes. Every explicit memory read must name an initialized local word or the
exact declared fifth/sixth parameter slot. Every write must fit within the local
frame. The return instruction is the sole implicit return-address read; the
checker assumes a valid ABI caller and does not treat that address as an
ordinary readable/writable local.

A bounded symbolic DAG models the admitted Core and decoded arithmetic.
Masking commutes with wrapping add/subtract/multiply modulo a power of two;
the checker uses that identity when comparing the returned expressions. DAG
equality is a sufficient condition for this finite translation relation. It can
also accept an actual candidate that removes redundant early normalization
while preserving the declared final result. It can refuse mathematically
equivalent programs outside its normal form or instruction domain.

Width normalization is memoized by `(width, node)` within one validation only.
The cache is bounded by the two narrowing widths and the existing node limit;
it never carries results between objects or Core inputs. This prevents a
reused expression DAG from causing exponential repeated traversal when a
candidate removes intermediate normalizations. The regression checks actual
64-operation COFF candidates at both narrow widths and still rejects a final
arithmetic change with a concrete scalar counterexample.

The immutable receipt binds Core, input, object, text, export, frame and checked
instruction/access/node counts. Mutation controls alter instructions, input
registers, constants, frame size, unwind records, relocations, stack offsets
and result widths; those broken candidates must fail. The producer cannot
silently return an object after a validation refusal.

This is translation validation implemented by an independently structured
decoder and symbolic checker. It is not a mechanically verified proof of the
decoder, current Core admission checker, Python runtime, instruction-set model,
operating system or hardware. It does not grant a PE loader proof, execution
permission, arbitrary-code equivalence, or any existing qualification flag.

## Remaining Windows delivery work

This bounded hosted object producer does not close general native Windows
Core, structured source intake, a self-hosted Win64 emitter, safe persistent
Windows publication, a PE linker/loader, operating-system effect semantics,
MCP adoption, package installation or distribution. Native observations also
do not prove the loaded Python implementation corresponds to a formal model,
establish backend refinement, exhaust the unsigned input domain, or justify
absolute safety or performance superiority. Those boundaries remain explicit
instead of changing qualification flags after finite tests.
