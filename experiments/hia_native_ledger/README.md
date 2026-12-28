# Native installed-release ledger build

The tested base was `f6bdcee633f6220aa2a54fa3962f944818002c84` and the
product tree was `daf75d078f5e12beb01f4c9c9ed1d2717665b48a`, before these
experiment files. `products.sha256` enumerates all eight product files
relative to the source root. The cold support document is generated.
Regenerate that document and rerun cold admission when integrating with
a different upstream tree.

## Scope and results

The original builder keeps its default route. Supplying the trusted v3
source-builder record and its expected digest selects nine sealed HIA
processes. The existing source-envelope program prepares a standalone
HIA command for compilation. That command writes a ledger-specific source
bundle, the builder compiles the original ledger assembly, and the v3
digest program hashes the actual compiler, image and source. The command
emits the canonical JSON and derives its decimal image extent directly
from the returned image bytes.

The audit refused hosted compilation and host rendering of runtime
manifests. Independent observation confirmed the executable, operation,
seals, input, output and sequence for all nine invocations. The native
route and the original route produced identical 99,429-byte images and
403-byte manifests. The image SHA-256 is
`b8c912b75456ed0858f71c770cca7b4f1355d7f5236c7175080552602290d1c3`.
It differs from the older helper qualifier's default pin. Both new builds
were explicitly qualified with their own fresh image digests. The original
fixture, its pin and the original qualification scripts were unchanged.

Both paths passed all 18 policy tests and all 9 helper tests. Each produced
36 policy observations and 50 helper observations. The comparison checks
the test identities and recorded process outcomes. Timing, PIDs, private
journal state and other per-run observations remain in raw reports.
Another 14 ledger tests and 12 existing component tests passed, for 53
distinct test IDs. The strict audit also covered 20 refusal and publication
cases, including partial timeouts, altered outputs, stale pins, changed
evidence and competing replacements.

The cold gate passed all 11 checks in 68.30 seconds. A second
clean checkout ran the full script independently. It passed all 11 checks
in 98.75 seconds. Both runs used the original 180 second limit. The
stable product, test, refusal and observation counts matched across runs.
See `replay.json` for the independent cold and builder receipt identities.
`report.json` contains the first run's path-free projection. The additional
`bounds.json` checks 12 successful direct requests and seven refusals.
They include eleven image lengths through the standalone limit, a full
1 MiB source package, wrong versions and one-byte overruns. No altered
source or image was executed or published.

A separate integration check selects the existing native filesystem
publisher inside two private ledger builds. The three published files
matched the ordinary publication path. The race case ran all three native
withdrawals in reverse order. It preserved the competing manifest and
removed the two owned links. The publisher itself was constructed by its
current hosted builder. See `publisher.json`.

The host retains admission, command transport, independent validation,
diagnostic JSON, journal and process adapters, and final publication.
All helper tests used fresh local journals, synthetic local authority and
the original archived prepared subject. No live Worker dispatch, activation,
lease removal on a deployment, retirement or deletion is authorized here.
The checks do not qualify a complete production Worker lifecycle.

## Concurrent process comparison

The [integrated d4d84c5 run](recheck-d4d84c5.json) passed all underlying
tests on the first run. The original observer then rejected opposite
winner orders in `test_independent_processes_have_one_sequence_winner`.
The ordinary policy observed exits 0 and 73. The selected policy observed
73 and 0. Both children were reaped in each run. The original qualifier
requires exactly one success and one conflict.

The updated observer identifies that test by name and requires two distinct
positive PIDs, both original children reaped and exactly those two outcomes.
All other 12 exits remain ordered. Helper observations remain ordered too.
The observer was rerun against the same unmodified qualification reports,
then completed the command and publication checks. The 53 distinct tests
and 20 refusal cases passed. Run `python3 -IB experiments/hia_native_ledger/test_race.py`
from the repository root for the ordering and failure tests.

## Reproduction

On Linux x86-64 use the project prerequisites and an executable private
filesystem supporting O_TMPFILE. Set `SEED` to the reviewed HIA compiler's
absolute path, leave HIA selectors unset and run
`bash experiments/hia_native_ledger/run.sh` from the source root. It retains
the cold receipts, diagnostic bytes, qualification observations and test
logs under the printed directory. For deployment, source-builder pins
must come from an independently trusted source. The script uses its own
fresh fixtures for testing.

Use `python3 -I -B experiments/hia_native_ledger/bounds.py "$work"` for
the direct command checks, substituting the printed directory. Run
`python3 -I -B experiments/hia_native_ledger/publisher.py "$work"` once
per output tree to exercise the private native publication test. To compare
two independent runs use
`python3 -I -B experiments/hia_native_ledger/compare.py "$first" "$second"`.
