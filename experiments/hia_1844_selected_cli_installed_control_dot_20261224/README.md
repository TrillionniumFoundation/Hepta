# Original matching-source native CLI and isolated installed control

Exact #1844 original matching cold, actual native source-builder manifest
from the #1844 functional build (#1852), original CLI source compiler batch.
Actual bootstrap transport `sealed-native-source-cli`, zero Python
compiler children on the selected batch. Separate original compiler pair
native control/format images and manifests byte-identical. The original
fixed CPython version restriction was not edited or bypassed.

Actual first run on CPython 3.12.16 returned original refusal: 13 selected
methods resulted in 352 recorded subtest failures; the three top-level
passes and actual wheel build/install followed by installed-execution
failure are retained locally. Real pinned CPython 3.14.4 then passed all
12 selected non-installed methods; the original installed test failed
before installation due missing genuine stdlib `_sqlite3`.

Resolved in a separate local real CPython 3.14.4 runtime overlay, leaving
the original interpreter binary byte-identical. The actual original
CPython _sqlite module sources were compiled as an extension against
official [SQLite 3.46.1](https://www.sqlite.org/releaselog/3_46_1.html)
amalgamation headers (published sqlite3.c SHA3-256 independently checked)
and the actual same-version local shared library. A genuine in-memory
SQLite transaction/query passed under the isolated pinned interpreter.
Packaging uses the original test's explicit packaging-Python parameter,
with no-index/no-deps/no-build-isolation. No gate, Python version fake,
dependency substitution, network packaging or default change.

Fresh exact original selected 13/13 methods passed in 12.171s in one
unchanged 180+3 owner, exit zero/ECHILD. 476 original test observations;
actual local wheel build/install and isolated installed child all exit
zero. The installed child ran eight CLI commands (version/help/verify/
capabilities and negative forms), nine original refusals, 26 control and
14 format native returns; empty PATH, no site, no original tools,
retained CLI/parser imports, sources/bundle restored. Wheel (569 verified
members), installed and original source bytes, manifest and native images,
owner/process receipts independently rehashed. Prior negative raw and
final actual artifacts independently retained on Dot, not silently
rewritten.

This is the original selected finite installed CLI **control**, not full
23-method CLI suite, original source-builder syscall trace, ordinary
service deployment, full native delivery, or old stack retirement.
