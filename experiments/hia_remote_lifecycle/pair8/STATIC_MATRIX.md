# Static publication matrix

Run the [local matrix](qualify_publication_matrix.py) against the trusted checkout containing the matching ordinary Worker. Use the selected Python environment, Z3 4.15.4 and GNU ld. No SSH credentials or Rust process are needed.

```sh
python -IB qualify_publication_matrix.py --hepta "$HEPTA" > "$NEW_RESULT"
```

The matrix freezes one ordinary Worker context per baseline and imports all twelve selector programs in each context. It asks the actual in-process Worker for both Core admission and behavioral equivalence on all 144 pairs. The 104 counterexamples stop before packaging. Each of the remaining 40 cases registers an original draft. Three fresh processes review the upload, publish it to a new destination, and recheck the published bytes. The static gate consumes the original journal and retained proof in the same Worker store.

The unchanged 12 cases require exact canonical Core identity and record zero original Worker SMT queries. The 28 changed but equivalent pairs require a full match to the original Core SMT queries. Both routes regenerate all package proofs, including the five machine obligations. The inventory digest covers all 40 package digests indexed by source and image. The matrix exercises a local Python installation only. It does not measure execution, exercise an MCP transport or enable checked release.

The [first run](static-publication-matrix.json) completed in 315.56 seconds. A second clean working directory produced identical fields apart from elapsed time (228.90 seconds). Neither run used a remote Worker. The SSH publication fixture at 13b28c2 remains a separate, earlier subject.
