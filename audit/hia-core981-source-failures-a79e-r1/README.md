# Core 981 source failures and focused repairs

The original Core run [52978911195](https://github.com/TrillionniumFoundation/Hepta/actions/runs/52978911195), source job 164032951153, finished its last source group with 1,922 tests, three failures and 963.091 seconds. SOURCE_ORIGINAL.log retains the full original 878,710 UTF-8 bytes (SHA256 5f9f642414318d1773942db249f510dce574faa4b4af88cc03fc37bde56c34dd).

Two callers omitted the already-existing strict module-selfhost catalog inverse before applying historical resource-migration checks. CATALOG_INVERSE_REPAIR.json contains both complete before/after files and the three exact reversible edits. All historical hashes and 47 typed/schema drift subcases remain in place.

The diagnostic test built an original reference from the current complete catalog while asserting the historical input fingerprint. DIAGNOSTIC_IDENTITY_REPAIR.json separates the exact historical failure catalog/source from current-catalog equivalence controls. It retains the original 454,419-byte source SHA256 9505adf8e30d7c1bc765557534c95cfe30dc468c12fc2f1be0a0d7e553988baa, all 33 original methods and their budgets. Three additional controls check the full old/current table/Core relation and actual VM acceptance or prewrite refusal for matching/crossed catalog identities.

These are complete static candidates; the combined 85-method execution is pending. The existing 215-method writer/merge gate keeps its original frozen input. Its six actual generated outputs, followed by these three test leaves, must define the next source snapshot before the official SUPPORT writer/check and complete 49+36 gate. No final Core/Runtime qualification is asserted by this evidence commit.
