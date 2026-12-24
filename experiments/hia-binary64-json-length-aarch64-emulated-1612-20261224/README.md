# Exact finite binary64 serde JSON length: Linux AArch64 emulated execution

Additive diagnostic evidence on exact Hepta #1612
`ec6adf6493feac57e6d1ffa37a72270301ec51d5`, tree
`da67e1948100d435099522145a9ed08b8594f0b6`. Original stock HIA compiler
source remains exact clean #1549, not a changed or installed producer.
The existing #1612 AArch64 object was originally emitted but unexecuted.
Here it is freshly stock re-emitted and compared byte-for-byte to the
original exact archive member (32,080 bytes SHA-256
`e8fedc82b9da88c61387f564d325c3293a73483e57f71550f2030cdf3fe3f20b`).
The observed original source/Core hashes and all five exports are
unchanged.

The bounded ordinary C observer is compiled separately using the existing
verified official Debian GCC 14.2 cross toolchain and statically linked
against the original direct **HIA** ET_REL object (GCC does not compile
the HIA implementation). Rehash of all ten existing verified Debian
package payloads and exact QEMU/GCC/linker/libc/libgcc files succeeds.
No fetching, package installation, binfmt registration, device access or
owner/service activation is performed.

Independent link inspection verifies all 29 original function spans,
all nonrelocation text bytes and actual targets of **59 original
CALL26 relocations** (35 internal and 24 uninvoked abort failure-stub
relocations). Actual linked executable has no RWX load segment and
nonexecutable stack. Two independent malformed linked-image controls
(changed nonrelocation byte and changed CALL26 target) refuse; neither
mutated guest runs.

The exact original pinned Rust Value writer and private zmij observer
are re-executed on the original #1612 dataset. The actual Rust output
trace is byte-identical to its previous recorded pin:
3,612,762 bytes SHA-256
`131286cd0c3a927ef4de9680be8b41ddaa9ce283c92559a693ad800e43f4474b`.
All packed input+status/decomposition/count rows also match the prior
actual x86-64/independent Rust row digest (2,566,468 bytes):
`967ede7779612021a516451b0ff82b324f47efd6bebd70c2e75b0df62c754f5e`.

**Actual Linux AArch64 guest result:** 69,364 complete rows, 69,339 finite,
25 nonfinite refusal sentinels, **346,820 actual AArch64 integer scalar
function calls** (five exported functions per input), every result exact.
The guest checks all expected outputs and compares the entire actual
loaded 28,744-byte linked HIA text against the original ELF before/after.
The host observes both real guest readiness/cap checks and terminal outcome:

```text
READY exact guest caps
PASS rows=69364 native_calls=346820 refusals=25 full_loaded_text_equal=1
```

Actual QEMU 10.0.13 Debian user-mode exit 0; stderr 0. Host/guest CPU
limit 30 s, address space 256 MiB, stack 8 MiB, FD 32, file limit 16 MiB,
core dump 0. This is a genuine **emulated AArch64 instruction execution**
witness on an x86-64 host, not a physical ARM device result, timing
benchmark, whole-ABI proof, installed Linux/Android/Mac provider, or
production compatibility. No scope expansion of the original pure scalar
source, typed floating-point HIA grammar, native helper authority or
production installation.

Reproduce with the original exact source and #1612 Git objects present,
the original #1612 local Rust reference executable with exact recorded
SHA, and the existing verified official Debian toolcache:

```sh
python3 -I -B qualify_a64.py --hepta <exact-clean-Hepta-1549> \
  --full-experiment <original-1612-evidence-directory> \
  --reference <original-1612-Rust-reference-executable> \
  --toolcache <verified-Debian-toolcache-root> \
  --output <fresh-external-output>
```

Original input fixture and linked observer are reproducible via the exact
source/pins; only compact actual evidence is published here. Original
AArch64 object data already exists in the exact #1612 archive.
