# Exact frontend and guarded-word cold / delivery readback

This is an evidence-only child of delivery commit
`c3796719e1a57028d33ae3de28a67a39c14466d1` (tree
`b12552eafd58fa5fe742761ad9228889cde56f2c`, PR #1161). It changes no product
source, native input, catalog, test, workflow, or execution budget. Do not use
this evidence commit as the product candidate.

The actual source-head executions below used
`85a66ead02ef996a2988be86e8522a2afe434549`, tree
`1bf17dacfd25c56bc6f08ee8aa68d4ccb970ca2b` (PR #1159). The delivery child
preserves all 8,696 tracked paths and freezes thirteen outputs from that
source's normal derivation. Only two binary blobs and their two manifests
change. The other nine delivery blobs and modes remain equal to the parent.

## Original complete cold execution

- Original run: https://github.com/TrillionniumFoundation/Hepta/actions/runs/47331203746
- Original job: https://github.com/TrillionniumFoundation/Hepta/actions/runs/47331203746/job/145034987063
- Original artifact: 15840570168, 571,620,200 bytes, SHA-256
  `ade4881f04af77e18840ee836b026a7ef43cfec23b2b92972aa2b861fb822b51`.
- Exact source closure: 1,910 files / 346,761,421 bytes, fully matched to the
  frozen Git blobs and source-manifest hashes. Exported files have their
  original read-only filesystem modes; those are not called identical to
  the original Git source modes.
- All 60 original phases / 479,882 nodes and 14 original checks completed.
  All 60 full journals and all 60 sealed phase archives were decoded and
  reconciled to the original plan catalog and ordinary file copies.
- Original cold owner: 132.560655125 seconds within the unchanged 180-second
  work limit; cleanup 0.004900663 seconds within the unchanged 3-second limit.
  Original raw owner bytes bind exit 0, no timeout, ECHILD, and zero remaining
  processes. The separate seven-stage construction in this run took
  42.236074061 seconds with 0.004089637 seconds cleanup.
- B1, B2 and B3 are each 641,344 bytes, SHA-256
  `acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9`.

The complete large artifact exceeded the connector's fixed download size.
The separate frozen observer commit
`08871a73a440894aa3966835109a3d8a128b50cd` read it through the normal GitHub
Actions artifact API with `actions: read` and `contents: read`. That observer
executed no artifact image or artifact script and replayed no original job.
Its run 47333843972 / job 145044042511 succeeded. Every one of the 4,684
original ZIP members / 2,145,854,800 uncompressed bytes was read completely
and checked for CRC, SHA-256 and Git blob identity.

The returned text artifact 15841082161 is 4,924,295 bytes, SHA-256
`2c34471efdfd28fadffce45b605eea941bbd56b77b06febc0da752a950e05c7c`.
All 76 returned files / 31,750,550 bytes were independently read. The second
pure observer in `observers/crosscheck_returned_text.py` passed and reconciled
all 67 full run tables: 25,091 cold child records and 489 construction child
records. It also rechecked all source, member, phase, raw-owner, catalog,
report and compiler links. Child elapsed sums are nested measurements and
must not be added to owner wall time.

This tree retains the complete inventory, source map, original metadata,
raw owner bytes, full aggregate readback, execution logs, and all returned
table pins. All 67 complete run-table files are preserved unchanged under
`cold/run-tables/`, as well as in the named returned text artifact and local
complete text checkpoint. The table pins in `cold/post-readback/RESULT.json`
identify every original byte string. They are not replaced by selected
fastest rows or sampled results.

## Original normal derivation and thirteen delivery inputs

- Run: https://github.com/TrillionniumFoundation/Hepta/actions/runs/47331203609
- Job: https://github.com/TrillionniumFoundation/Hepta/actions/runs/47331203609/job/145034987476
- Delivery artifact 15840067586: 508,639 bytes, SHA-256
  `f47530c4c8d5b013bfac4f46c5ac5f8b667cff3a48fd8b04c85256e45c90a151`.
- Evidence artifact 15840941099: 61,864,614 bytes, SHA-256
  `53299883f31c6ac072a6931aa6777dca47379d9111a46a9a7f3d7114f0d70d18`.
- All 1,033 original evidence members / 241,908,681 uncompressed bytes,
  all six reports, seven journals / 5,394 records and 51 constructed products
  were read and bound. This separate constructor used 86.285626268 seconds
  of its original 180 seconds and 0.006935665 seconds of its original
  3-second cleanup limit, with exit 0 and ECHILD.
- Thirteen delivery members total 4,756,752 bytes. A fresh, read-only remote
  Git checkout of c379 fetched every complete byte string and mode and
  matched all thirteen to the actual original CI tar members. The remote
  readback took 59.374417545 seconds and executed no native image and no
  `git add` or `git commit`.

The current native authority remains 115,086 bytes / SHA-256
`6c78183b76f8e322552a43a31c5be2a3fa9cafd94ec64a939c06411d5e377e45`.
The protocol catalog remains 233,965 bytes / SHA-256
`bc2f7371ba118e25a99b76f4cd81ac99417e061ab4cf21c75f51ebc13efd7b26`.

## Scope and pending common execution

The original compiler cold boundary and normal source derivation passed.
The new delivery inputs are fully frozen and independently read back.
Installation, the complete default/false distribution pair, real Rust MCP
business tools, adoption, rollback, restart, actual loaded Agent artifacts,
and the held-out study require the next exact common runtime/source pair.
This evidence does not grant those qualifications.

The independent install-trace A/B did not establish a benefit from the
proposed guarded capture strategy. That strategy is not added to c379;
the existing strong trace remains. Its earlier timeouts and all predecessor
cold failures keep their original records. A local presentation-only probe
of this returned evidence first failed because it treated a list-shaped
catalog as a mapping; the original artifact and reader result were unchanged.
The corrected complete cross-check is separately recorded under its own
name. No original failed or unknown business request was replayed here.
