# F25 original Source 72 and 73 complete raw evidence

This packet preserves all 153 original artifact members (3,253,557,844 decoded
bytes) from run `47326978365`, attempt 1, source job `145020535745`, artifact
`15847317694`. The frozen source is `524da27dc40a5f88911699710be27be7696259ab`.
The original eight-test suite and independent readback passed. This is a Source
and VM result; it does not qualify a complete native stack or F26.

The original 193,340,491-byte ZIP was completely read and SHA-256 checked before
the workspace disappeared. All member bytes were placed in a 6,750,603-byte
zstd tar packet and all 13 canonical base64 carriers were created and freshly
read from Git before that loss. Every carrier was freshly read again after
recovery. The ZIP container itself is not reconstructed or included here.

`complete-raw-readback.json` records the second complete raw read: all 153 member
names, sizes, CRC32, SHA-256 and Git content identities. `receipt-readback.json`
records the new independent receipt cross-check after recovery: original eight
tests, six natural process seals, 82 complete raw file references, consistent
586 source pins, four complete 760,288,413-byte observation streams and four
complete 6,243,557-byte terminal streams. The new reader does not repeat the
pre-loss Git source mapping; this boundary is explicit in its report.

The first complete semantic reader and its serialized report were lost with the
workspace before upload. Their prior tool observations are recorded separately
in `CUSTODY.json`; the current readers do not impersonate those missing files.
Every original artifact member remains recoverable from the Git carriers.

To inspect data in a fresh copy of this directory, with Python and zstandard:

```bash
python -I -B reconstruct_complete_raw.py
python -I -B read_recovered_raw.py
python -I -B read_recovered_receipts.py
```

For a new read, use a fresh output copy without `selected/` and the generated
`complete-raw-readback.json` / `receipt-readback.json`. Preserve the committed
reports separately. The raw reader uses exclusive creation and never executes
an archive program. No original gate is rerun and no deadline is changed.
