# Exact original v8 scalar resource: actual Mac and Android ARM64 targets

Same immutable #1510 source and public descriptor as exact #1525 original
Linux AArch64 guest qualification, no source rewrite:
a16ecafb4025e565d4a2876aa7f4099faab98339
source SHA c66b6bb83bdfe6dea50c5e7499e0f7eb437aa56a84b80367ac0e070f6e721143,
descriptor 8559 bytes SHA
985e18331e9cbf836fdda4872fc88c7f1dca25077be874b1b85d51509b16e4c8,
primitive v8 Core SHA 18171a88b3f6bcb8c2855d76a17335f1e94bfdd5d83f842deb26dc3789ec9e02,
12 functions/30 blocks/4319 operations, no effects. The prior narrower
Mac/Android scalar-leaf and small internal-call profiles still genuinely
refuse this complete source under their unchanged caps. Four actual
old-profile refusal results retained; no fallback or generic admission.

New distinct exact-source experiment freshly verifies complete Core,
only 3 public scalar entries (0, 0, 1 u64 machine words, full X0 return),
no foreign or stack arguments, original source op/terminator types and
existing general lowerer frame bounds (max source frame 4176). Uses common
reviewed primitive A64 instruction selection, directly writes target
Mach-O (macOS13) or target ELF (Android API24 selected link contract).
No prior ELF input/conversion or target relabel. The fresh Android ET_REL
is **byte-identical** to Linux ET_REL because the same original scalar
instructions, symbol and call records are valid for both containers; their
target-specific actual ABI/link objects and runtime identities remain
separate. Independent complete object decode checks all 15 contiguous
function spans/136336 machine bytes and all 24 relocation sites, exactly
three actual public wrappers and their 0/1-word full-width argument/result
instruction sequences. Authentic AArch64 objdump independently decodes
every 34084 actual machine word, actual no x18/w18 register references.
This is not whole-program ISA refinement proof.

Exact direct Mach-O object SHA
ffc761c8081f3150e50c4ae884cd283a339aac70bd6f03eca1b7b7aa1041ab76
(137421 bytes). Authentic native Apple clang21 on actual Mac links exact
Mach-O to dylib SHA
45eb4d9d7a25ddab9d9d9953c507f0899dfc41c5b9dc20992971c33bd31f13d1
(166072 bytes); native min13, actual signature extent, only libSystem,
three exact export symbols, no initial W+X. Independent relation all 15
spans, 136240 nonrelocation bytes, 12 internal BL and 12 actual named
abort STUB/GOT call sites.

Fresh direct Android ELF object SHA
92ebf3276ea1035963d86893e293e2489e986c5e9821a17b857f013bc9c5f0e4
(138248 bytes, equals original Linux object's bytes; no conversion).
Actual existing Android NDK r28b clang19 API24 link on Mac produced Bionic
DSO SHA 36ec5abe5113d6c2f829db04192db1863ed81f6117a8bec775788eadfcf58805
(142088 bytes). Android target note API24, three exact exports, libc/libdl,
one HIA-only abort import and three separate ordinary NDK startup imports,
RELRO/NOW/no RWX/nonexec stack. All 15 original function spans, all 24 BLs
(12 private+12 actual Bionic abort PLT/GOT) and 136240 nonreloc HIA bytes.
The NDK CRT hooks themselves are not HIA instruction-refinement targets.

Twelve actual supplied artifact mutation refusals (both target raw body,
actual public wrapper, linked body, internal BL, named runtime stub and
target note); no mutation execution. Five exact invalid source/descriptor/
target/API controls for each target. Independently final-source re-emitted
both exact target objects byte-identical, including explicit source closure
identity. Prior actual physical receipts attach to those byte-identical
artifact identities, not a claim that later-added metadata ran on device.

## Actual native execution of the original source

Actual physical macOS ARM64 and actual physical Android ARM64 SDK36 each
loaded their genuine distinct native library through dyld/Bionic and
ran all three exact original entries with independent C/assembly observer
(the source HIA body never passes through Clang). Each passed all 1077
original calls: all complete 1070 u64 words, 2 metadata and 5 invalid
high-u64 indices, return bytes, caller SP/LR/GPR x19–29/D8–15, x18 and
stack guard. Exact full mapped Mac dylib RX text/file path before and
after; exact Android DSO and actual Bionic libc full RX text/inode before
and after. Both actual terminal exit0, actual device observer stderr0.
Android host Python emitted only a SyntaxWarning for the existing string
escape; no target error. Existing normal device authorization, three
prior exact identity raw digests before/after verified privately, and
all 26 actual ADB commands exit0/stderr0; own target files/dir removed and
explicit absence checked. No app/system/OS service changes.

Both actual returned raw responses 34480 bytes SHA
c355f73df588d8ea6b5ab585942436a5a01e8afbb54f0056044499a7704e7b21, each
independently persisted/read back and all 1077 rows compared against public
original descriptor, byte-identical to both earlier actual Linux QEMU runs.
All 8559 exact bytes reconstructed; final zero padding byte checked.
The same public-only raw content is already in #1525 Git blob
737596b6932ae1f62ff3036f93d474f87d641dcf (no duplicate large artifact).
Exact private raw physical custody and complete durable command receipts
retained separately; public evidence omits host paths, device serial,
boot/build raw identity and private account details.

## Explicit reproduction boundary

emit.py builds/verifies exact allowed source, descriptor and target min
version. object_rows.py and audit_instructions.py independently inspect
actual object/ABI and entire text. build_on_mac.py uses actual Mac clang
and existing NDK cross compiler only for the independent observer and
native target links. audit_macos.py/audit_android.py verify supplied
object/link byte relation; negative_link.py checks mutants. run_mac.py
and run_adb.py require actual exact input artifact identities, normal
authorized actual device route and resource gates. verify_readback.py
compares retained raw output and private receipts without target action.
These are distinct narrow same-source selected resource experiments:
not generic macOS/Android platform coverage, installed MCP/native
selfhosting, production app or absolute safety/performance. DENY_ALL.

## Dot source-adoption controls (no physical target access)

On the joined Linux/Dot source, the explicit hosted resource owner is checked
before assembly and after cross-container readback. Native manifest presence
(including empty values), native helper scope and private producer context
are rejected before assembly. All assertion-dependent entrypoints refuse
optimized Python before their argument processing or any external action.
The original physical evidence files remain byte-for-byte unchanged. The
new read-only Dot object report checks re-emission and independent decoding;
no physical Mac/Android, ADB, target linker or remote observer was invoked.
The original physical receipts remain historical observations on their exact
original artifact identities, not fresh acceptance on the joined source.
