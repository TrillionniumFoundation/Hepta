# Native Worker installation result contract: original component evidence

This evidence records the narrow production fix in `adbcd7dc695e23d25592141c68900e6b3cab5915`, whose sole parent is Hepta D6 `c981ee2e9a51406803735c230177321c5cdf59b4`. Runtime's consumer is the unchanged R6 commit `79cd6acdc6a412152a8fc80cc12097d1122a57f0`. This directory grants component qualification only. Canonical E remains a failed parent campaign.

## Original failure and production change

E's actual native installer completed with exit 0 after 1392.164102865 seconds. Its 2936-byte stdout, SHA-256 `83e5c678f24a4eacd7f05dab59f25a19739e968f3d5a20eb0f3823f3405d6fc8`, contained the package and installed manifest bindings but omitted `schema`, `installed`, and `source_attested`. The unchanged Runtime `install_receipt` rejected this output before any transport request.

The change adds exactly those three fields to the native result formatter in `generate_hia_worker_install_bind.py` and regenerates its existing protocol 03 and protocol 01 HIA source files. The protocol 02 source still equals protocol 03. It does not move or remove the owner's actual source-audit, contract, B3, package, manifest, directory identity, fsync, or output-publication checks. The owner's original final attestation already precedes the result formatter. It does not change the Runtime acceptance predicate or any resource budget.

The new component output is 3028 bytes, SHA-256 `e20032251dafd4acee2428eac6363d6317b5f91a07f699b5760d9747f4a98775`. Every prior JSON field and its value are unchanged; the raw prior prefix is retained. The emitted fields are:

```json
{"schema":"hepta.hia.native-worker-install.v1","installed":true,"source_attested":true}
```

## Actual native execution

The original durable component job is `1a23b2c07c8-e37d-3a37`. It ended with exit 0, complete and durable stdout, empty stderr, and no timeout. The actual E-installed 814475-byte `hia-source-build` image, SHA-256 `d3f6ad17b19c179fa799e80d0220e2c20cfe17af2a007b40dd04c16219818073`, built the old and new formatters. Its embedded 641344-byte B3 was checked against `acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9`. The returned source-build kits retain and validate all three original source byte sequences; the compiled selfhost image equals that exact B3.

| Actual execution group | Calls | Result |
| --- | ---: | --- |
| Old protocol 03, new protocol 03, new protocol 01: build and pack | 6 | All returned exit 0 and empty stderr |
| Same three formatters on the captured E-derived fixture | 3 | Old stdout exactly reproduced and rejected by R6; both new outputs accepted |
| Positive native controls: two protocols, runtime-config absent/present, ASCII/quoted Unicode paths | 8 | Passed |
| Native malformed, truncated, excess, schema, identity and flag controls | 66 | Refused as required |
| Unchanged actual E installer with an independently empty attested-source root | 1 | Exit 74, no stdout; no original E installation was rerun |
| **Total actual native executions** | **84** | **All expected outcomes observed** |

Four unittest methods passed, including the two source/alias consistency methods and the two native control methods. Fourteen additional corrupt output envelopes were rejected by the exact unchanged Runtime reader, including missing fields, non-boolean values, wrong schema and wrong package. These reader calls are not included in the 84 native executions.

Each observed native invocation retained the original 120-second work and 3-second timeout-reap limits. Build/pack and E-fixture invocations used sealed executable memfds, an empty PATH, and an independent working directory. All 26 captured E/source inputs and both repository identities remained physically and cryptographically unchanged.

## Fixture provenance and retained failures

The source formatter fixture contains twelve parts. Its installed files and manifests were read from the actual E installation. The original controller's 96-byte memfd receipt was not retained by that installation. The component therefore explicitly reconstructs this one frame from the actual controller directory identity, its independently validated manifest SHA, and the exact producer's two counts and zero reserved word. The component report labels it a reconstructed fixture. The old formatter must reproduce E's original stdout byte for byte. This is not a second source attestation or a new installation.

Two earlier observer attempts failed before their first native call because they assumed the package file had one link. Both original reports are retained. E's two distinct read-only package files each actually have mode 0400 and three publication links. The successful observer admits that observed count only for the fully hashed package input and binds its exact file identity before and after; executable, source and manifest inputs retain the one-link rule.

`component-originals.zip` contains all 280 selected original files (29677148 uncompressed bytes), including every native input/stdout/stderr and both failed observer reports. Its 5822162 bytes have SHA-256 `978cddea6db829045641792d50da5f0479121df9c23065de5c06dbb2a0233602` and Git blob `5cfac8532e99594761d93596197bf55b7c5cf54b`. The archiver read every original file, verified every ZIP CRC and every member SHA, and rechecked unchanged original file identities and bytes. `FILES.json` is the complete member inventory. No package, credential, or original product directory was copied or modified.

## Receipt-only source authoring

The isolated author precursor `b8865c83f4826aaedf99f0f657d9103e2316ac06` completed the original workflow run [47074397357](https://github.com/TrillionniumFoundation/Hepta/actions/runs/47074397357), job 144141734825. Its 6648348-byte original artifact, SHA-256 `dd14af40221125921ad30ed09946e3f9cb55e853752744a3d232eed1c6e11e7c`, was fully read: all 248 members and CRCs, the tar's exact modes and Git blobs, all 1882 manifest entries, the three report pins, and all 241 raw contract-log chunks.

All 14 original preseed sources and 53 calls, 60 phases and 479882 qualification nodes were retained. Only the common contract changed, with precisely the two expected formatter-source digest substitutions; the source path set and all other contract metadata remained unchanged. This report is development source-author evidence. It grants no whole-cold, final delivery, installation, or MCP qualification.

The final common candidate is intentionally pending the independently identified operator initial-working-directory admission fix. That combined source must receive its own complete authoring and seven-stage derivation. The receipt-only success above is not transferred to a different source head.
