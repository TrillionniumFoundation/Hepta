# Job entry replay on the stateful controller build

This directory retains the original job entry qualifier identified by the
[recovery record](../../docs/HIA_STATEFUL_CONTROLLER_RECOVERY.json).
The Git blob is `94f3e57feefb5f07ebc09720a7f4b6503abdc774`.
The SHA-256 of the qualifier is
`27e6a628c9c4965614bc777bfe8b4fd307f30bc4daec6d6100a9f6a99e486f52`.
The measured [component records](../../docs/evidence/hia-native-f94386a/components.json)
bind this driver to the actual job entry produced on f94386a.

On Linux x86-64 with the original GNU assembler, object tools and tracing
support, use a fresh private directory and run the original component tests.
The separate entry qualifier must receive the resulting executable.

```sh
D=$(mktemp -d)
python3 -IB tools/qualify_hia_controller_stateful.py --output "$D/stateful"
python3 -IB experiments/hia_controller_components/qualify_hia_job_entry.py \
  --entry "$D/stateful/packed/hia-job-entry" --output "$D/entry"
```

The entry test checks exact framing, transport, argument bounds and sealing.
It uses controlled children. Submit, observation, cancellation, launch and
real controller installation have independent acceptance criteria.
