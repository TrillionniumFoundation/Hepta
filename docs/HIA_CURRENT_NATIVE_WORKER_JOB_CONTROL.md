# Current native job-control author

This component is a new, explicit current-Core-native-job-control-v1 profile.
It regenerates ten HIA policies from the selected current Core declarations.
It does not replace the ordinary twelve-tool catalog or the ordinary controller
profile. Its source baseline is acf6643bf5a0ee1e8c29ef5d41f56341f8983228;
compatibility and execution on Core 8954cf84db0a6b5bbbd454f34701083ec105d8f1
have not been tested.

## Current input relationship

The authority reader captures current catalog bytes, the SDK token author,
session dispatch, service/bridge state layout, and every policy author it uses.
For each of the ten input policies it renders the actual current DSL with that
policy's original document author and requires equality with the checked-in
HIA source. It refuses a missing declaration, a changed role layout, a foreign
loaded module, or an existing generated path with different bytes.

The migration preserves the public route order. The current SDK has fifteen
existing tokens: eleven legacy tools, request_history/request_archive/usage_stats,
then hia_slot_status. Session dispatch reserves service ordinal twelve for the
resource route. Therefore hia_slot_status remains SDK 15 / service 16, and the
two additional controls are SDK 16/17 / service 17/18. Reusing the historical
service 16/17 assignment would collide with the current slot-status route.

The closed control envelope binds the original tool, arguments, host, job ID,
request digest and report-artifact observation. Status observes the original
job; cancel requests cancellation of that same bound job. A cancellation
acknowledgement is not a termination receipt, an unknown outcome is not a
successful refusal, and neither operation resubmits the original request.

The old ce8a38df1f242d2edd655f60a881c7651f010faf author is recorded only as
algorithm provenance. No historical ELF, compilation receipt, package, or
whole-Worker qualification is admitted by this author.

## Entry and custody

The module entry is:

    python -m tools.generate_hia_current_worker_job_controls --context INPUT --context-sha256 SHA256 --output NEW_DIRECTORY

The equivalent direct script entry is also supported. The context is the
existing manifest author's closed current-Core context. An external finite
owner must first admit its ordinary Git source, complete logical rows, tools
and original cold compiler, and must close them afterward. A context or this
author's report is not that external admission.

The output directory must be new. The author writes ten generated HIA policies
and one separate catalog-extension JSON. Each file remains in output custody
until all current input captures and every published output have closed. PASS
is serialized only after closure. The CLI also closes its own input capture
before printing success. Neither the input Core checkout nor its public
catalog is rewritten.

tests.test_hia_current_worker_job_control is a normal unittest module with
41 prepared source controls. Its synthetic fixtures do not admit a real
current Core or execute native code. It needs the current controller/manifest
component and the current-products dependency. It is not implicitly part of the
unchanged Core 895 source gate.

## Remaining execution

The companion job-product builder must compile all selected policies with the
actual B3, check the native packers and complete ELFs, then run actual protocol
and recovery consumers. Authoring success alone leaves native execution, full
Worker authority, installation, release, recovery and default sealed memfd
qualification false. Default sealed EACCES remains an independent result.

## Recovery record

The production author before the decoder-range correction was recovered with
its exact prior Git blob identity. The correction requires a parser result in
the current 128..ARENA_BYTES range before reading the retained object arena.
The original unpublished forty-test source could not be recovered completely
after the code cache was lost. The current forty-one-test module is a separate
reimplementation of the declared boundaries plus that decoder control, not a
claim that the old forty methods were retained byte-for-byte. The author CLI
was also reconstructed and requires fresh review. All new tests remain unrun.
