# Actual matching-cold exact HCL2 resource diagnostic after #1547

On exact #1547 `602a667de5125103ae3155b8437ac2fd89a03887`, the real
matching native cold gate completed with 5,157 true nested checks at the
unchanged 180+3-second process limit. The matching HCL2 two-packet postgate
completed 24 calls / 14 refusals, DENY_ALL. The source domain includes the
exact 8,559-byte five-family source descriptor and the exact segmented v8
resource input. The independent restricted scalar model is not a production
source or owner. This experiment does not extend the HCL2 two-packet gate,
enable a resource service, change default/installed dispatch, or grant any
adoption authority.

Using the exact source-bound B3 and the actual P0/L0 images from that completed
postgate, a separate 180+3-second owned diagnostic emitted a fresh 79,200-byte
ordinary v8 object and a fresh 79,320-byte HCL2 object. It also emitted three
82,176-byte typed executable payloads. All five actual artifacts match the
independent prior byte pins in #1519 and #1532. No host code generator or
external linker is used in this HCL2 diagnostic. The original unmodified-v8
and version-only-v9 packets containing a source exports declaration both
actually refused with INVALID/reason 45, untouched output. The explicit
metadata-relocation derivative retains every function body byte.

The corrected fresh owner made 1,077 actual slot ABI calls, verified all
1,070 words, two lengths, five invalid full-width indices, zero status,
unaltered input slots and output qword guards. All 8,559 descriptor bytes
recovered exactly. Each exact typed payload's complete linked RX bytes and
selected callable entry were checked before/after native calls. Parent owner
exit 0 and ECHILD cleanup completed. The prior first owner failure is
retained separately: the host Python guard literal was 65 bits, while
ctypes correctly narrowed it to a qword. The failed first owner emitted
the same exact five objects/payloads but is not relabeled a complete pass.
Only the guard literal and representability assertion are corrected in the
second fresh run; no source, compiler, payload, actual native or model checks
were weakened.

The exact independent #1532 restricted model and its ordinary decoder
were then run against the actual fresh objects and payloads. Its resulting
3,757-byte JSON is identical to the earlier independent model output.
It covers all valid singleton indices and one symbolic unsigned invalid
interval, 12,199 macro offsets, 1,560,120 modeled steps, maximum private stack
10,184 bytes, and six nonexecuted byte mutants refused. These are conditional
model results for exact mapped stack and valid distinct scalar slots, not
native execution of every u64 or a general HCL2/ISA proof.

Reproduce on the exact qualified source root, retaining original cold and
postgate directories and the independent model files in this directory:

```sh
python -I -S -B qualify_1547_matching_hcl2_resource.py \
  --root EXACT_SOURCE_ROOT --compiler EXACT_NESTED_B3_IMAGE \
  --cold EXACT_COLD_REPORT --postgate EXACT_HCL2_POSTGATE_DIRECTORY \
  --output NEW_OUTPUT_DIRECTORY
```

The original 180+3-second owner is used without timeout changes. The model
and decoder are exact previously authored source bytes. Raw binary receipts
remain separate from this evidence and are reproducible by the script;
the report retains their shapes and SHA-256 identities. The evidence here
is research-only, **DENY_ALL**. No installed MCP resource or production
authority, whole-language machine refinement, default selection, arbitrary
pointer safety or general compiler/linker qualification is claimed.
