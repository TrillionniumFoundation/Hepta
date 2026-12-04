# Read only the original 92a failed artifact

This evidence branch contains a pure byte inspector and one read-only workflow.
It is not a product tree or a source candidate. It deliberately contains no
native execution workflows, image builder, provider or business request caller.
Its sole parent 92a is a historical reference; this seven-file evidence tree is
not a newly qualified 92a product candidate. No product branch or workflow is
deleted or changed by publishing this separate evidence branch.

The only data input is original run 47314887476, artifact 15831755381,
552971739 bytes, SHA-256
`9cb910122a13394c23cb04a87390b453558f8bd4ba52ff4c07ab549bc41cb7bc`.
Its source is 92a062a2fa0f9bc2c4c47e54adb9234db17a1a78, tree
33870cfe4dd96fcde5513efc2199e46e5376ea6d. The standard download connector refused
that file because it exceeds its 536870912-byte transport limit. This workflow
uses the repository's ordinary read-only Actions token to download that same
immutable artifact; it does not obtain a connector credential or alter access.

The inspector reads and hashes every ZIP member, compares every exported one of
the 1907 native sources with the frozen source manifest and Git blob, and decodes
the original owner and journal records. The exact earlier AZ03 reader and pure
clock/owner definitions are pinned in full. Original complete phase archives are
read member by member and compared with surviving ordinary files. Missing or
partial phase domains and all decoder errors remain explicit. Child elapsed
sums and nested ABI elapsed are not wall time and are never added together.

No stored executable is extracted or executed, no original job is replayed, and
no work or cleanup budget changes. Every output declares qualification false.
Only compact text evidence is uploaded; the original large ZIP stays the sole
input and is not uploaded again. The product branch and common installation
candidate are unchanged.
