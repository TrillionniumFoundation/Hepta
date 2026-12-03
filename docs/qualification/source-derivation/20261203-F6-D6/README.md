# F6 source authoring and D6 exact native delivery

## Frozen identities

- Page production repair: `bb96173372988d50310d94fba260f0019761535d`, sole parent D5 `8387e6c709e3094d3677855e6e177f07d7a76fcd`.
- Native author workflow: `706a5f8d08648a2589c1e48350bd87e18217e580`, tree `cef56d28b92de40ed9c0e781710fe0e22e18d358`.
- F6 source: `0156b19db428094aaf8db1997ea722011b80c46b`, tree `3804c492da381309a3db83d08d700f1161b30953`.
- D6 delivery: `c981ee2e9a51406803735c230177321c5cdf59b4`, tree `77e7e208f67ed5cfd6369548164e316feaf8cc17`; its sole parent is F6.

This evidence branch is separate from the frozen product branch. Nothing in this archive grants fresh cold, installed-package or fresh-Agent qualification.

## Why the source changed

The actual D5 common installation had passed both public default paths, then its native Worker profile rejected the complete 219,034-byte scheduler at the historical Page mode 3 limit of 65,536 bytes. Page mode 3 and its original four records remain byte-identical. An explicitly selected native mode 4 binds the complete 1,882-path authority and the exact scheduler extent while retaining the original 1 MiB native domain. It produces the same 388-byte Page format. The default/v2 profile explicitly selects mode 4.

The source authoring guard permits exactly four existing native paths to change: Page source, Page table, and the default/v2 Worker profile recipes. Authority membership remains 1,882 paths; no path was dropped or added. The ordinary historical 131/393 test domain is unchanged. F6 also carries the exact corrected Page source-consistency test blob `e01cdc8712897dbe9c50ddf7b2674c15531ed573` from the separately tested source successor; the old mode 4 wrong-domain refusal remains and the unknown mode is now 5.

## Original native author execution

[Run 47049401954](https://github.com/TrillionniumFoundation/Hepta/actions/runs/47049401954), job 144057204011, passed its original preseed and preparation. The original 14 preseed source files / 53 invocations, 1,882 source paths, 60 phases and 479,882 qualification nodes were retained. The only newly emitted tracked file was `docs/HIA_SELFHOST_CORE_SUPPORT.json`, 369,551 bytes, SHA256 `fd87f5579783ed08120b28d90ce48433ced8bcb1c1bb6cf3e67d45cca15f558a`.

The raw producer bytes differ from the previous 369,551-byte contract only in the four expected 64-hex source digests. The native producer stdout, full original job log, before/after raw contracts, full original author ZIP, authored TAR, source manifest and independent readback are retained. JSON was not parsed and reserialized to recreate producer bytes; the exact bytes and Git blob `24b55ef2a561225ccc9d1f496c07f567b6dfcbb2` were verified. The initial separate gh artifact-transfer timeout remains an unsuccessful transport attempt; successful full readback later used the original GitHub artifact bytes.

## Original source derivation and delivery

[Run 47050849567](https://github.com/TrillionniumFoundation/Hepta/actions/runs/47050849567), job 144062104158, passed every original stage. The original seven-stage construction took 56.383516498 seconds and 0.004312632 seconds of cleanup under the unchanged 180 + 3-second limits. Both independent complete frontend rebuilds passed and compared every product byte.

The source manifest is 188,299 bytes, SHA256 `ec118e5581d998f31943585dfd6ec42b53a2922bf7b5e06b29ed8fb5e3ff03e2`. The delivery TAR is 4,782,080 bytes, SHA256 `2ba7122331817450a06c7c378fc2880bf009a5269736e20d3951e949d329eb02`. It contains exactly the original 13 paths: nine bootstrap files and four frontend files. The 11 machine/source payloads were actually rebuilt and are byte-identical to D5. Only the two raw JSON manifests change in D6.

The independent readback downloaded both original ZIPs and verified their complete sizes and SHA256 hashes, read all 754 file members with CRC/SHA checks, validated the six original reports, complete source identity and 1,882-entry source manifest, and compared each delivery TAR member to the full-evidence counterpart, file mode and Git blob hash. Its job `1a23aa11409-e37d-2e80` succeeded with exit 0, complete durable output. The report is 26,758 bytes, SHA256 `3218bc5e68f45ae66d403eecea9b2bfe759f40fcbe2a7e37e075222849b62469`.

## Archive and reconstruction

The complete archive is split into ordered 4 MiB parts for Git storage. Concatenate the parts in lexical filename order, check SHA256 `6df39c25b005f95e2098f3f69eeb6aa24616bbc596601986abd86270b4ceb765` and total size 47,862,972 bytes, then open the XZ TAR. It contains 43 regular members and an embedded `ARCHIVE-MANIFEST.json`; its manifest describes 69,996,287 input bytes. Every member was physically read back and SHA-checked after packing. The original ZIPs remain intact inside the archive, including all their original members.

```sh
cat F6-source-author-and-derivation-originals.tar.xz.part-* > F6-source-author-and-derivation-originals.tar.xz
sha256sum F6-source-author-and-derivation-originals.tar.xz
tar -tJf F6-source-author-and-derivation-originals.tar.xz
```

`PUBLICATION.json` gives every part's size, SHA256 and Git blob; `ARCHIVE-MANIFEST.json` gives every outer archive member. Original independent readers are provided alongside the archive. Their recorded machine paths and input references describe the actual executions. Signed artifact-download URLs are not published. Source/binary bytes are available through the frozen public Git commits and the original retained archive members.

## Scope limits and subsequent work

The source authority and all native budgets remain unchanged. Source derivation proves the retained source-to-delivery relationship; it does not substitute for a fresh matching cold campaign. D6 hosted native-owner failures and ai395 preparation/permission failures are retained separately. New D6 original 45-selector / 565-case execution and the R6 common installed campaign must publish their own original terminal evidence. The D5 complete original-565 source gate and actual installed components remain evidence only for their exact D5 inputs.
