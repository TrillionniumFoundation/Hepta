# Choosing a verified HIA plan for a given amount of work

This is a local decision experiment with a fixed list of plans supplied by the caller. The proposer fills in register assignments for one reviewed Core. There is no model inference in the timed loop. It cannot select arbitrary machine bytes, issue a service receipt, activate a slot or approve a release.

The base producer, the explicit-register producer and the immediate producer receive the same folded Core. We rebuild all three with the current API at c53a47f. All three ELF files match earlier independent experiments, including the baseline. The 15 machine queries per run must return their expected results. Each fresh native caller checks 512 inputs per loaded function including nonzero upper bits. The offline checker joins the three artifact identities to those earlier builds, recomputes both data checksums and every decision, and exercises failures and equality at the cost boundary.

## Design

1. Pin the process to a logical CPU. Start the wall clock before checkout and manifest checks, HIA imports, proposal construction, three verified shared builds, receipt writes, caller compilation and discovery. All of those steps count against the local saving. Preinstalled producers, development work, cold bootstrap, preparing the original Core and any prior model or operator time are outside the clock.
2. Time 12 balanced rounds on permuted bytes after six warmups. Each sample has 1,048,576 indirect calls. A leaf has to win at least ten rounds and have positive lower median paired savings. Maximize this lower median, breaking an exact tie in favor of the register plan. Freeze the choice and timing rows on disk, then recheck identities and stop the search clock.
3. For a specified horizon, require predicted time saved to exceed the charged time strictly. With missing external costs the full-cost decision remains unknown. This is a recommendation for the observed local context only.
4. In a new process compare just the frozen winner to the base. Two warmups precede 32 paired rounds in alternating order, each with 134,217,728 calls per arm. The held-out 4,096-word buffer uses independent upper bits and a zero low byte forced on seven out of every eight words. The caller validates each sum. Both arms use the same indirect call loop. Only time in the hot loops contributes to the paired difference. The caller startup, warmup and process checks in this evaluation are outside the measured difference.

There is one expression, one repeated buffer per phase and one Linux x86-64 host. Repeating that expression does not give billions of independent examples. Shared CPU load and frequency are uncontrolled. The result covers transfer to another input distribution. Independent applications and end-to-end service time remain untested. An observed saving after this search is neither an estimate of token cost nor proof of future benefit.

## Observed seconds on AMD EPYC 9V74

| Search | Frozen plan | Search charge | Base | Selected | Saved after search |
|---|---|---:|---:|---:|---:|
| [1](run1.json) | register | 2.101 | 20.429 | 11.841 | 6.487 |
| [2](run2.json) | immediate | 2.438 | 21.438 | 11.500 | 7.500 |
| [3](run3.json) | register | 2.124 | 21.570 | 11.492 | 7.954 |

All 96 paired differences favor the selected leaf over the generic path. None of the three local-only decisions predicts a return for 3 or 1,048,576 calls. All three predict a gain at 4,294,967,296 calls. Since only the selected plan was tested on held-out data, these results cannot rank the two leaf plans against each other. All decisions with missing external costs remain unknown.

## Reproduction

Use a clean checkout of c53a47f1727609d48b5a8464fc41dfc03d2b9bc7 as ROOT, its successful cold report as COLD, a new directory W outside the tree and the interpreter with the project dependencies as PY. Run from this directory. Choose a logical CPU allowed on the host. Each producer is built once before the three independent searches. The pins bind these local builds for the experiment. Production would require independently reviewed pins.

```sh
set -eu
mkdir "$W"
build() {
    "$PY" -B "$ROOT/tools/build_hia_$1.py" --compiler "${COLD%.json}.cold/qualification.evidence/B3.image.bin" \
        --cold-report "$COLD" --output "$W/$1" "${@:2}"
}
build core_json_cli --output-profile elf
build scalar_leaf_native
build scalar_leaf_immediates_native
pin() { sha256sum "$W/$1" | cut -d' ' -f1; }
for i in 1 2 3; do
    "$PY" -IB run.py --root "$ROOT" --manifests "$W" --output "$W/trial$i" --cpu "$CPU" \
        --pins "$(pin core_json_cli/compiler-manifest.json)" "$(pin scalar_leaf_native/producer-manifest.json)" \
        "$(pin scalar_leaf_immediates_native/producer-manifest.json)"
done
python3 -IB check.py
```

The last command validates the retained observations in this directory. Fresh runs write their receipts, choice, artifacts and result into W. Run the build function in Bash.
