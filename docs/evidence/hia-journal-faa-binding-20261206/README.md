# Native Journal catalog binding correction

This records a source correction and actual native component execution. It does not qualify the common installed release, the default Worker, or a fresh MCP Agent.

## Source correction

The exact D2 base is `e108c77b530e675364b7f11319d86b83ade7bfec`.
Its published catalog is 233,995 bytes, SHA256 `faa057a2318d88a0b4cd296f3eaf315c3a1dbbfd98909dc63c8bfa78a8398e74`.
The original `agent_journal.hepta` still embeds catalog digest
`bc2f7371ba118e25a99b76f4cd81ac99417e061ab4cf21c75f51ebc13efd7b26`.

The unchanged D2 author, executed against the exact published catalog, produces a correction to four little-endian SHA256 constants. Reversing those four instructions restores the complete original 420,034-byte source. No parser, transition, hashing, rejection, or resource-limit logic changes.

The source-only correction is commit
`4079ba8c753b9399a0112e3b8f05856f770f69bc`,
tree `466e91dce86b71c1c0816914d45c707b7d3ce807`,
with D2 as its sole parent. Branch:
`codex/hia-journal-faa-source-cfc999-20261206-v1`.

| Identity | Bytes | SHA256 |
| --- | ---: | --- |
| Original source | 420034 | 75eff67b2f9cdbd8535df70b1233fdb01a869520e0b9246c68b6c6aa11f26e65 |
| Corrected source | 420034 | 96c00613f3c4af8801ff0aa33a722dcba97c6392585524346d9047778a2ef6c2 |
| Actual B3 compiler | 645560 | 0cd520f5960a879313d4f93c760b00db5ca73988d41b30b1cc4ee8c66014dad2 |
| Corrected native image | 581059 | 6ef839b07021aaf4b7612e24f61139e8e3c8d0e104154e4e932c7ce9db694fe0 |

## Actual native regression

The original `compile_stage`, `admit_compile_receipt`, and `_check_pack_output` admitted the full input, actual B3 image, and complete resulting image. The compiler retains its original 1 MiB output and workspace, 256 MiB address-space limit, 8 MiB stack, 10 CPU seconds, and 20-second outer call.

The authoring source has 102 functions and 1,498 blocks. Compilation consumed 771,215,979 native nanoseconds, with 822,846,634 observed wall nanoseconds. The complete development component and five isolated native binding calls completed in 5.344657921 seconds.

| Actual image and input | Observed result |
| --- | --- |
| Original image, published faa057 catalog | Exact catalog-identity refusal |
| Corrected image, published faa057 catalog | Accepted |
| Corrected image, one changed catalog byte | Exact catalog-identity refusal |
| Corrected image, one appended space | Exact catalog-identity refusal |
| Corrected image, separate ac9a77 maintenance catalog | Exact catalog-identity refusal |

Each call executed the original native Journal mapping through the unchanged D2 adapter. Every call completed without stderr and retained its original catalog and image descriptors and bytes. The code imports for those adapters were independently checked against the complete D2 source inventory.

The first development attempt stopped before native execution because a reused development module did not match D2. Its failed report is retained. The successful attempt used a fresh physical copy of 598 exact D2 modules/data files, totaling 11,005,384 bytes. No other agent's working tree was modified.

## Evidence archive

`evidence.tar.xz.base64` encodes the complete 267,284-byte archive:
SHA256 `06f26fa71f6cbe688bd5072edde0895c65e2658806b456e631058867b24ec14c`.
It contains 45 named members and 6,634,735 uncompressed bytes, including both attempts, original and corrected sources, the actual compiler and both native images, all five control reports, original compiler input/output/request/receipt, scripts, and the exact module-provider manifest.

The successful original report is 92,609 bytes,
SHA256 `f9b29e495c19a5da642e9dbda20218068d13a5995545e4f8447fd4096a29af88`.
The archive's `MANIFEST.json` binds each evidence member by length and SHA256.

The original D2 default-release failure remains a failure. This correction still needs inclusion in the complete successor source derivation, generated release artifacts, and the same-pair installed MCP qualification.
