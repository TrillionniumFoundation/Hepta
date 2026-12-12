# Native source contract and constructor regeneration repair

The original native run at `177477c5d0c097446f4df90a1ae2a47e1ff7f5b4` stopped during stage s6. Its HIA contract producer had returned successfully, but the produced complete contract disagreed with the committed contract at 30 source hashes. The failed native owner exited 74 without timing out.

This change installs the exact 371,742 bytes recovered from that actual native stdout, after checking the complete 1,877-file map against the current native authority and preserving every metadata field. It does not manufacture the output with the hosted writer, change source membership, increase a deadline or transfer the failed run into a successful cold qualification. The producer's input self row was the existing committed contract; the native producer excludes that self row from its output map.

The constructor author now reapplies the existing strict nominal request admission and command dispatch transforms to its freshly authored complete owner. Both transforms still validate their complete predecessor bytes. Empty-directory and repeated regeneration reproduce all three retained output files without reading predecessor fixtures or copying an existing generated owner.

The repair passed 34 contract, input-capture and constructor source tests on CPython 3.12.16, with zero failures, errors or skips. A fresh complete native cold run and all downstream release, installation, Worker, MCP and adoption gates remain required.

The machine-readable [repair record](native-contract-repair.json) identifies the original artifact, exact journal member and record, product hashes and changed paths. Original failure: [workflow run 48811819742](https://github.com/TrillionniumFoundation/Hepta/actions/runs/48811819742), [native job 150076901757](https://github.com/TrillionniumFoundation/Hepta/actions/runs/48811819742/job/150076901757).
