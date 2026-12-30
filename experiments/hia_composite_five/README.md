# Five nominal JSON programs to canonical primitive Core

This Linux x86-64 development replay targets the five nominal JSON examples in
Hepta revision `13127fddfeb53bae9c595f2df8f5b1cc92237fd9`. It builds 16
unchanged HIA kernels under `examples/hia_bootstrap/` with a pinned native
seed. The source, input and image hashes are in `pins.json`. It does not
execute the resulting examples or install any default selector.

Run with a trusted checkout, CPython 3.11+, and a trusted seed of SHA-256
`763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60`.
Use a fresh output path under an existing writable parent that permits native
execution. Allow about 1 GiB of free memory for the separate protocol arenas.

```sh
exp=experiments/hia_composite_five
timeout 240 python3 -IB "$exp/replay.py" --root "$HEPTA_ROOT" --seed "$SEED" --out "$OUT"
cmp "$exp/report.json" "$OUT/report.json"
```

The five `*.core.json` files have exactly the emitted bytes with no trailing
newline. `report.json` records the actual native entry counts per fixture.
These include continuation calls, especially the graph observer in JSON wire.
They do not measure speed or individual language operations.

## What the replay connects

The existing test in `tests/test_hia_nominal_json_constructor_ingress.py`
stops at an initial constructor request. The complete native-owner fixture in
`tests/test_hia_composite_outer_integration.py` starts with Python objects.
The ordinary public verifier still serializes dictionaries through Python
when given the output of `elaborate_program`. This experiment links the entry
and exit protocols in one isolated process.

1. HIA preflight, decode and canonicalize the submitted UTF-8 bytes. Use
   `nominal_json` to produce the constructor packet from the canonical source.
   Every subsequent graph custody check re-encodes it with HIA wire and packet
   tools and compares all bytes.
2. Load native type, task, constructor, function and outer manifests. Trap the
   18 host nominal fallbacks named by the integration fixture. Run through the
   final native object stream. HIA wire and packet images replace Python's
   recursive typed-packet encoding at the four producer modules. HIA wire and
   decode also replace type and task service JSON codecs. Within this step
   `json.dumps` is blocked and `json.loads` is restricted to exact bundle
   metadata. Kernel manifests use the existing Python loader.
3. Render Core with native unsorted wire followed by native canonicalization.
   Require equality with a second native sorted wire rendering. The wire
   ceiling in this experiment is 1 MiB. This smaller scope fits all five.
4. After all candidates return, remove selected manifests and patches, compare
   both structured and primitive bytes to `verify_program(json.loads(raw))`,
   and verify the emitted primitive bytes again. Only then save outputs.

Python still provides the image loader, buffers, scheduling, object/token
materialization, identity and descriptor tables, continuation frames and
graph observations. It also enforces structural budgets and independently
checks primitive Core. The run therefore demonstrates selected HIA semantic
owners and codecs on a fixed corpus. A standalone executable replacing the
host bridges, a proof across all inputs and a release qualification remain
outside this measurement.

## Recorded controls

| Input | Composite | Primitive | Core bytes |
| --- | --- | --- | ---: |
| cooperative_task | v1 | v6 | 24,919 |
| generic_owned_enum | v1 | v6 | 4,267 |
| partial_record | v3 | v7 | 1,312 |
| stored_loan_record | v1 | v6 | 1,781 |
| composite_v2 | v2 | v7 | 33,381 |

A duplicate field stops at native JSON preflight. An invalid module, an
unknown type and a missing record field stop in nominal processing. Replacing
the `u8` literal 17 by 256 in `partial_record` **still emits Core**. The
independent primitive verifier rejects that output with `E_HIA_TYPE`. Each
of the four single-token mutations also goes through the ordinary verifier,
which must return the same error code. The last case shows why a successful
lowering alone cannot confer execution authority.
