# Native Page composition for the complete source authority

## Original refusal

Canonical D used Hepta `8387e6c709e3094d3677855e6e177f07d7a76fcd` and Runtime `2fdb394ddb2f0a2a7014f1ec30e783efab6fc1c2`. Its two public default distribution paths completed, but the later Worker installation returned 74 after 1057.785292973 seconds, without a timeout. The final observed native child returned 16. The original failed installation and reports remain unchanged.

The installer had published its complete 219034-byte `schedulers.json`, containing all 1696 native-suffix source pins from the 1882-path admitted authority. The next Page wrapper used historical mode 3, whose original table accepts only 2 through 65536 bytes. No `page-worker.json`, `core-worker.json`, or `worker.json` had been published.

A minimal original-input reproduction used D's actual installed 814475-byte `hia-source-build` (SHA256 `d3f6ad17b19c179fa799e80d0220e2c20cfe17af2a007b40dd04c16219818073`). Its rebuilt selfhost image equalled D's B1/B2/B3, SHA256 `acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9`. The actual scheduler input returned 16 with no output; the historical 65536-byte boundary returned the exact expected JSON; 65537 bytes returned 16.

Original reproduction job: `1a23a7e5fd6-e37d-2bba`, completed with exit 0 and complete durable output. Its five owned commands used the original 120-second work and 3-second cleanup limits.

## Change

Historical Page mode 3 and all four historical records remain byte-identical. The default historical generator still reproduces the original HIA, table, and metadata exactly.

An explicit native mode 4 derives its **exact** input extent from the complete native mode-9 scheduler owner for both protocols 02 and 03. Every literal byte and fixed-width digest/source-pin field is counted. Variable-width operations, changed authority bytes, differing protocol extents, and output beyond the existing 1 MiB domain are rejected. The current derived extent is 219034 bytes. No source path or pin is removed.

Only native-authority Worker profile recipes select mode 4. There is no automatic length-based fallback. The native authoring coordinator passes the explicit source authority to the Page generator. The generated current and protocol-02 profile DAGs each change only the mode selector byte. Protocol 01 remains unchanged.

The Page result remains a 388-byte JSON document containing the complete scheduler digest and the existing validated Page child digest. Large scheduler bytes are not copied into the following Core/Profile wrappers.

The 1882 authority paths are unchanged. Four existing native inputs change bytes:

- `examples/hia_bootstrap/source_artifact_page_manifest.hepta`
- `examples/hia_bootstrap/artifact_page_manifest_tables.hiastd`
- `examples/hia_bootstrap/worker_install_v2_profile.hiastd`
- `examples/hia_bootstrap/worker_install_profile.hiastd`

A fresh contract, normal source derivation, and a new delivery child are still required. No old cold or complete-installation qualification is assigned to this changed source.

## Actual controls

Native job `1a23a85734e-e37d-2c75` completed with exit 0, complete durable output, and empty stderr. It retained two native construction calls and 15 actual native cases:

- The original complete 219034-byte scheduler produces the exact 388-byte Page document.
- A same-length scheduler change changes the digest of the complete supplied bytes. This composition layer treats scheduler data as opaque; scheduler semantic admission stays with its existing owner.
- The historical 65536-byte acceptance and 65537-byte refusal remain unchanged.
- Native data through the historical mode is refused; historical-size data through native mode is refused.
- Native inputs one byte short, one byte long, and beyond 1 MiB are refused.
- Invalid Page child hex, a changed table, the historical table, an unknown mode, a truncated frame, and a trailing byte are refused without output.

All 17 commands retain the original 120+3 ownership limits, sealed image/input binding, and cleanup checks. Original and candidate component inputs were re-read unchanged at completion.

Four author tests passed in 1.102 seconds, including exact historical generation, explicit single-byte profile selection, complete native table generation, invalid authority rejection, and an authority whose original HIASPI01 input fits but whose complete scheduler output exceeds 1 MiB.

This is a finite component qualification. Canonical D remains **HOLD**, and this branch does not claim a successful complete Worker installation or current common delivery.
