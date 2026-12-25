# Fresh deterministic original CLI fixture author reproduction

This is additive recovery evidence on #2042. The exact original #1888
fixture source commit 93b90a8ec31ecfa0c1a95a1e2ff2e584f5b00ede and tree
4d6578c2aa6a3df253e675e6d3f53898c654e53b were separately restored from
the published Git branch. Exact fixture author, renderer, and original
published replay source blob IDs and SHA-256 are recorded in the actual
new reproduction report.

A new actual CPython 3.14.4 process executed the exact published
fixture-generation slice, not the old CLI qualification or process
owner. All four newly emitted files have byte counts and SHA-256 exactly
equal to the independent published historical input pins:

* valid.hia: 866 bytes, a106b91f68a82a3c392316060e875496c74a61141816ca8edb709e4078166099
* valid.hepta: 336 bytes, fb291a3305af415b1587554a2ee48aa2a5a5725d44d60e8efd0cec6a92a6cb42
* bad.hia: 870 bytes, 42b6eb0a2a4f688f0d0b89b96c404091f638801395474432abe72600a16264fb
* bad.hepta: 340 bytes, 17a3fac7ec047c72f40ada18304cb51ab974c8237770bc1453ff13b00a6a49fd

The valid assembly is additionally equal to the original remote actual
render output recovered verbatim from the prior report. The old raw
fixture files lost during rollback are not claimed recovered. The new
files are explicitly fresh exact deterministic reproductions. No old
command or receipt was reconstructed, no performance check or original
qualification rerun, no current cold or default change.
