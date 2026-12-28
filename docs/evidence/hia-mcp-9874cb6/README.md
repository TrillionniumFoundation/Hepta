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
