# Checking the linked static entry, call and exit paths

[The native replay](COLD_STATIC.md) produced 192 distinct Linux x86-64
ET_EXEC files. This separate checker reconstructs the files with the
Core VM, compares each file digest with that replay and decodes the final
instructions independently. It never executes the generated machine code.

## Claim

For the admitted images, under the machine and environment assumptions
below, execution reaches the Linux exit syscall. Both calls obey the
stated System V stack and argument conditions. The leaf returns the
unsigned comparison and selection result specified by its original Core.
The zero-argument caller compares the entire 32-bit result with the
expected word. The exit argument is 65 for equality and 64 otherwise.

The checker additionally proves this relation for arbitrary unsigned
32-bit operands and expected word **in the same decoded instruction
sequences**, by treating three immediate fields as parameters. The
actual corpus uses only 45 and 0x8000002d in these fields. The extension
does not establish how a writer or linker would process other inputs.

## How the evidence is bound

1. [static_images.py](static_images.py) checks the reviewed fixture hashes,
   independently assembles the twelve two-operation Core programs and
   verifies their exact operations, types, argument order and Core identities.
   It evaluates the HIA encoder, both HIA object writers and the HIA
   static linker in a bounded Core VM. It checks the object identities and
   the SHA-256 of each full 4,096-byte final file. The pinned inventory is
   the compact sorted JSON projection from each request string to its
   ordered list of executable digests. This binds all 192 files without
   depending on a particular version of the native experiment driver.
2. [static_x64.py](static_x64.py) reads the ELF and program headers,
   starts at the linked entry address and follows the signed rel32
   displacements. It decodes the supported instructions, requires distinct
   live ranges, and checks segment permissions and zero padding. The
   native replay's binding helper and its recorded code offsets are
   outside this decoder.
3. [prove_static.py](prove_static.py) groups images by Core and object
   order, producing 24 groups. Each group must contain all eight triples
   of input and expected words. Its decoded addresses, destinations,
   conditions and all operands except the three immediates must agree
   throughout. It then symbolically evaluates the shared sequence and
   substitutes all eight concrete triples back into the exit expression.
   The checker requires the recorded match or mismatch outcome in each
   case. The subject digest in [the report](static-proof.json) covers
   the ordered list of file digest and checked exit status pairs for its
   group.

## Proof obligations

Each group has a satisfiable initial domain and six unsatisfiable searches
for disagreement. These 168 solver calls share several formulas across
layouts and programs, yielding 42 distinct solver inputs before mutation
controls. The [report](static-proof.json) records the SHA-256 of
each Z3 solver input as returned by `Solver.sexpr()`. The executable
checker regenerates these inputs. Reproduction requires the solver.

| Check | Required outcome |
| --- | --- |
| Calls and returns | Every predicted next PC matches. Each RET recovers the caller's actual continuation and pre-call RSP. |
| Stack and memory | Each push and read fits the stack region. An arbitrary monitored byte outside the two return slots keeps its original value. RSP returns to its aligned base. |
| ABI | RSP is 16-byte aligned before both calls. EDI and ESI convey the two zero-extended words. Both callees preserve RBP. |
| Leaf result | EAX and the cleared upper half agree with the Core relation and selection order. |
| Caller result | The entire returned word is checked against the expected immediate. |
| Linux exit | RAX contains syscall number 60 and RDI carries the exit value predicted from Core. |

The return model writes linked addresses to a byte array in little-endian
order and reads them back. It checks the proposed instruction trace at
each step. It never assumes that a RET goes to its intended address.
CMP supplies CF and ZF for the unsigned conditional moves. SETcc updates
AL alone, followed by zero extension. No admitted instruction writes RBX
or R12 through R15. Startup clears EBP before the two calls.

Nine changed programs have satisfiable disagreement conditions at the
reported witness. These include a weaker alignment mask, a missing stack
reservation, an overwritten argument, two incorrect stack restorations,
a reversed comparison condition, SETNE, an altered exit bias and a
different syscall number. Mutants are solver inputs only.

## Assumptions and limits

The model assumes ordinary execution in 64-bit user mode, a correctly
loaded immutable ELF image, an initial RSP in [0x402000, 2^47), and
24 writable bytes immediately below its 16-byte aligned base. It permits
arbitrary initial stack contents and initial register values. Linux exit
is treated as a terminal syscall. The checker assumes no asynchronous
interference, signal delivery, hardware failures, shadow-stack enforcement
or external changes to mappings. It covers the supported instructions
and flags used by this trace. It does not model timing, side channels
or kernel internals.

The trusted components include the Core admission rules, the input and
digest checks, the decoder and symbolic semantics, Python and Z3. This
result covers the listed static programs and their specified parameter
extension. It gives no general correctness theorem for B3, the linker,
other executable formats or arbitrary HIA programs.

## Reproduction

From the repository root, use Python 3.12 and z3-solver 4.15.4.0.

```sh
set -eu
d=experiments/hia_pair_select8
out=$(mktemp)
python -I -B "$d/test_prove_static.py" -v
python -I -B "$d/prove_static.py" > "$out"
cmp "$out" "$d/static-proof.json"
```

The focused tests cover both displacement directions, ELF and call
target changes, immediate field isolation, counterexamples, missing
subjects, relabelled images and a deliberately incorrect exit outcome.
The native replay's own receipt remains a record of that separate run.
