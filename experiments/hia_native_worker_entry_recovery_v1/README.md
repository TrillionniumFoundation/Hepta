# Bound native installation-entry recovery

This explicit development component builds the real installation entry, source
capture owner and subprocess owner from retained HIA sources with the exact
Core 7f B3 compiler. It uses the preceding installation-member construction to
obtain the real owner and source-builder executables. It does not substitute an
assembly owner fixture for the installed owner.

The native entry binder writes only the original 128-byte capability region,
in the original order: installation owner, subprocess owner, source builder,
source capture. The development check independently compares complete ELF
bytes and verifies that binding preserves every prefix and suffix byte.

The qualifier runs the original 17 subprocess controls without filtering or
skips, including separate byte streams, deadline/cancellation, original child
reaping, descriptor isolation, parent death and the native process trace. Their
assembly child workloads remain component fixtures. The bound installation
entry itself uses the actual HIA owner produced from source.

The capture checks cover the current compiler source, native hashing and
framing, native compiler reproduction from captured source, both capture
versions and all declared inputs. A deliberately non-cold component record is
then supplied to the real bound entry. The owner must reject it, reap its child
and leave no Worker publication. That refusal is a boundary control, not a
successful cold or Worker installation.

Run in an isolated exact source checkout:

```text
python -B -m experiments.hia_native_worker_entry_recovery_v1.qualify_entry \
  --compiler /absolute/Core7f/B3.flat --output /absolute/new-component-output
```

Core 7f's 219-input/64-role MCP author closure is a different boundary. Its
current bridge provider explicitly starts `hepta.hia_agent_worker` using the
frozen Python executable. These native controller/bridge/audit sources do not
themselves provide a complete native business Worker. A new native provider
needs a separate explicit profile and real installed-entry identity, while
preserving request, catalog, backend, helper, deadline and recovery bindings.

All whole-Worker, cold, ordinary-MCP, subject-publication, release/recovery and
activation flags remain false. Historical missing-source counts are retained
by the preceding component as a separate ledger; they do not define a new
current profile's required business inputs.

