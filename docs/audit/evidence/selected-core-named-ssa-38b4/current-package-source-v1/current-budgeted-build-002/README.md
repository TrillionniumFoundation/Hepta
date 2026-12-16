# Recovered current-budgeted module build observation

The fixed source candidate is `0b9bce834abb6f66bbce241966d77ead6ae12d10`,
tree `11e74c2e27f651d7b3fab2c2b72fa84f4b643378`. It adds exactly
`hepta/hia_current_budgeted_word_native.py` to the retained `3dafdf1` source.
Removing that path reconstructs the complete prior Git tree
`f2b5327ad63bdaebffe10d36e74cde1dc200467f`. The old profiles remain unchanged.

## Recovery and original failure

The previous execution environment disappeared before any of the planned
component calls started. Its unpublished 53,461-byte `INPUTS.json`, Git blob
`0b0ab70502afda5ab9a3de26401f2b15581bf9a5`, was unavailable. The public lookup's
actual 404 is retained. Old inode/time fields are not reconstructed or inherited.

The new setup restored 168 files and 19,363,154 bytes: 111 source files from the
fixed candidate and 57 producer records, raw streams, and images from
`9f7513a491766b1eff8784d01afc097e1f4a07e2`. Every complete byte sequence matched
its original Git object; source SHA256 values and producer stream/image pins
were checked. These 111 physical source files are a dependency closure, not a
full 11,360-file checkout. The full Git tree metadata and its one-path inverse
were independently hashed.

`recovery/RECOVERY_SNAPSHOT.json` contains the new physical observations.
The new `INPUTS.json` explicitly records recovery, exact public locators and
the new snapshot pin. Its preparation used only standard-library data reads.

The first actual `attempt001` failed before the phase loop. It has no child
phase or component call. The only initial/final frozen-input error was the
configured host interpreter's uid 65534: the generic project-input observer
requires uid 0 or the current uid. Source and producer contents remained
unchanged. All original failure files remain intact.

The separate v2 observer keeps that generic capture function byte-identical.
Only the one fixed `sys.executable.resolve()` realpath has a named host-tool
observation: the full digest, size, uid/gid, mode, single link, parents and all
nine physical fields must match `HOST_INTERPRETER.json` before and after.
No other path or uid-65534 input uses that lane. No permission, owner, source,
manifest or image is changed to satisfy the original guard. This is file
identity observation, not executed-Python-code attestation. The v2 observer
uses its own `attempt002` directory and manifest.

## Actual component provenance

The frontend and object images are the real successful flat outputs of the
initial bulk-word compiler observation; that whole observation retains its
last linker refusal. The first div observation retains the observer's wrong
v8 assertion after successful v9 assembly. Its continuation reused that exact
Core, built the existing normal div profile, and compiled the retained linker
wire. None of those successful producer calls is repeated here.

Frontend/object producer labels must reference the report's `backend` image,
whose complete pin equals the retained compiler. The linker must reference
`div`; both `constructed_div_image` and the successful `seed-div-transport`
output must equal that actual compiler. Role, report path, label, image key,
output path, compiler path and manifest compiler SHA are compared. A manifest
binds bytes; it does not prove compiler correctness.

## Finite positive build scope

The existing projection and object-request CLIs consume the actual complete
compiler source and prepare two JSON inputs. Two ordinary `pack_module` calls
produce complete packets, which are retained unchanged as the inputs to two
ordinary `emit_module` calls. Both actual objects then become the tuple passed
to one ordinary `link` call. Its actual payload and original objects are read
by `unpack_linked` and bounded ELF-table inspection.

There are five planned native compiler-component calls. Each retains a
30-second process cap and 3-second TERM plus 3-second KILL cleanup. Source
preparation and final data inspection each have 60 seconds with the same
cleanup. The complete process-ownership block and seven-phase order remain
unchanged. Original 1 MiB object, 8 MiB link, and 16 MiB workspace limits remain.

The ordinary component class and methods perform the calls. There is no
substitute target owner, entry callback or pointer injection. The saved link
frame is explicitly a data reconstruction of the unchanged method's framing,
not an intercepted native input.

The final ELF is retained and inspected as data only. It is not mapped or run.
This scope does not establish pointer ownership, a machine refinement proof,
a general recursive module ABI, whole-compiler closure, cold qualification or
installed self-rebuild closure. Source/transport review and metadata recovery
are separate from an actual component execution result.
