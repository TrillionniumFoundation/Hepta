# Explicit seven-owner native author composition

`tools.generate_hia_selfhost.document_native_seven_owner` composes the seven
existing explicit development-native authoring profiles. It requires all seven
original manifest paths and digests, with no default or environment selection.
Original selection custody, operation budgets and refusal paths remain intact.
Native scalar totality, memo identity, expression plan, ordered environment
join, liveness, forwarding and constant fold own their respective decisions.

The local Builder composition is expression → memo → ordered join → original
Builder. Statement and guard traversal remain original, as do SSA value and
jump construction, typed argument correspondence, typed source/IR framing
and independent Core verification. The host never reconstructs selected native
semantic decisions. This is a bounded authoring route, not native user-program
execution, language-wide formal verification, or production admission.

Original independent helper routes and ordinary `document()` are unchanged.
The installed public package already contains all seven original helper sources,
with their existing exact package-data identities. This author composition is a
developer tool in the source checkout; it may explicitly select the same
helpers from an isolated installed package without altering its default.
The source distribution manifest explicitly includes this developer
qualification script, its boundary tests, this documentation, the existing
generator and its thirteen direct import-time tools modules, and the original
empty tests package initializer. This is an explicitly bounded developer
author-only distribution scope. The seven historical helper manifest/image
pairs and exact prior proof remain explicit external selection inputs.
Other original developer qualification routes and their lazy dependencies
are not included by this addition. The full original source-support
validator remains unchanged and does not admit a partial sdist as the
complete source checkout. The production wheel excludes external tools.
The original source, author, cold and other runtime gates remain separate.

Qualification: `tools/qualify_hia_author_seven_owner_api.py` runs the complete
original 126-function author source using all seven selected helpers. It
compares exact raw and final Core, checked-in assembly, and each full native
receipt against the independently published explicit seven-owner experiment
#2063. It checks the installed origin and forbids the old hosted selected
decision paths. Invalid digest controls target each of seven roles before
authoring begins. Historical selected helper binaries do not imply qualification
of current candidate cold or default runtime.

## Verify the bounded developer source archive

A source archive and its source checkout have different scopes: the archive
contains explicit developer tools and tests, but is not the full original
source-support closure. Keep the complete, exact checkout available when
building or checking the archive. From that checkout, use the ordinary
setuptools source-distribution build (for example, the PEP 517 frontend
`python -m build --sdist` with its usual build dependency installed).

After the source distribution is built, verify every declared literal and
recursive `MANIFEST.in` member against the complete source checkout:

```sh
python -B tools/check_hia_sdist_manifest_membership.py . dist/hia_core-0.3.0.tar.gz
python -B -m unittest tests.test_hia_sdist_manifest_membership
```

The first command streams the archive without extracting, importing or running
its files; it checks each declared member's exact bytes. Missing source,
missing archive members and mismatches cannot produce a successful result.
Implicit packaging metadata is counted separately. The second command tests
the membership checker using disposable archives. Both the checker and its
tests are carried explicitly as developer-only sdist files, not Agent resources
or production wheel runtime modules.

This is archive membership evidence only, never a replacement for the original
full-source validator, explicit native helper selection, author qualification
or matching-current cold gate. The separately documented
[canonical AST receipt route](HIA_NATIVE_AUTHOR_CANONICAL_AST_API.md) uses the
same bounded source archive membership precheck; its own runtime-specific
qualification and exact external historical inputs remain independent.

## Compare direct and source-archive-derived wheel payloads

After independently building the ordinary direct wheel and the wheel from the
verified source archive's extracted source, keep the two actual files separate.
From the complete developer checkout, check their contents without extracting,
importing, installing or executing either wheel:

```sh
python -B tools/check_hia_wheel_archive_parity.py direct/hia_core-0.3.0-py3-none-any.whl from-sdist/hia_core-0.3.0-py3-none-any.whl
python -B -m unittest tests.test_hia_wheel_archive_parity
```

This bounded read-only diagnostic is for ordinary unsigned generated HIA
wheels. It streams every regular ZIP member and verifies each wheel's own
complete, unambiguous SHA-256 and decimal-size CSV RECORD, including the
required unhashed RECORD self row. It compares the exact file and directory
rosters and every file's bytes, including raw RECORD. Missing, additional or
changed members prevent payload parity. ZIP compression, timestamps and
archive file order are not payload identity; whole archive SHA-256s are
recorded separately. Reordered RECORD rows do change raw payload bytes.

Signed RECORD, unsupported extents, duplicate and nonregular members are
outside this diagnostic. It does not serve as a general wheel security
validator, installer, wheel-execution qualification or permission to install.
The checker and fixture tests are developer source-distribution files only.
They do not change Agent resources, the production wheel's runtime packages,
the original source validator, explicit helper admission, installed
qualification or matching-current cold gates.
