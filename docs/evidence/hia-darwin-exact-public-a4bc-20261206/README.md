# Exact public a4bc direct Apple arm64 observation

The executed source is the actual public Git commit **`a4bc3058714120355fa18611cf9f041c92edc416`**, tree `4381f0713066d369d15a28dee47aa5cbbced4093`, sole parent `f643bd588ef7bb3ef1b1385f4b4cc9bc59df9c1c`, published in [PR #1221](https://github.com/TrillionniumFoundation/Hepta/pull/1221). The real commit object was fetched and its raw parent/tree headers checked. A subsequent evidence-only commit is not a different executed source.

All 44 source files (643,686 bytes) were independently compared to this public commit's Git blobs, SHA256 values and modes. `SOURCE.json` is 8,572 bytes, SHA256 `a0fd7d602af964e62449020cc669f6f6be2882000468dfaad6d0dca33031b59c`. The source capsule is content-identical to the earlier private tree and was verified in full by its SHA256, then admitted against the new public manifest into a new directory. New objects, final executables, command owners and native observations were actually produced; no private-source execution receipt was relabeled.

## Direct Apple target and reviewed ABI

The backend consumes fresh A64 instructions and call-site records from the primitive Core lowerer, then directly writes native Mach-O. It never converts an ELF object. It emits CPU_TYPE_ARM64 / MH_OBJECT, separate macOS 13 and iOS 16 platform commands, Darwin C symbol spelling, local/private and public symbol partitions, and zero-addend ARM64_RELOC_BRANCH26 records. Normal Apple ld supplies final imports and the native application entry.

The finite public ABI supports at most eight integer or pointer-width scalar arguments and at most one scalar result. Apple stack arguments, FP/SIMD/aggregate entrypoints, variadics, arm64e, simulator targets, nominal lowering, foreign-buffer wrappers and machine plans are outside this profile. The encoder reserves x18, leaves x19-x28 untouched, and retains paired x29/x30 frames and 16-byte stack alignment. Narrow scalar normalization remains explicit. Private Core calls use argument/result arrays.

Review sources were [Apple's ARM64 platform guidance](https://developer.apple.com/documentation/xcode/writing-arm64-code-for-apple-platforms) and the actual selected Xcode SDK headers `mach-o/loader.h`, `nlist.h`, `reloc.h`, and `arm64/reloc.h`; `SDK_HEADERS.json` records the complete header byte/hash identities. Apple clang compiles the observer and UIKit application adapter only. Business machine instructions come from the direct emitter. No JIT, generated runtime instruction page, signature bypass or account change is used.

## Actual shared business input

The input remains the actual native three-module workspace from the public Android f643 preparation: `app`, `sha_core`, and `sha_helpers`, with 1+1+4 functions. Workspace SHA256 is `ae406303d60aafe7c559952f6707f878c656d9aa56eda53f66ee754c638d21bf`; actual linked stdout Core is 62,386 bytes, SHA256 `ec0355e66929dda6da31f574423fa444866e324dd906369fd3873aba1e60ddd9`.

The native producer is still explicitly component `819ade7b868c7d1053d0ce6facb96d275ef4273e`, executable SHA256 `7007c0deb74eb05f609059dc4df4bf4e81d19c5e1c7f46bc38f3861e20c5d40b`, with DEVELOPMENT_NOT_COLD_QUALIFICATION status. Its complete executable, stdin/stdout, original 10+3-second owner, source manifest and development-build metadata are retained. This component is not promoted to common-installation or cold qualification by the Apple observation.

## New complete M5 run

The named execution host was **Mac17,2 / Apple M5 / arm64 / macOS 26.6.2**. Source admission owner `1a24ca91c54-e37d-14acf` and full build/execution owner `1a24caa1f9f-e37d-14adf` both exited 0, with complete durable logs, no timeout and no automatic retry.

| Observation | Actual result |
| --- | --- |
| Whole owner interval | 600 seconds work + 3 seconds cleanup |
| Complete elapsed | 2.240822625 seconds |
| Commands | 13 |
| Sum of command elapsed times | 2.040598499 seconds |
| SHA business calls | 36 words, all four words for each of nine inputs |
| Native C ABI probes | 57 calls: 24 eight-register probes and 33 scalar-width probes |
| Public scalar types tested | 11: signed/unsigned 8, 16, 32, 64, pointer width, and bool |
| Business relocations decoded | 131: 118 internal, 13 named runtime stubs |
| ABI relocations decoded | 38: 19 internal, 19 runtime |
| Direct command ownership | All direct children ECHILD and process groups empty |
| Native resource observation | CPU 10/10 seconds; core-file 0/0 bytes |

All nine SHA results matched independent Python hashlib results. The C caller tested every x0-x7 argument position across three boundary sets, plus three values for each scalar type. Apple disassembly found no x18/w18 use in either emitted instruction stream.

The observer decoded each final BL target, checked named indirect-symbol stubs, and required every nonrelocation instruction byte to equal the fresh emitter output. It then read the complete final business section from the actual loaded image before and after native entry: 40,472 bytes for the business executable and 5,076 bytes for the ABI executable, each identical to the final file. `mach_vm_region` observed read+execute protection without write. Final file identities and all producer sources, input archives and selected Apple tool executables were rechecked after execution.

These are finite component measurements, not a cold-installation or Rust/C++ performance comparison. Darwin address-space limits and Linux subreaper semantics are not claimed; the observer records their absence explicitly. It does not transfer the Android/Linux 256 MiB address-space guarantee to macOS.

## Actual unsigned iOS artifact and remaining device prerequisites

The same native business Core was separately emitted with the iOS platform command and linked into a normal UIKit AOT application. All 131 iOS business call targets and every other business instruction byte were bound to the fresh iOS object. The final App has a normal Info.plist and UIApplicationMain entry, with static native callbacks; it does not generate executable instructions at runtime.

The final binary has no code-signature load command. `codesign -d --verbose=4` independently returned the expected unsigned result. **No iOS App was installed, executed, or used for LAN recovery.**

The contemporaneous read-only preflight (`1796582069100442000` Unix nanoseconds) observed 0 valid signing identities and two paired but tunnel-disconnected devices: iPhone 15 / iOS 17.5, and iPhone 12 Pro / iOS 26.6.2. Pairing alone is not a demonstrated live connection. Private keys were not read; account, keychain, global network settings and existing App data were unchanged. Physical installation, execution and LAN recovery require separate actual evidence.

## Complete public-source artifacts

- Whole RESULT.json: 291466 bytes; SHA256 `6455ea80e4e09057ce325a7b1c08fd1489fd364301748f8f109f406681a40683`.
- Fresh macOS object: 42174 bytes; SHA256 `273777b1f32751b3821b85e7080185cbb3d9ac75861f4359b804523e416d9f92`.
- Final macOS business executable: 67464 bytes; SHA256 `72073795725947121d6b6e9e1809bb5f720016d86fbc7221065a76c79f13faa0`.
- Complete loaded Mac business section: 40472 bytes; SHA256 `a9dcf6f765c1721ea16d084d38efeaf5190fef96fe8b873ee43c0f4ba558db43`.
- Final Mac ABI executable: 35408 bytes; SHA256 `46d0ca10d8e8b902939c4d4c9a56b56a462766baad6a6938212d3c3c4a1d6d86`.
- Fresh iOS object: 42174 bytes; SHA256 `cf7a73eb8c60332a762caa177c658a60f30cc406d94a91f4900e53b53d395150`.
- Final unsigned iOS executable: 101904 bytes; SHA256 `e74bfcf841096a4ae49eb66f47156c0d502f0432cb018b5061396202054cb479`.
- Complete iOS business section: 40472 bytes; SHA256 `2d861617e0892c7c98bcf7c644e5c41c7d2a2a95f81e473b7260674f5e9d7406`.
- Full 77-member artifact archive: 793777 bytes; SHA256 `642fc62b2aa13320561dea9f157b20fdccf1c5fba4b19ad4d40df028245756a0`.

The full original report is `/Users/qianqi/HeptaRuntimeTasks/hia-darwin-direct-3b9a3c44-v1/build-public-a4bc/RESULT.json`. The 77-member archive includes actual emitted objects, final Mac executables, unsigned UIKit App, raw native stdout with complete loaded bytes, every command's INTENT/RESULT/streams, the exact public-source manifest and capsule, and the complete actual native workspace input. No signing key is included.

`PUBLIC_EVIDENCE.json` is 52,227 bytes, SHA256 `cff4b9af80838eb728315f929c25dfd6095cd381d85cf1a8b221ab3dd57eb18d`. The projection independently rechecks every command's output hashes and each loaded-byte observation. `OWNER_TERMINALS.json` includes the new authoritative public owners and the retained prior owners, without launch nonces.

The prior exact private-source e0a2 pass remains separate. The first f682 source remains FAIL under owner `1a24c9ff9dd-e37d-14a78`, report SHA256 `6c8d6eea59fd172cc8ad7f46ae1e87737b2d622b36ae08c0bb387c45ba74b32c`: its newly written host caller printed each 64-bit result word numerically instead of preserving the original little-endian byte sequence. The source correction changed that host serialization and marked the observer section as instructions, then both private and public complete gates were actually rerun in independent directories. No earlier failure was rewritten or counted as a pass.

Apple self-hosting, the common F/D installation, and iOS physical installation/execution/LAN recovery remain open. The separate public Android f643 observation and its earlier UNKNOWN reports retain their own scopes.
