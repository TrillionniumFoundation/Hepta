# Installed machine encoder and proof replay

Twelve isolated Linux x86-64 installations used the original cold gate and
a clean checkout at the stated revision. The encoder manifest was identical
on all twelve. Python admitted the sources and supervised Worker processes.
No production release was selected.

| Source | Construction | Worker requests | Native children | Independent borrowed queries | Seconds |
| --- | --- | ---: | ---: | ---: | ---: |
| 9c71ac0 | [Ordinary](9c71ac0-ordinary.json) | 126 | 18 | 0 | 82.396 |
| 9c71ac0 | [HIA source builder](9c71ac0-builder.json) | 126 | 18 | 0 | 82.269 |
| d133a71 | [Ordinary](d133a71-ordinary.json) | 180 | 24 | 100 | 138.394 |
| d133a71 | [HIA source builder](d133a71-builder.json) | 180 | 24 | 100 | 120.566 |
| 67e4f77 | [Ordinary](67e4f77-ordinary.json) | 180 | 24 | 100 | 124.573 |
| 67e4f77 | [HIA source builder](67e4f77-builder.json) | 180 | 24 | 100 | 124.581 |
| 5765a0b | [Ordinary](5765a0b-ordinary.json) | 180 | 24 | 100 | 146.570 |
| 5765a0b | [HIA source builder](5765a0b-builder.json) | 180 | 24 | 100 | 147.128 |
| 6097a49 | [Ordinary](6097a49-ordinary.json) | 180 | 24 | 100 | 162.417 |
| 6097a49 | [HIA source builder](6097a49-builder.json) | 180 | 24 | 100 | 173.648 |
| b1e1933 | [Ordinary](b1e1933-ordinary.json) | 180 | 24 | 100 | 155.080 |
| b1e1933 | [HIA source builder and writer](b1e1933-builder.json) | 180 | 24 | 100 | 165.214 |

The first revision uses a shorter gate. Each trial installed and verified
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

## Independent package checks

The twelve installations produced 2,052 Worker calls, 276 owned child executions
and 1,000 borrowed solver replays. Times include different workloads and
concurrent activity. They are descriptive observations.

At [5765a0b](5765a0b-pair.json) and [6097a49](6097a49-pair.json), the
selected build also checked seven installer and nine selector commands.
It re-read the sealed command results before installation and again after
rollback. Each pair compared six distinct files across the two build
directories, including both complete package streams. The public checker
joins the private report digests, builder identity and source receipts to
the paired products. Private paths are omitted.

For 6097a49 the four Core workflow steps ran consecutively on a private
Linux host. The owner step ran the ordinary and selected routes with 21
tests each. The selected encoder step used the source builder from the
owner step and the captured digest of the ordinary report. This was a
local replay of workflow commands. GitHub runner status is independent.

## HIA package writer

At [b1e1933](b1e1933-pair.json) the same four steps ran with a new
[writer](../../examples/hia_bootstrap/encoder_package.hepta). The selected
builder compiled it from the checked source. Two HIA source-envelope
commands framed the source. One builder call, four payload length
commands and two writer calls emitted both full HIAREL01 packages.
Their 239 and 39,831 bytes matched the independently constructed
ordinary packages. The gate parsed each field before installation and
checked the original command streams and both files again after rollback.
The host still serializes the profile JSON, supervises the commands and
checks identities.

[The writer trial](writer.json) extracted the exact executable from the
retained build stdout. Of 414 calls, 54 emitted the expected bytes and 360
returned 2 with empty stdout and stderr. The two profile families share the
empty truncation input, giving 413 unique requests. Both accepted exactly
1 MiB of output and refused one additional byte. Use
`python3 -IB writer_controls.py "$CHECKOUT" "$SELECTED"` on GNU/Linux
x86-64 with the original clean b1e1933 checkout and the selected output
directory of the paired workflow.

## Verification

Run `python3 -ISB verify.py` from this directory in the source checkout and `python3 -ISB test_records.py` here.
The offline checks cover the published records and reject 34 altered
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
or pass the workflow builder build.json as a second argument
to bind the three build records and replace private release roots with
their leaf names. The original report digest is preserved. Times and
private paths can differ on repetition.
