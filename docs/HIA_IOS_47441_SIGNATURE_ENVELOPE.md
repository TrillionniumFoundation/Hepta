# Exact iOS 47441 signature-envelope file binding

This independent reader prepares one later check against the already-built unsigned iOS application. It does not sign, install, launch, load or execute an image. The existing unsigned builder, UIKit host, business Core, finite caller, LAN observer and their tests are unchanged.

## Fixed origin

The only admitted original executable is `HIAFinite.app/HIAFinite` from product commit `47441a6d4ebc3f06cdc049c10afafbb0d45a59ca` and original unsigned build job `1a2418a4600-e37d-a0c0`. Its complete 170,368 bytes have SHA256 `47be07a1852fed3037999ea3f8630aa20b689d75e5cc1fa5a201fb34501ad88c`.

Original evidence commit `682764b4a1ea5457a7591bb29da9bd1119b593e6` retains the complete 948,227-byte archive (SHA256 `ccc228847ceed8c57fc0e7bc79d7f54b53c6f1dba774f3550c1c7539d81b07e6`; Git blob `2da0178f63c747a2dc78798513b8413fdeeef239`). This preparation read all 39 original members, their full bytes, CRCs and modes, before copying the executable as a data-only test fixture. It did not rerun the original build or any retained image.

The original independently checked HIA atom occupies file offset 16,384 for 40,472 bytes, SHA256 `f49ee0b31e2b798e8a62cd17fde611d7df53246605e7050884d5c0cd7ceb0b38`. Whole executable equality retains all thirteen original external BL fixups, seven defined symbols, host code/data, UUID, symbol tables, original load commands and every other preexisting file byte outside the exact declared metadata ranges.

## Narrow file profile

`tools/inspect_hia_ios_47441_signature_envelope.py` accepts only:

- the fixed original file and a caller-supplied whole candidate SHA256;
- one appended 16-byte `LC_CODE_SIGNATURE` in the original zero load-command padding;
- the corresponding increments of `ncmds` and `sizeofcmds`;
- an exact bounded signature suffix, aligned to 16 bytes, up to 4 MiB;
- only the original `__LINKEDIT` file-size field and its minimally required 16 KiB-rounded memory-size field.

The reader restores those four declared byte ranges in a private copy of the candidate prefix and compares **all 170,368 original bytes**. It rejects another load command, altered flags or protections, changed addresses, altered host or business code, modified symbol/data bytes, nonzero intervening padding, an overlapping signature slot or trailing bytes. It does not support page-aligned re-layout, rewritten string tables, another product image or a general Mach-O normalization.

This relation follows the observed fixed original layout and the append-command/default 16-byte allocation path in Apple's `cctools/misc/codesign_allocate.c` (complete source Git blob `0f7666c0ecddb5f1003c5a3b4e57b911f71262c1`). Apple's `mach-o/loader.h` defines the 16-byte `linkedit_data_command`. These primary sources explain the file fields; they do not make the neutral fixture an Apple signature.

- https://github.com/apple-oss-distributions/cctools/blob/main/misc/codesign_allocate.c
- https://github.com/apple-oss-distributions/xnu/blob/main/EXTERNAL_HEADERS/mach-o/loader.h
- https://developer.apple.com/documentation/technotes/tn3126-inside-code-signing-hashes

The suffix is **opaque, bounded data**. The result deliberately reports `file-bytes-bound-signature-unverified`. Arbitrary neutral bytes in that slot can pass this file comparison. Code-signature validity, entitlements, provisioning, full app-bundle closure, actual signing, physical-device execution, mapped bytes and LAN recovery remain explicitly false. A future legitimate signing step must separately supply its actual full output and Apple signature/provisioning verification; this component cannot confer those qualifications.

## Read-only entry

```text
python3 -I -B tools/inspect_hia_ios_47441_signature_envelope.py \
  --original /absolute/original/HIAFinite \
  --candidate /absolute/candidate/HIAFinite \
  --candidate-sha256 <exact-full-candidate-sha256>
```

The entry has a new independent 15-second read-only observation deadline. It is not a renewal of any native, learner, Android or LAN interval. Ordinary input files are opened using no-follow directory descriptors, single-link regular-file checks, complete SHA256 reads, original-path reopening and complete before/after file metadata. Both inputs are read fully twice across the comparison. All owned descriptors are closed before a successful result. Ancestors retain identity; the immediate parent and file retain the full recorded metadata. The observation grants no future path, process, installed-bundle or kernel lifetime authority. Filesystem calls themselves remain supervised by the external observer process; deadline checks do not claim to preempt a blocked kernel read.

## Actual finite controls

The sole new control job is `1a2438c40ea-e37d-c4b3`, digest `b3e97b22985d6291494466b23c1433bf5126b82428c5614470884c6964bd2a2d`, on the existing Mac Python 3.14 interpreter. It completed with authoritative exit 0, complete durable stdout/stderr and no timeout.

All **23** controls passed, with zero skips, in the test runner's measured **0.060 seconds**. The three captured source/fixture files were reread fully and their physical metadata remained equal. Tests cover actual-original byte binding, the HIA atom and all thirteen fixup locations, unchanged host/data/command bytes, exact envelope bounds, opaque-data non-authentication, wrong pins and types, complete file rereads, symlinks, hard links, same-byte path replacement, write/restore with the original mtime, post-comparison mutation, descriptor cleanup including an injected close error, and the final read deadline.

The actual fixture is stored as `tests/fixtures/hia_ios_47441_unsigned_image.bin`, mode 100644, and is only read as bytes. Synthetic appended suffixes are created transiently inside ordinary file tests. No test invokes signing, a compiler, an image loader, a target image, ADB or a device.

Full original control intent, stdout/stderr, physical pins and original ZIP readback are in `docs/evidence/hia-ios-signature-envelope-controls-20261205/`.

## Preserved unresolved Android request

The unrelated original Android source stage `1a2436b480f-e37d-c17a` remains UNKNOWN. It was not replayed, replaced, cancelled or treated as absent execution by this iOS work. No Android v3 APK transfer, installation or device recovery gate occurred.
