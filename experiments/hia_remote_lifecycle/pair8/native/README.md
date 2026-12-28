# Observing issued Pair8 bytes on Linux x86-64

The [build gate](../../../../docs/HIA_PAIR8_WORKER_REVIEW.md) issued 40 build
and 40 native verification receipts. [Shard 0](part-0.json) and
[shard 1](part-1.json) cover 144 pairs. All 104 counterexamples stopped before
packaging. The 40 admitted combinations include 28 SMT equivalences and 12
canonical Core identities.

The [observation](observation.json) uses only the package inventory frozen
by the [static matrix](../static-publication-matrix.json). Before loading
anything the observer verifies the exact inventory, snapshots, receipt pins,
five machine queries per build, regenerated proofs and closed ELF layouts.
It uses a sealed file per package. Before and after the batch it checks
device, inode, offset, entry address, mapping permissions, all eight function
bytes and every byte of the 4 KiB executable page. Forty crossed handles
with identical bytes were refused.

Each candidate runs on 65,536 ordered byte pairs, 100 ordered boundary cases
and 1,024 seeded u32 cases, including repeats. All 2,666,400 calls agree with
independent evaluation of both source expressions. The output digests also
match the separately loaded identity cases for both baseline and candidate.
Two processes produced identical reports with SHA-256
`4ed23bb1e892e1f2d0b12d80da4f7af0cceeddd6d4fb82272a84ddd87ff37f0e`.
The 21 offline controls rejected wrong pins, changed evidence, invalid claims
and incomplete inventories without loading any image.

## Reproduction

Use Linux x86-64 with 4 KiB pages, Python 3.12, Z3 4.15.4 and the pinned GNU
linker. Set HEPTA to the absolute path of the clean
[f28961a](https://github.com/TrillionniumFoundation/Hepta/tree/f28961aebb93b4eedc4ccf6534a79ef09e1e5b6e)
checkout. Run from this directory in a checkout with the same implementation.
Set T to a fresh private directory path. Protect both shard hashes at
acquisition. The public summaries cannot replace the original private records.

```sh
set -eu
umask 077
mkdir "$T"
for i in 0 1
do
    python -IB matrix.py --hepta "$HEPTA" --index "$i" --retain "$T/keep-$i" > "$T/part-$i.json"
done
p0=$(sha256sum "$T/part-0.json" | cut -c1-64)
p1=$(sha256sum "$T/part-1.json" | cut -c1-64)
python -IB test_retained.py --directory "$T" --part-sha256 "$p0" "$p1"
```

In an approved native test environment, use the retained test builds for
both observations. New acquisitions have distinct receipt digests.

```sh
set -eu
for i in 1 2
do
    python -IB observe.py --observe-pinned-test-builds --directory "$T" --part-sha256 "$p0" "$p1" > "$T/observation-$i.json"
done
cmp "$T/observation-1.json" "$T/observation-2.json"
```

The static receipts retain their original scope. The observation does not
update a Worker ledger, measure a speedup, bind a deployment baseline or
grant adoption or deployment authority. Two observations of a page cannot
establish continuous integrity, future calls or production loader behavior.
The operating system, loader, local process and test code remain trusted.
