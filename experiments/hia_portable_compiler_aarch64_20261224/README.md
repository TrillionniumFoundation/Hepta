# Stock original full HIA compiler Core hosted on Linux AArch64 QEMU

Exact original full compiler source from #1533
b087fad13647e93f6029e77a05475b8426cc5005
(tree54b843a4cdd87487411b4a23dc34c807e05dbe8f);
all 2282 original source contract members independently verified against
the exact unchanged original checkout.
examples/hia_bootstrap/selfhost.hepta Git blob
506e7ebb9f80f8afe5e740dbb4fa8da68d9c797c SHA
30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35.
Immutable v9 Core SHA 9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e,
126 functions, 1520 blocks, 8057 operations, 26 op families.
All original source operations/types already admitted by unchanged stock
direct Linux AArch64 backend. No backend/source/loan/owner/install
capability change. Stock default emits only 8 incidental scalar entry
wrappers, not original compiler f0; actual stock exact original foreign
manifest (f0,1MiB) emits the complete original compiler and eight incidental
scalar wrappers. The target link exposes only original f0.

Actual direct object 876656 bytes SHA
2a84ca56277bcda484b4cb25cb512ee88d8caf6f00b525f6f063974eb91f5a24,
actual genuine authenticated GNU/Linux ARM64 glibc-linked DSO 859336 bytes
SHA 9118c4fc087fe8780c5b2c1ec463e2bf095b598419199354b3c57bb12fbeedff.
Independent complete 135 original function spans/823188 text bytes/
815364 exact nonreloc, 1956 actual BLs (1824 original private/wrapper calls,
126 closed abort and 6 memset GLIBC_2.17 PLT/GOT calls), actual sole dynamic
export f0, RELRO/NOW/no RWX/nonexec stack. Independently actual objdump
decodes every 205797 machine word, checks all 4234 local branch targets
inside function spans, complete original source internal call sequence
(1815 source calls + 9 wrappers), no x18/w18 references. Four actual
linked body/BL/PLT/version byte mutants refused, never executed. No whole
ISA refinement proof asserted.

## Original resource gate failures preserved

Authentic Debian QEMU-user10.0.13 and real Linux ARM64 glibc2.41 loader
from #1516 reused, no installation. Original guest-only RLIMIT_AS
268435456 call returns success but actual readback is unlimited/unlimited;
gated observer exit1 before f0, no output. Added diagnostic only to identify
exact limit and preserve original refusal. Independently a separate
resource-only probe without loading/calling any compiler confirms guest
AS-alone refusal. Applying the same original exact **outer** host AS
268435456 cap yields exact host /proc/PID/limits and exact guest readback.
Actual next guarded f0 attempt with just outer AS fails **guest stack hard
limit** (8MiB soft but unlimited hard), before guest readiness, exit1
and no compiler call/output; preserved.

Separate independent resource-only all-original-cap probe pre-sets exact
host CPU10, AS256MiB, STACK8MiB, FSIZE16MiB, NOFILE32, CORE0; all actual
host soft/hard and guest soft/hard readbacks exact, guest
PR_SET/GET_DUMPABLE 0, exit0 and stderr0. No compiler loaded or called.
Fresh actual observer checks these exact original guest resources and
dumpability before emitting readiness. The controller independently reads
all actual outer host limits via /proc/PID/limits and sends the one
approval byte only if every value is exact; any failed guest readiness or
host readback refuses before f0. Outer timeout remains20s; original CPU10
and all other numeric caps preserved, no relaxation or alternative unsafe
runtime path. This is a finite independent QEMU guest test, not the full
original COLD owner/isolation/check sequence.

## Actual original compiler f0 results on Linux ARM64 guest

All six fresh independently gated actual f0 invocations terminal exit0,
stderr0. Original source readonly guard-backed; output and workspace
exclusive separate guard-backed buffers, complete canaries, actual source
unchanged, independent actual AAPCS64 X19–29/D8–15/SP/LR stack canary,
x18 observed unchanged each, full actual DSO and glibc RX file text/inode
before and after. Exact original output bytes compared to independent
original x64 B3 results:
* Original bytesum source ->1549 bytes SHA
  73ccc6835e2bb924795067013ff83c7757e9cb859d3f36a27060eb16f879d794.
* Original backward bytesum ->1676 bytes SHA
  4f78b04f2874fac1057747ffe0d5ea93c00a9f7acf54ddd2b352c56257df822e.
* Original invalid opcode ->0xffffffff, unchanged complete output.
* Sample output capacity1548 ->0xfffffffe, unchanged complete output.
* Original full source workspace1024 ->0xfffffffe, unchanged complete output.
* Original entire selfhost.hepta source 468872 bytes, workspace original
  1MiB fill0x5a ->**628108-byte original x86-64 successor** SHA
  b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96,
  byte identity agrees with existing actual x64 B1=B2=B3 [#1535]
  (ea81ce8df083b28cbd64655745e401b2d677488d).
  Full 1MiB output tail unchanged.

Independently read all retained full output and workspace byte files
(all six) and exact source hashes and original result/ABI/resource records,
three accepted result slices exactly match original x64 output SHA,
three no-write refusals exact, accepted tails exact. Original actual x64
nested report SHA a20ba071c6f090513d30e87adb0275d72457a88d0d6a9668c92cf38139313c2f
is separate original evidence; not ARM approval. Guest output bytes
were **not executed**. The original compiler emits x86-64 machine code
even when running on ARM64; this is genuine portable execution of the
complete original compiler Core producing the original x86-64 image,
**not native ARM64 selfhosting, ARM64 successor machine code, original
three-generation ARM64 COLD replay, full toolchain, OS/hardware, or
absolute safety/performance**.

Exact final stock source re-emit/relink reproduces same object and DSO.
Independent observer rebuild six nonloaded .strtab bytes differ; all
PT_LOAD bytes exact; retains separate executed observer full-file SHA.
Other six actual stock Mac/Android target routes genuinely refuse exact
full source (general backend Linux-only; narrow scalar leaf v8 bound;
narrow internal-call source bound). No physical devices accessed or caps
changed. No production/default activation.

Build.py requires exact original source checkout (source ancestry separate
from this evidence draft), validates entire original contract and re-emits
stock object. audit_link.py/audit_source_calls.py/negative_link.py inspect
actual supplied artifacts. Resource probes are not compiler calls.
prepare_cases.py generates exact unchanged original case inputs.
run_capped.py requires actual dual exact host+guest gates and exact
artifact hashes. verify_readback.py independently verifies already
retained full output/records, no new execution. Private original output
bytes and raw receipts retained; public files contain only compact
source and identity evidence. DENY_ALL.

## Explicit verified Dot-1547 source adoption (separate from historical source)

The historical default checkout pin remains #1533. `--source-profile
dot-1547` instead requires exact immutable archive head
602a667de5125103ae3155b8437ac2fd89a03887, complete canonical Git tree
962612386ae81e0de91d56c3e659bf860b413adc (all 5263 tracked paths, bytes,
executable modes and symlink targets), exact full source SUPPORT contract
785ccf846a83e1a8dffecdbaca431ba0b2bd7d57a3b6b48a5b258b2067bcaa04 and
all 2295 individual members before and after emission. No extra archive
paths accepted. Owner checks reject any ambient native manifest including
empty, active native helper scope or private producer state before
assembly. Eight assertion-dependent CLI scripts fail closed under
optimized Python. Guest readiness uses exactly the unchanged 5-second
deadline and bounded byte reads, not a potentially blocked readline.
Only an exact readiness line and independent exact host caps allow the
original approval byte; outer timeout20s and CPU10/AS256MiB/STACK8MiB/
FSIZE16MiB/NOFILE32/CORE0 unchanged.

On this exact separate Dot source, two actual direct emissions and
GNU target links reproduced the original object and DSO bytes. Independent
object instructions, complete original source calls, four linked mutations
and six stock other-target source refusals matched the original reports.
Two independent named GCC14 object builds reproduced a new observer
f9ec9d5d5cea79de2ffe9857fef84b9abc15cc03c2cc0423fdd0845ce7ca6191;
its explicit `dot-gcc14-named-objects` profile is separate from the
historical original full-file identity, which refuses the new bytes.
Resource-only observer binaries likewise have distinct explicit rebuilt
profiles, and the old default pins refuse both. Authenticated QEMU/loader/
libc exact, actual resource-only guest-AS refusal and both original
host+guest limit admissions observed again. No compiler loaded in these
probes. All six fresh dual-capped compiler calls succeed; every retained
complete output and workspace byte hash matches the historical independent
readback, including three exact no-write refusals and exact 628108-byte
x86-64 successor. The actual current run readback does not claim access
to or rerun of the historical private earlier failure receipts; original
public historical evidence remains unchanged.

No generated successor executed, no ARM64-native selfhost or target
code generation, no physical ARM device, no full COLD run, no production
or default authority. The new experimental receipts are separate from
the historical evidence and the public-source adoption is not a whole
compiler proof.
