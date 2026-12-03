# Original common E failure: complete custody, unchanged HOLD

The original common E campaign selected Hepta `c981ee2e9a51406803735c230177321c5cdf59b4` and Runtime `79cd6acdc6a412152a8fc80cc12097d1122a57f0`. Its terminal result remains **HOLD**. No business MCP request completed in that campaign.

The default omitted and explicit-false distribution builds passed. The actual native-worker installation returned exit 0 after 1,392.164102865 seconds under its original 3,630-second observer / 3,600-second native budget. Its 2,936-byte result omitted the three mandatory receipt fields `schema`, `installed` and `source_attested`; the original strict consumer rejected it. Subsequent production fixes and separately named component observations do not rewrite this parent result.

## Complete original failure tree

Before subsequent component work, the entire original campaign tree was sealed:

- 9,395 nodes, 9,051 regular files, zero symbolic links.
- 12,786,324,013 logical original regular-file bytes.
- Ten package hardlink entries preserve their original inode and earlier-target content binding.
- Original gzip archive: 3,018,213,476 bytes, SHA256 `6200211acf598090cfc18045603ceebbe5adcfcb09909fece400edde8e39c7fb`.
- Byte-exact decoded tar: 9,804,584,960 bytes, SHA256 `23c6e0065d4205d55df1a08aa7897e24b0898636a6d32583ff3c760d1b160b3b`.
- Lossless Zstd representation of that same tar: 1,004,198,333 bytes, SHA256 `9ff337a5301e214dbcf40f18464f380b9510180f84bbb92ea12aaf2fecaf1f5f`.

The original gzip remains on ROG. Both ROG and Mac retain the complete Zstd archive. The independent Mac reader transferred its complete bytes, validated all 9,395 archived members, all ten hardlink relationships, and the full decoded tar through EOF. Its original job `1a23b52c0af-e37d-3dae` completed with exit 0 in 27.683659833 seconds; report SHA256 is `e0ba4e48c00e656ba4612cb778c39ee16de51460ed55970fd5b0736438e4a050`.

The first archive reader's hardlink StreamError remains in the metadata bundle. The corrected original-host reader verified each hardlink against an earlier fully read regular member and the original physical inode. No original product run was repeated to obtain this custody result.

## Public metadata bundle

`complete-custody-metadata.zip` is 779,563 bytes, SHA256 `4df36f9bda7d83713f663cd055e58b031908011554a1242d7080fdf9d125cc33`, Git blob `f40f9406331b9d25f5c0610da8883fae548c8ff5`. All 13 members were read back byte-for-byte through a full ZIP CRC check.

It contains the **complete 4,487,969-byte original inventory**, original campaign and acceptance reports, original installation stdout and durable job terminal, all archive/reencoding/independent-readback receipts, the retained reader failure, and exact reader sources. The separately retained 1 GB original archive is not embedded in this metadata ZIP. Its two exact host locations and complete hashes are in `PUBLICATION-INDEX.json`.

Original acceptance: 139,149 bytes, SHA256 `4e4aa180f72db7c683e9b05db1785e8ffa9575f8cd5d95261a4c656b4eb02e16`.
Original campaign report: 4,475 bytes, SHA256 `f56ee520749fca5ec3179463d000c05427f940710c51ceeba1fdc308e38245e5`.
Original installation stdout: 2,936 bytes, SHA256 `83e5c678f24a4eacd7f05dab59f25a19739e968f3d5a20eb0f3823f3405d6fc8`.

This evidence commit changes no production source, source contract, deadline, expected result, installation, or original failure report. It does not qualify common E, a later common candidate, or the whole worker.
