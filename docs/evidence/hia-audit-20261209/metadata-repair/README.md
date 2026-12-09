# Current-source metadata repair

This change records two independently reviewed repairs against commit `47515971edf65799448d74604673f65190e43803`, tree `27e5617a651f3353cb30e3ad677ad7a74cbe4e69`. It changes three metadata files and adds this evidence outside the native source authority.

## Language coverage inventory

The complete original inventory producer regenerated the stale v95 inventory from the active v96 source contract. The original assertion fails before the repair. All 32 original source, borrowed-u64 descriptor, and release-contract controls pass after regeneration with zero skips. Exactly six JSON fields change; all existing case entries and qualification claims remain unchanged. The separate native source authority retains 1,911 members and the native release contract retains 1,910 members.

## Frontend component reconstruction

The fresh 47515971 cold attempt failed its unchanged preflight: the frontend manifest pinned an older `examples/hia_bootstrap/selfhost.hepta`. The native cold owner did not start, so this is not a native timeout or a passed cold qualification. The failed exit, witness and stderr remain preserved.

The original author processed its complete 80-input domain. The original constructor then ran twice from the original seven fixed seed roots, with 55 native invocations per iteration and the original 30-second per-call limit. Both iterations compiled the current selfhost source and generated identical frontend executable bytes; both complete products equal the already shipped executables. The two production metadata files are the original producer outputs. The bootstrap and executable files are unchanged.

The obsolete frontend publication projection describes an earlier manifest and is absent from the new producer output. Its removal does not replace the unchanged bootstrap provenance. The component report is not an execution-trace proof and does not qualify the complete cold or native distribution pipelines. Both qualification flags remain false.

Independent review checked the complete transferred receipts, author inputs and outputs, original roots, actual shipped bytes, every current source pin, and all 110 recorded native-call lineages. Original private receipts are retained with exact hashes; public summaries omit operator-specific filesystem paths. The next required check is the unchanged full cold gate against the actual newly published commit.
