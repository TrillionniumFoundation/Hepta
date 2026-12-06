# Current-toolchain causal evidence, 6 December 2026

This commit preserves a failed complete default installation, an exact native
checkpoint locating its first obsolete toolchain comparison, and two actual
small/wide kit construction attempts. **It does not qualify a complete default
installation, MCP consumer, fresh Agent, or subsequent source candidate.** No
frozen D2 or R3 source, original budget, original failure, or historical receipt
was changed by these diagnostic runs.

The source identities are Hepta D2 `e108c77b530e675364b7f11319d86b83ade7bfec`
(tree `b1fc58ed414737109340bd1595a925f2dcdec637`) and Runtime R3
`a6d0d40b9d43f5c36d51ee63245531f6aa5ef41e`. The separate evidence commit is based
on D2; it is not a successor release implementation.

## Actual outcomes and their limits

| Run | Actual outcome | Meaning |
| --- | --- | --- |
| Original common installation | Failed; ordinary release native exit 65 after 859.518 seconds | The complete installation remains unqualified. Outer work finished in 1,188.808 seconds under its original 19,800/19,820-second limits. Its cold run separately met the original 180+3-second budget. |
| Exact value DAG checkpoint | Native exit 65 at original node 348, operation 8; zero published products | The comparison read current selfhost source digest `658c26bc…` and historical required digest `4280fe2c…`. The child immediately preceding the comparison exited 0. Diagnosis completed, but this component did not pass. |
| Kit construction v1 | Failed after nine successful native calls | The diagnostic's independent footer expectation used the second policy call site 867. The original HIA author specifies initial policy call site 358. The actual body, prefix, and three independently compiled code sections already matched. |
| Kit construction v2 | Twelve native calls exited 0; all sixteen modified complete frames were rejected | Both small and wide kits were constructed twice by the actual HIA composer, and their bodies were independently requested once. All complete bytes matched independently compiled sections and the original assembly prefix. This is component construction evidence only. |

The v2 owner took 13.930964903 seconds under unchanged 600/620-second limits.
Each native call retained its original 180-second cap. Actual kernel readback
before and after execution confirmed 200% CPU, 2 GiB memory, and nice 10. The
retained owner exited 0; subreaper cleanup observed ECHILD with no remaining
children. The complete 30,559-file Runtime and 8,954-file Hepta inventories and
all borrowed capability inputs were unchanged.

## Independently constructed current kits

| Item | Small | Wide |
| --- | --- | --- |
| Complete body bytes | 702,829 | 701,087 |
| Body SHA-256 | `dbf6b4ba0ef62ceafd3dab5c6c503f92d305331ef1ae5bef5e67f85a749f4d97` | `ba8d728cd835c72184d55e9efffd02275624c7180f6516c4510cc9f4a6131653` |
| Body plus original 64-byte footer | 702,893 | 701,151 |
| Complete retained-object SHA-256 | `1b9a3fe7b05e1222dae30b7ea7c9680d2db2acf1962854871ec06ad3e7800ebe` | `f8c3bc5d67c6b03684cef123d5fe86fd91719da2f36f63a684b09e25533a87ff` |
| Policy/compiler/packer extents | 39,267 / 645,560 / 17,097 | 39,267 / 645,560 / 15,355 |
| Footer call-site fields | 358 / 586 / 708 | 358 / 586 / 708 |

The independent body reconstruction also checks the second policy call at 867.
It compares all 905 prefix bytes, all four relative calls, the complete three
sections, ELF extents, and all 64 footer bytes. The compiler section equals the
actual cold-admitted B3, SHA-256
`0cd520f5960a879313d4f93c760b00db5ca73988d41b30b1cc4ee8c66014dad2`.
The original cold reader admitted the complete 1,910-source map before and
after construction. Original sources and all actual call input/output bytes
are included; these values are not substitutions in historical receipts.

## Contents

`actual-kit-calls-and-inputs.tar.xz` contains 143 ordinary-file members and
81,136,983 payload bytes. Its embedded `EVIDENCE-INDEX.json` binds every original
file's complete SHA-256, size, absolute original path, and physical descriptor.
Every source was read again with identical descriptor and digest before export.
The archive includes all nine v1 and twelve v2 native call inputs, outputs, and
stderr; original owners, C2 requests, resource readbacks, terminal witnesses;
both v2 bodies and duplicate retained-object frames; the independent prefix,
three retained flat images, original source files, exact cold/capability inputs,
and full available source inventories. Compression was changed losslessly to
reduce transfer size; the complete tar stream remains SHA-256
`a6999952d5248779fac376d5cd359d3403fe1602847d93f5412f9ef41b8e38a5`.

`value-node348-original-diagnostic.tar.xz` retains the full 4,194,440-byte native
terminal state, original checkpoint observations, exact original DAG, driver,
owner, and mechanical checkpoint transformation. Its owner `passed` field means
that diagnosis and custody completed; its separate component and installation
qualification fields remain false. The raw native result explicitly records
exit 65 and the unequal 32-byte comparison operands.

`original-default-installation-failure.tar.xz` preserves the original complete
campaign's terminal reports, command result, native receipt, empty native logs,
resource readbacks, witness, and original failure review.

`diagnostic-and-export-sources.tar.xz` contains both kit diagnostic versions,
the exact two-field correction, its complete inverse record, and the read-only
exporter. The old attempt and all its actual bytes remain unchanged.

Run `python3 verify_evidence.py` in this directory to verify the archives,
complete internal member inventories, original statuses, exact source mismatch,
all complete retained code sections and footer fields, and the twelve/sixteen
declared component records. This reader executes no archived code or ELF and
does not grant qualification.
