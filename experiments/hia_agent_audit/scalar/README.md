# Four paired measurements of an HIA scalar function

The function returns the low byte of `(x xor 90) + 46`. The initial Core spells the final operation as two wrapping additions by 17 and 29. The second Core folds them into one. The C++ and Rust controls use the folded expression throughout.

The first three comparisons used [d458514](https://github.com/TrillionniumFoundation/Hepta/commit/d458514b6da89bdd1bdbee4576d32af46f5fbaae). The fourth used [1d4bfca](https://github.com/TrillionniumFoundation/Hepta/commit/1d4bfcaea9e2799c140d08c49f7ac9e2e4c31283). The unchanged planned ELF is byte-identical across the two checkouts. All four trials used the same measured Rust and C++ images and caller. Each table cell gives the median of 24 paired time ratios. Smaller values favor the candidate. The two numbers in a cell refer to permuted bytes and mostly zero inputs, in that order.

| Change within the pair | Machine text in bytes | Candidate / previous | Candidate / Rust | Candidate / C++ |
|---|---:|---:|---:|---:|
| [Fold two adds, ordinary compiler](measurement.json) | 198 → 172 | 0.9223 / 0.9181 | 1.5746 / 1.5782 | 1.5725 / 1.5746 |
| [Fold two adds, explicit leaf producer](leaf-measurement.json) | 62 → 46 | 0.9984 / 0.9992 | 1.0004 / 0.9993 | 0.9999 / 0.9997 |
| [Folded Core, ordinary to leaf](abi-measurement.json) | 172 → 46 | 0.5853 / 0.5946 | 0.9920 / 1.0022 | 1.0030 / 0.9998 |
| [Folded leaf, register to immediate](explicit-measurement.json) | 46 → 28 | 1.0001 / 0.9995 | 0.9989 / 0.9995 | 1.0007 / 0.9993 |

The third comparison changes the whole lowering path, including the public wrapper and register plan. It cannot identify a register-only effect. Both sides have a 13,160-byte ELF. The fourth fixes Core and register choices. Its shorter instruction sequence did not show a consistent timing gain. These small functions are dominated by call overhead. No measured runtime here includes optimization search, verification, linking or deployment.

## Check the data

Run `python3 -IB validate.py` from this directory. It joins the compiler observations and exact artifacts, checks the four timing schedules and recalculates the summaries. This offline step does not run programs or solve the proofs again. The [ordinary](proof.json), [leaf](leaf-proof.json) and [immediate](explicit-proof.json) summaries include the proof query digests. Private build receipts include machine-specific paths, so only their digests are retained here.

The [driver](measure.py) compiles C++ with GCC 15.2 and Rust with rustc 1.100 on the measured machine using native CPU tuning, optimization level 3 and LTO. The [caller](caller.cpp) checks 256 byte inputs with two upper-bit patterns per library, then checks the sum from each timed sample. Four warmups precede 24 rounds with balanced route order per distribution. Every timed sample contains 1,048,576 indirect calls. The AMD Ryzen AI Max+ 395 host had CPU affinity pinned for this process. Frequency and unrelated load were uncontrolled. Times from separate trials should not be divided.

## Rebuild from reviewed sources

Use two clean, complete Linux x86-64 checkouts and separate cold reports from the exact revisions above. Use Python 3.12, Z3 4.15.4.0, GNU ld, Rust and GNU C++. Run the following commands in this directory with absolute paths. Set `A` to the first checkout, `B` to the second, `C1` and `C2` to their corresponding cold JSON reports and `W` to a new external work directory. Each cold report has its sibling directory ending in `.cold`. The manifest digests below identify freshly built local test producers. A release needs separate review of its expected pins.

```sh
set -eu
mkdir "$W"
test "$(git -C "$A" rev-parse HEAD)" = d458514b6da89bdd1bdbee4576d32af46f5fbaae
test "$(git -C "$B" rev-parse HEAD)" = 1d4bfcaea9e2799c140d08c49f7ac9e2e4c31283
build_producer() {
    python3 -B "$1/tools/build_hia_$2.py" --compiler "${3%.json}.cold/qualification.evidence/B3.image.bin" \
        --cold-report "$3" --output "$W/$4" "${@:5}"
}
digest_file() { sha256sum "$1" | cut -c1-64; }
build_producer "$A" core_json_cli "$C1" cli --output-profile elf
build_producer "$A" scalar_leaf_native "$C1" reg
build_producer "$B" scalar_leaf_native "$C2" reg2
build_producer "$B" scalar_leaf_immediates_native "$C2" imm
P="$W/cli/compiler-manifest.json"
Q="$W/reg/producer-manifest.json"
R="$W/reg2/producer-manifest.json"
S="$W/imm/producer-manifest.json"
python3 -IB build.py --root "$A" --manifest "$P" --pin "$(digest_file "$P")" --output "$W/ordinary"
python3 -IB plan.py --root "$A" --manifest "$Q" --pin "$(digest_file "$Q")" --input "$W/ordinary" --output "$W/leaf"
python3 -IB match.py "$W/ordinary" "$W/leaf" "$W/abi"
python3 -IB explicit.py --root "$B" --v1 "$R" --pin1 "$(digest_file "$R")" --v2 "$S" --pin2 "$(digest_file "$S")" --output "$W/immediate"
cmp "$W/leaf/candidate.so" "$W/immediate/original.so"
for arm in ordinary leaf abi immediate; do
    python3 -IB measure.py "$W/$arm" > "$W/$arm-timing.json"
done
```

Use Bash for the function above. Run the timing stage only with trusted, locally built libraries. Rebuilding on another platform or with another linker may change the output hashes. Retain new timings separately.

## How many calls pay for a search?

[payback.py](payback.py) pairs the original measurement with the proposed
one within each round and input distribution. For a one-time wall cost
C and recurring overhead h, use the measured time difference per call
minus h as the margin m. For a positive m the smallest integer number of
calls with strictly positive time savings is floor(C/m) + 1. A nonpositive
margin gives no finite threshold for that comparison.

For illustration, let the extra work cost **one second** in total. The
following uses the smallest margin in all 48 observed pairs. This is a
sensitivity analysis of the recorded sample, without a probabilistic
guarantee for new calls. It applies to batches using the measured direct
ABI. Sending a separate MCP request for every byte has a different cost.

| Change | Faster pairs | Calls to recover 1 s | With 0.5 ns additional cost per call |
|---|---:|---:|---:|
| Fold two additions in ordinary code | 48 / 48 | 8,641,777,515 | No finite threshold |
| Fold two additions in leaf code | 35 / 48 | No finite threshold | No finite threshold |
| Same folded Core, ordinary to leaf | 48 / 48 | 1,272,534,424 | 3,498,541,963 |
| Register to immediate | 28 / 48 | No finite threshold | No finite threshold |

In the third comparison the median paired gains are 1.080 ns per permuted
call and 1.066 ns per mostly-zero call. Neither Rust nor C++ has a strictly
positive margin in favor of the HIA candidate across every pair, for any
of the four comparisons. These measurements do not establish template
selection, context search, verification or deployment costs. Real adoption
must account for them separately, including unsuccessful proposals,
retained proof checks and recovery costs. A conditional threshold cannot
satisfy the service's strict net-benefit condition.

```sh
python3 -IB payback.py --wall-ns 1000000000
python3 -IB payback.py --wall-ns 1000000000 --extra-ns-per-call 1/2
```

The retained [base](payback.json) and [additional cost](payback-plus-half.json)
observations include both distribution-specific medians and all-pair
thresholds. The input cost is illustrative and can be replaced at the CLI.
