# Exact original selected machine-plan resource: actual Linux ARM64 guest

Same original immutable source/descriptor from #1510 commit
a16ecafb4025e565d4a2876aa7f4099faab98339:
experiments/hia_selected_plan_native_resource_20261224/selected_plan_native_resource_segmented.hepta
Git blob cf7c867f83dff51a34e7ee8e95528773d7655d6b, SHA256
c66b6bb83bdfe6dea50c5e7499e0f7eb437aa56a84b80367ac0e070f6e721143;
docs/HIA_SELECTED_MACHINE_PLAN_SOURCE_PROFILES.json
Git blob 5eb33a73676ccbe67911582d277ebe5a25bc1f98, 8559 bytes,
SHA256 985e18331e9cbf836fdda4872fc88c7f1dca25077be874b1b85d51509b16e4c8.
Both Git blobs independently read back at original commit. No source
rewrite/segmentation changes or ABI/profile widening. Primitive Core v8 SHA
18171a88b3f6bcb8c2855d76a17335f1e94bfdd5d83f842deb26dc3789ec9e02,
12 functions, 30 blocks, 4319 operations, all effects empty.

Existing direct Linux AArch64 backend emitted exact 138248B object SHA
92ebf3276ea1035963d86893e293e2489e986c5e9821a17b857f013bc9c5f0e4.
Actual official isolated GNU cross ld2.44 linked genuine Linux glibc DSO SHA
63f23a92c81e4aaa98008b67d6c56f63adc97cd25d7b9eb0d4bfe3ec2a7adef7.
Object and DSO independently re-emitted/relinked byte-identical. Independent
supplied-file audit covers all 15 complete original function spans (136336
actual HIA bytes, 136240 nonrelocation bytes, 12 actual internal BL and 12
actual named libc abort PLT/GOT calls, sole GLIBC_2.17 symbol/version).
Three exact public exports, only libc.so.6, no RWX, RELRO/NOW, no executable
stack. Four actual linked body/BL/PLT/version byte mutants refused before
execution.

Previously authenticated exact official Debian QEMU-user10.0.13, genuine
ARM64 glibc2.41 loader and runtime reused **without installs**. Actual
explicit user-mode QEMU guest on x64 host called three source exports via
genuine Linux glibc dlopen/dlsym. **1077 original calls**: all 1070 complete
u64 literal words, two metadata values, five invalid high-u64 indexes;
all independently compared with exact immutable descriptor. Actual
AAPCS64 GPR X19–X29, D8–D15, SP, LR and caller stack guard each call; x18
observed unchanged for all 1077 but no general Linux x18 guarantee. Complete
DSO and actual glibc RX text/file inode identity before and after. Actual
exit0, one terminal line, zero stderr; repeated exact original run produced
byte-identical raw response (34480 bytes SHA256
c355f73df588d8ea6b5ab585942436a5a01e8afbb54f0056044499a7704e7b21).
All 1077 retained raw rows independently reread, all 8559 descriptor bytes
reconstructed and exact final zero-padding byte checked. Raw rows contain
only the public original data/indices and result flags, retained separately.
Not actual physical ARM64 hardware.

Actual independently cross-compiled observer rebuilt with six differences
only in non-loaded .strtab; all its PT_LOAD bytes identical. The actual
executed observer full-file identity 09880bd8… is separate from reproduced
39f0a2b9…; a changed file can't inherit prior receipt. HIA program machine
body is never compiled by C compiler, which builds only observer.

The existing macOS/Android explicit scalar-leaf and small internal-call
profiles genuinely refused the same original full source under their
unchanged caps. Four actual admission refusals retained; no output or
physical device access, no target relabel/fallback. No new generic
macOS/Android execution or production route asserted.

Reproduction: build.py uses exact original source and authenticated
tool-root from #1516; audit_link.py/negative_link.py verify file relation
without execution. run_emulated.py binds the exact prior actual observer,
source/descriptor, object/DSO, authenticated QEMU/glibc and loader; new
paths only, resource floor. verify_readback.py reconstructs complete
descriptor from actual rows without re-executing guest. admission.py
checks exact original explicit narrow target refusals unchanged.

Finite same-source resource only. No physical ARM64, generic language/ABI,
installed MCP resource, native selfhosting, absolute safety, production or
universal performance claim. DENY_ALL.
