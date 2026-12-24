# Combined explicit historical owner diagnostic differential, 2026-12-24

Exact source #1888, 93b90a8ec31ecfa0c1a95a1e2ff2e584f5b00ede, tree 4d6578c2aa6a3df253e675e6d3f53898c654e53b. The original current cold qualification failed twice; neither this control nor historical manifests admit the current source. No change to the default route, source, authority, or qualification thresholds.

Actual pinned CPython 3.14.4 / SQLite 3.46.1. Seven ordinary compile-only CLI actions over a valid two-function program and its invalid undefined-value variant. The original default and CLI-only result matched seven of seven; CLI plus explicit Core admission, source identity, diagnostic selector and SHA native development manifests matched the original four of seven (all valid actions). All three invalid calls refused with the original exit codes (verify 2, check-assembly 1, import-assembly 2) but exact JSON differed:
- original message: E_HIA_SSA: calculate/entry: undefined/nonlocal value missing
- selected message: E_HIA_SSA: native primitive Core admission rejected
- selected Core location adds function_index=0, block_index=0, path=/functions/0/blocks/0/ops/1 and value=missing where the original corresponding fields are null;
- original nonempty related value-definition spans become an empty list.
No differences are normalized away. Original hosted primitive structure/interface/body, source identity, diagnostic selector, and SHA reference entrypoints were forbidden under the combined explicit route.

Actual native calls: Core admission 11, SHA digest 12, source identity metadata 17, diagnostic indices 3. Unmodified original owner 180+3 observed exit 1 and ECHILD; this is a differential failure rather than a timeout.

Raw report SHA256 209f5dedce4e21b88a129c35fd3194b1a0342a2f0298a85076c45c87ebcedfdb (gzip -dc report.json.gz). The compressed bytes, actual owner report, and original replay/runner are retained. Replay requires the exact immutable development manifests listed in replay.py and the pinned runtime; paths record the experiment setup. No semantic completeness or cold admission claim.
