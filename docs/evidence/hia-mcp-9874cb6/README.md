# Configured Worker discovery

One configured Mac controller read a separate Linux Worker's manifest and
eight pages of its tool catalog. Nine distinct jobs terminated successfully
with complete, durable stdout, empty stderr and matching request and
installation digests. The 451,950 catalog bytes matched the reference
catalog from Runtime ea03612. The controller connector listed eleven of
the twelve names. The extra Worker name was `hia_slot_status`.

The installation selected native helpers and kept selfhost compiler selection
off. These observations identify the installed bundle by its digests.
They do not establish that the installed Worker was built from Hepta 9874cb6.
No adoption, rollback, restart or deployment is covered by this receipt.

To reproduce the projection, use the original private capture and the exact
catalog bytes with `python3 -IB verify_discovery.py CAPTURE CATALOG`.
The capture contains the description, configuration projection, sorted
controller tool names and the ordered jobs with their request arguments,
acknowledgements, final states and exact log text. Keep it private.
The public JSON retains the ordered log hashes for comparison.

Run `python3 -IB discovery_controls.py CAPTURE CATALOG` beside the verifier
to repeat the [90 rejection checks](discovery_controls.json). Each of ten
fields was altered independently on each of the nine jobs. A fresh check
of the original capture passed. The [24 preflight cases](preflight_summary.json)
used local Git fixtures and MCP processes with the corrected test reporter.
They measure refusal and acceptance of the supplied fixtures.

See the [two-machine trial](../hia-mcp-e3566b1/CROSS_HOST.md) for a separate
Worker and a different source pair that ran the complete Assembly v2 trial.
