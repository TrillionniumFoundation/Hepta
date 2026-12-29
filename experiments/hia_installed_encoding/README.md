# Installed machine encoder and proof replay

Four isolated Linux x86-64 installations used the original cold gate and
a clean checkout at the stated revision. The encoder manifest was identical
on all four. Python admitted the sources and supervised Worker processes.
No production release was selected.

| Source | Construction | Worker requests | Native children | Independent borrowed queries | Seconds |
| --- | --- | ---: | ---: | ---: | ---: |
| 9c71ac0 | [Ordinary](9c71ac0-ordinary.json) | 126 | 18 | 0 | 82.396 |
| 9c71ac0 | [HIA source builder](9c71ac0-builder.json) | 126 | 18 | 0 | 82.269 |
| d133a71 | [Ordinary](d133a71-ordinary.json) | 180 | 24 | 100 | 138.394 |
| d133a71 | [HIA source builder](d133a71-builder.json) | 180 | 24 | 100 | 120.566 |

The two revisions have different gates. Each trial installed and verified
the reference and encoder packages. Every stage ran the repeated-call and
depth-four scalar cases. The output images matched through activation,
encoder selection and rollback. The backend identity changed and returned
to its original value. An altered package and three stale selections failed
as required. Each pair used the same cold report. All three members of
each selected build recorded one source builder and zero Python compiler
children.

At d133a71 the Core workflow also requires `--include-borrowed`. While
the installed encoder was active, each run checked the word and ranges
profiles. Each profile refused evaluation without the native proof,
adopted generation one, rolled back with a lease held, used the lease on
reopen and refused it after release. The checker replayed the five original
issuance queries and 45 execution queries from each private Store.
The targets were one and two borrowed regions with unchanged Core.
The result covers those workloads and the scalar cases. It does not grant
whole-compiler execution authority or change the default Worker.

## Verification

Run `python3 -ISB verify.py` and `python3 -ISB test_records.py` here.
The offline checks cover the published records and reject 15 altered
observations. Only the original gate with its private evidence performs
the solver replays. To reproduce, use a fresh checkout and the matching
compiler image and cold report. For the earlier revision omit
`--include-borrowed`. Set OUT to a fresh private directory outside
the checkout and use the Python environment with Z3.

```sh
python -B tools/qualify_hia_machine_encoding_release.py --include-borrowed \
  --compiler "$B3" --cold-report "$COLD" --expected-head "$(git rev-parse HEAD)" \
  --output "$OUT/release"
```

For the selected path build the v3 source builder at `$OUT/builder` with
the native source envelope and runtime manifest. Pass its build.json and
digest via `--source-builder-manifest` and `--source-builder-manifest-sha256`
on the release command. Run `python3 -ISB project.py "$OUT/release"` here
to bind the three build records and replace private release roots with
their leaf names. The original report digest is preserved. Times and
private paths can differ on repetition.
