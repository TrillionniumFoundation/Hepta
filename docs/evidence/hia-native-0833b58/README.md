# Reproduction of the x86 scan release tree

The [candidate](https://github.com/TrillionniumFoundation/Hepta/commit/0833b58fbced0cbeac2c45b3349ad9474f9aa81d)
was checked as Git index tree `d92769721a294831243b315194c05d2e5cf61d43`
on two Linux hosts. The [passing cold receipt](native-gates.json) took
64.46 seconds on Ryzen AI Max+ 395. All 11 controls passed. The same
compiler bytes resulted in three generations. The modified input gave
a different successor. On another busy host [two trials](cold-failures.json)
hit the 180-second deadline, with six of eleven controls satisfied.
Both owners reported cleanup complete. A pass does not establish a
portable wall-time bound.

The native encoder and machine-plan suites ran 21 tests with both
matching-source fixtures. Each suite built and installed its own wheel
offline. Both ran without Python site initialization, with an empty PATH
and with the corresponding retained implementation disabled. The encoder
recorded 90 native entries across 16 operations. These tests cover existing
native routes alongside the [new x86 optimization](../../../experiments/hia_scan_release/README.md).

The [four wheel builds](wheels.json) all contained the same 520 member
names and bytes. The original zip files differed, with 206 changed member
timestamps. Rebuilding the two staged sources with SOURCE_DATE_EPOCH
set to 1798441812 produced byte-identical wheels. The four implementation
files matched the published checkout. The public check verifies the
recorded identities. Rebuilding requires the compilers and packaging tools.

Use an unchanged checkout, Python with pip, setuptools, wheel and jsonschema,
GNU binutils and an external directory on executable storage.

```sh
work=$(mktemp -d)
python3 -IB tools/replay_hia_selfhost_cold.py --output "$work/cold.json"
export HEPTA_HIA_MACHINE_ENCODING_COLD_REPORT="$work/cold.json"
export HEPTA_HIA_MACHINE_PLAN_COLD_REPORT="$work/cold.json"
export HEPTA_HIA_MACHINE_ENCODING_FIXTURE_EVIDENCE="$work/encoding"
export HEPTA_HIA_MACHINE_PLAN_FIXTURE_EVIDENCE="$work/plan"
python3 -B tools/run_hia_unittest_gate.py tests.test_hia_machine_encoding_native tests.test_hia_machine_plan_native
export SOURCE_DATE_EPOCH=1798441812
for owner in encoding plan
do
    python3 -IB -m pip wheel --no-cache-dir --no-index --no-deps --no-build-isolation \
        --wheel-dir "$work/$owner/fixed" "$work/$owner/installed-control/source"
done
sha256sum "$work"/*/fixed/*.whl
```

## Second-host recovery

On the host with the two timeouts, a [third cold trial](second-host.json)
under lower observed load passed 11 of 11 checks in 126.46 seconds under
the unchanged 180-second cap. The 21 native tests then ran without skips.
The two hosts produced identical compiler, machine-plan and encoder
images. Their installed execution outputs also matched. The original
wheel archive digests differ. These observations leave the cause of
the first two timeouts unresolved.

## Installed compiler from the published checkout

An independent [M3 chain](m3.json) at the published commit passed the
14-step [qualification](../../../tools/qualify_hia_m3_chain.py).
This is a separate cold run. Each of the three interrupted installs
withheld publication. Clean installations then completed for M3, native
Core and native JSON. The three Worker runs made 49, 51 and 73 calls.
Each produced the same 629,272-byte compiler object. The qualification
checks object emission and replay. Executing that emitted compiler and
qualifying a remote service are separate tests.
