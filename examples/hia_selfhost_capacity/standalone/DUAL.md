# Select a large startup without forcing a different emitter

[Full](PROFILE.md) directly calls the large backend. On the fixed [A2
corpus](../../../experiments/hia_agent_audit/SNAPSHOT_A2.md), that
choice is unsuitable for 19 sources accepted by the ordinary compiler.
Eight use assembly v1 and eleven use Core JSON. The limitations involve
more than the amount of memory offered by the resulting program.

[dual.sh](dual.sh) preserves the original request dispatch, flags,
small and large code paths. It uses the wide startup for both f107
and modulem0_f107. The original small routine is byte-identical to
the ordinary large routine after removing the large module prefix.
The build first checks that correspondence. It then substitutes the
same wide HIA body with the corresponding name mapping. Input and
product identities are pinned. Both the 126-function bootstrap and
the full compiler assemble the resulting 951-function HIA source.
The new tool rebuilds itself and the original bootstrap directly.
Both reader-ordered and sorted canonical Core rebuild it again.

```bash
set -euo pipefail
D=examples/hia_selfhost_capacity/standalone
bash "$D/dual.sh" "$PROFILE" "$T/dual" | cmp - "$D/dual.log"
```

Use the output of [profile.sh](PROFILE.md) for PROFILE and a parent
directory with no existing dual child for T. The new tool is
`$T/dual/both`. The [log](dual.log) was reproduced on Xeon and Ryzen.

| Task | Suggested tool | Scope |
|---|---|---|
| Preserve ordinary startup conventions | compiler | Original dispatch including explicit command forms |
| Reproduce the prior wide bootstrap chain | wide | Wide large-emitter startup and ordinary small-emitter startup |
| Force the large emitter | full | Direct unprefixed assembly and Core subset |
| Keep ordinary dispatch and supply large startup for either emitter | both | Explicit alternate profile with a separate identity |

The new profile changes observable memory capacities for applicable
selfhost_exec modules. A program using buffer.len may change its output.
Never substitute one profile silently. The A2 comparisons establish byte
identity or an exact startup-only delta on a fixed corpus. They do not
prove the behavior of either program at runtime.
