# Exact pure binary64 add/sub: Linux AArch64 emulated execution

Independent additive actual guest evidence for exact Hepta #1618
`28a9dccc03e08b52e19c42bedc703e229663528f`, tree
`c5a2bb7c21e8d523974e17dd1ed25e6d76376f1b`.
Original compiler/source pin remains clean Hepta #1549. The original
#1618 pure integer HIA add/sub program and all special/nearest-even
semantics are unchanged. Stock re-emission of its exact AArch64 object
matches the original previously unexecuted archive member, 7,536 bytes
SHA-256 `ef81cbb64d8a5b9bdcb58e0b5d42e43b481fb24a9c661e5a0b85058e0341464d`.

The original independent Rust reference executable is re-run on exactly
the same 285,036 pair inputs. Entire actual Rust input and output hashes
match original #1618; the independent exact signed-integer oracle is
also re-run. Packed original x64/Rust rows 9,121,152 bytes have exact
SHA-256 `52190e9e13b9345a1a20739ff3c172891983155834234782b06df00b66407243`.
No new simulated expected output is substituted.

A bounded separate ordinary C observer is compiled and statically linked
using the existing verified official Debian cross GCC 14.2 toolchain
with the original HIA machine object. All ten package payload and actual
compiler/linker/libc/libgcc/QEMU pins are independently rehashed. The
original code is not compiled by GCC. No download or system installation.
Independent ELF parsing verifies eight exact original function spans and
all 14 CALL26 relocations (8 internal and 6 uninvoked abort failure-stub
relocations), with all nonrelocation bytes exact. Linked executable has
no RWX segment and nonexecuting stack. Two actual malformed linked
byte/target controls refuse before mutation execution.

**Actual capped QEMU Linux AArch64 guest on x86-64 host**:
285,036 rows / **570,072 actual AArch64 scalar machine calls**, all add
and sub results bit-for-bit exact against both references. Entire actual
loaded 6,172-byte linked HIA text equals linked ELF bytes before and
after calls (SHA-256 `7a87b701c95772c8ee64c69f55aab279f71c04f5657da32302eed53b7abef227`).
The actual guest verifies original caps before readiness, actual host
limits are checked before allowing calls:

```text
READY exact guest caps
PASS rows=285036 native_calls=570072 full_loaded_text_equal=1
```

QEMU 10.0.13 official Debian user mode, actual exit 0, stderr 0.
CPU limit 30 seconds, address space 256 MiB, stack 8 MiB, FD 32,
file limit 16 MiB, core dumps zero. This confirms actual emulated ARM64
instruction behavior for the finite corpus, not physical ARM validation,
performance/latency, typed FP ABI, general formal ISA proof, installed
provider, owner/service or production delivery.

Reproduce with exact clean #1549 source, immutable #1618 Git evidence
objects, exact #1618 separately compiled Rust reference executable and
existing verified Debian toolcache:

```sh
python3 -I -B qualify_a64.py --hepta <exact-clean-Hepta-1549> \
  --full-experiment <original-1618-evidence-directory> \
  --reference <original-1618-Rust-reference-executable> \
  --toolcache <verified-Debian-toolcache-root> \
  --output <fresh-external-output>
```

Only compact actual report and independent observer sources are added;
the original HIA object is already preserved unchanged by #1618.
