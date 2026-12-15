# Current public proof release source profile

`current-public-proof-composition-v1` explicitly binds the release graph and Q2 catalogs to the actual current public-proof products. It does not grant complete release, cold-build, installed-rebuild, Worker, formal-refinement or production qualification.

The exact predecessor is `257f9665bbd2eb1db3ea2ad0680ced891455d351`. Current evidence belongs to `71c50a952343a709ffb2aab74631488ebd627a77`: two complete native constructions, 110 original native calls, four byte-identical products and six actual finite semantic consumers. Three original evidence files retain their complete bytes and fixed SHA-256 pins. The author does not repeat those native executions.

## Changes

The proof graph retains 943 nodes, 346 comparisons and four publications. Thirty typed identity literals and two kit-prefix slice extents change. Capture names, double-compilation comparisons, native run order, publications and all other operands remain. The complete graph is still 54,202 bytes. The rank-consumer graph retains 954 nodes and two publications; only its imported facade length and digest change.

The proof Q2 catalog changes record 1. The constructor Q2 catalog changes records 1 and 2: its normalizer and scalar-proof product respectively. Each selected record changes only the complete product length and four full-width u64 SHA-256 words. The current scalar-proof product is 3,483,371 bytes; retaining the previous 3,481,995-byte scalar record beside a current normalizer is rejected. Constructor records 3 and 4, all other functions and all other operands remain. No native source-authority path is added. The existing metadata path stays in place, with a distinct schema/profile and complete recoverable old `constructor-dispatch-v99` metadata.

## Reproduction and remaining work

Run `python tools/hia_current_public_proof_release_sources.py --check`. It recovers all five complete predecessors, regenerates all current files from pinned evidence, compares the full source-profile document and repeats physical source reads. `--write` accepts only the five exact predecessors and writes only those five files plus their profile. A mixed old/current endpoint is rejected.

The ordinary constructor selector still has its separate 1,889-source domain. This profile does not change that number or weaken its checks. Complete current source registration, actual native release-DAG execution, installed rebuilding and retirement of the older toolchain remain separate work. Source tests and six finite proof consumers do not establish checker soundness, whole-language soundness or Core-to-machine refinement.

Construction evidence: [5c8a89d](https://github.com/TrillionniumFoundation/Hepta/tree/5c8a89d183a5133be0daf9e580a1083749306df1). Original six-consumer evidence: [c1e72fc](https://github.com/TrillionniumFoundation/Hepta/tree/c1e72fc77708491dc27bb437f081939b3b353974).
