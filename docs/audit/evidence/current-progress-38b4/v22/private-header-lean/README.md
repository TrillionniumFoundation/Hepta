# Fourteen private header memory theorems: actual original observations

The final source is 8aaf8b2b98717a2eab067198eb6645ab342c35fe (tree
a33d655f2e2822a8b86a990cfb996fee52f75315). The final runner is
9e7f0889fe0881aed5bb6963d1faeff6e145a36a. Run 49821445064, job
153504639819, attempt 1 completed successfully. Both actual Lean invocations
returned 0; elapsed checker time was 5.448513337 seconds. All fourteen named
theorem dependency reports exclude sorryAx, native reduction and trustCompiler.

The original eleven theorems are unchanged. Three additional theorems connect
the initialized-memory and byte-value statements to Option-valued read32 and
read64. They establish successful reads and equal masked values under eight
initialized bytes, then compose this result with the existing 256-byte fill and
finite ordinary-write sequence. The upper four bytes may have any values but
must be readable. The whole compiler, source control-flow dominance, physical
borrow lifetime, exact ISA/internal ABI and budget refinement remain separate
obligations.

## Preserved observations

| Observation | Source | Run / job | Actual result |
| --- | --- | --- | --- |
| attempt003 | 89a6261aee9aea82799d99f16fcd4049a7f1e526 | 49819213506 / 153496684074 | FAIL, two unsolved equality goals, 3.801389169 s |
| attempt004 | 8aaf8b2b98717a2eab067198eb6645ab342c35fe | 49821445064 / 153504639819 | MODEL_THEOREMS_CHECKED, fourteen theorems, 5.448513337 s |

In attempt003 the simplifier normalized the goal address index+0, while the
local first-byte equality retained that form. The only subsequent proof change
adds `simp only [Nat.add_zero] at ha`. Removing that one line recovers the
entire previous source byte for byte; statements, definitions, hypotheses,
the checker, the exact Lean lock and process budgets are unchanged. The
failed source and all diagnostics remain preserved.

attempt003 has 24 original ZIP members and 860139 expanded bytes.
attempt004 has 25 members and 1293632 expanded bytes. Root read every member
with ZIP CRC checking and recomputed all byte hashes, all seven committed
source bindings, the complete before/after records for 809 checker files,
both complete owner/request/stream relations, the 180-second qualification
and 3-second cleanup budgets, and ECHILD receipts. The 809 installed checker
binary bodies are not contained in these small observation archives; their
complete observation maps and the pinned installation record are included.

Each original ZIP is stored as its own Git blob with the exact server-returned
Git identity and referenced by this tree. The official Actions artifact
SHA-256 was checked before upload. Publication readback uses the repository
file API with explicit base64 encoding; complete decoded archive bytes are
compared with the uploaded originals before the audit branch is advanced.
Text originals are likewise read back in full.

The data reader imports no project module and runs no compiler, proof checker
or generated program. This evidence does not activate the optimization,
create normal COMPONENT_PRODUCTION, grant whole-cold qualification or attest
executed Python code.
