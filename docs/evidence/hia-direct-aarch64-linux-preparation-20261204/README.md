# Direct Linux AArch64 gate preparation

The new gate owns 34 fixed scenarios and 354 expected successful native ABI calls.
Its two deliberate observer negatives are a wrong Core result and an unreleased
finite-runtime allocation; 25 independent processes expect an actual trap exit.
The emitter runs in a fresh child that rejects LLVM/x86 emitter imports and all
external process launches. GCC compiles only the finite C caller/runtime. GNU ld
links the direct HIA object with an explicit non-WX static ELF script. The
original per-stage limits are 35 seconds for C compilation, 45 for linking and
25 for target execution; direct object construction has its explicit 30-second
limit. Every completed command must leave ECHILD.

The target job requires Linux AArch64 uname, little-endian 64-bit pointers and an
actual AArch64 ELF Python executable. It then directly executes each linked ELF,
compares full rows and allocator counters, and rereads source/tools/input/object/
executable identities. The job runs on ubuntu-24.04-arm, which is a hosted
virtual runner; the report never identifies it as a named physical device.

The first source preparation failed before any child command because the shared
scalar fixture lacks the capacity probe named by the old 17-case table. Its
complete report is retained as PREPARATION-v1-FAILED.json. The new fixture authors
that primitive function explicitly while retaining all 17 expected values.

PREPARATION-v2.json is the original complete follow-up report. It records all 34
fresh emitter commands, full ECHILD results, 3,920 source files / 53,205,004 bytes
unchanged, and 12.482530569 seconds. Preparation succeeded. The report correctly
keeps passed=false and native_linux_execution=false; no target compiler or
target executable ran during that local preparation.

Actual ARM Linux evidence must come from the subsequently launched native job.
The source-only development result and these preparation records cannot
authorize an installed package, MCP path, hardware claim or whole refinement.
