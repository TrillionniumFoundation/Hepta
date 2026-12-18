# Prepared installed-release subject fixture

prepared_worker_release_subject.json contains the exact 138267 archived bytes
whose SHA-256 is b317fd820bfe2deacc8f73797c737cf6d9630c16704157ad4bce294210d99be6.
It was recovered from inputs/prepared-worker-release-subject.json in commit
ce8a38df1f242d2edd655f60a881c7651f010faf, original archive
docs/audit/evidence/installed-release-ledger-helper-v1/helper-original-receipts.zip
(SHA-256 aa46a16cfcdabf174eac412eb72e2b13f9ba6388823d389368f363c0232919f3).
All 319 original archive members were checked against their recorded CRC,
length and complete SHA-256 before this member was selected.

This is an immutable qualification input. Its historical installation locators
do not select a current installation and must not be activated as configuration.
Use it only with newly owned test journals and an explicitly pinned native image.
The current helper qualifier takes it through its explicit --subject argument.

The source restoration and 18 native journal / 9 helper controls are recorded
in docs/HIA_INSTALLED_RELEASE_SOURCE_RESTORATION_A205.json and
docs/audit/evidence/installed-release-source-a205. Keeping this one canonical
input makes those controls reproducible without retaining an obsolete checkout
or relying on a deleted review branch. No production configuration, installed
Worker execution, lease removal, retirement or GC is qualified by this fixture.
