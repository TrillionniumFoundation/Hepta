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

## Reproduce the private v26 installations

Both runs installed the same 19 roles plus the v26 manifest. The package
SHA-256 is `7b34d31bd1bf5a5d769843ec3902bed94d7ac6a77111e8bbf8dc5c3bddcc247b`.
The installer recorded 87 exec calls per run. Its trace contained no Python,
shell or C compiler. The outer test harness uses Python.

Use a clean f94386a checkout as `ROOT`. Place the original
`qualify_hia_controller_stdio`, `qualify_hia_controller_stateful` and
`build_hia_controller_install_tools` folders under `COMPONENTS`, each with
its original `REPORT.json` and products at their recorded paths. Use the
[three schema executables](../hia_schema_controller/README.md) in `SCHEMAS`.
Each run needs a fresh directory outside the checkout.

```sh
python3 -IB experiments/hia_controller_components/assemble.py \
  --source "$ROOT" --components "$COMPONENTS" --schemas "$SCHEMAS" --output "$DEST"
python3 -IB docs/evidence/hia-native-f94386a/check_controller.py
```

The replay checks all 23 inputs against the measured byte inventory before
invoking either original installer test. It rechecks every installed role.
Of the 36 negative controls, missing and symlinked roles exited 74,
and the other 34 exited 65. None wrote output or published a package.
The public checker compares the [first](../../docs/evidence/hia-native-f94386a/controller.json)
and [second](../../docs/evidence/hia-native-f94386a/controller-second.json)
receipts against component, catalog and schema records. Live Worker
traffic and production selection require separate tests.
