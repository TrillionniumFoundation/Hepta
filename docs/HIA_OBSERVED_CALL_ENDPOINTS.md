# Original call-return State endpoints

This bridge identifies the complete `Call.Valid.site.after` State with the
State reached by the original action prefix ending at that call's last
forwarded-return construction. It retains every previously checked source,
event, action, contract, return-value update and physical `Step` witness.

## The specific correspondence

The earlier returned-loan model checks `CallReturns` using `site.after.caps`.
Its `Coupled` witnesses separately connect each forwarding action to an
original `Walk` prefix. Those premises alone do not connect `site.after.heap`
to that prefix. In the one-cycle basis, changing only the caller-after heap
byte while preserving its capabilities and every original action leaves
those earlier premises satisfiable.

`formal/selected/HiaObservedCallEndpoints.lean` adds `Endpoint call cut`:

1. The existing ordered `call.forwards` list is `before ++ [last]`.
2. `cut = last.effect + 1`, so the boundary is the original forwarding action.
3. `call.site.after = last.after`, an equality of the complete State,
   including heap bytes and capabilities.

No synthetic transition connects different States. No tick or action is
added to the original observation. The model is generic over a nonempty
forwarding list; it does not assume that the list contains only one item.

`endpoint_coupled` selects the existing `Coupled` witness through
`Call.Valid.run` and `run_member`. `endpoint_walk` uses the existing
`coupled_after_prefix` theorem to obtain:

```text
Walk initial (actions.take cut) call.site.after
```

`endpoint_returns` pairs that Walk with the original `CallReturns` on the
same State. `endpoint_safe` derives safety only under the existing
`Safe initial` premise. The all-call and returned-effect theorems lift the
relation to every listed call and every forwarding effect covered by the
original ordered inventory.

## Producer and finite conclusions

`tools/hia_counted_call_endpoints.py` first regenerates and compares the
previous accepted-contract reflection manifest. For each retained call it
selects the last original forwarding effect, checks the original return
event, frame and snapshot references, and compares the complete projected
caller-after State with that effect's after-State. It also refuses an
intervening physical action; equal States alone do not justify moving the
return boundary to a later state-preserving action.

The generated endpoint equality references the existing call, forward and
physical State definitions. It does not regenerate a different model of
call execution. The original callee-return/caller-result equality and
accepted static contract reflection are reused.

The two finite conclusions are:

- `observed_call_return_endpoints`: every original returned call has the
  exact selected endpoint.
- `observed_accepted_returns_at_prefix`: the existing `AcceptedEffects`
  relation and the new complete-State `EveryCallReturns` relation hold for
  the same initial State, original actions and returned-call list.

The original twelve observations, 63 forwarded constructions, 126 resource
return slots and 297 buffer load/store events remain mandatory. The
zero-cycle observations have empty call lists. Every call in the nonempty
original lists has a forwarded return. Calls without forwarding are outside
this selected endpoint relation; they are not silently admitted as an
additional supported profile.

## Original qualification and refusals

The original `qualify_hia_counted_call_cfg.py` command appends this bridge to
the complete preceding proof, checks all eight new generic theorems and
both finite conclusions, and retains the preceding proof as an exact byte
prefix. The previous 37 kernel refusals remain unchanged. Three additional
controls retain the entire positive prefix through their changed boundary:

1. Change only `site.after.heap`, leaving its capabilities and all original
   actions, physical Steps and accepted contracts unchanged.
2. Change the endpoint prefix index while retaining the same last original
   forwarded action.
3. Omit the endpoint witness for an original call while retaining the
   original returned-call list.

Each must fail inside its changed new declaration. A timeout, parser failure
or rejection of an earlier premise does not qualify as a passed refusal.
The separately checked one-cycle basis isolates those controls; all twelve
complete positive observations still run through the original entry point.

The original 900-second overall gate, 60-second per-kernel timeout,
two-MiB complete proof bound and one-MiB combined kernel-output bound are
unchanged. The existing batches still elaborate every command through the
ordinary pinned Lean kernel. No trusted axiom, cache exemption or new kernel
option is introduced. Six Python controls exercise the whole-State
difference, exact action boundary, intervening actions, original call
inventory and nonempty-forwarding scope.

## Exact scope

The generic theorems derive their conclusions from explicit `Endpoint` and
the existing validity premises. The finite generated endpoint equalities
are checked on all retained observations. This is not an unconditional
theorem about arbitrary Python checker, evaluator or exporter executions.
General source-to-model refinement remains an implementation boundary.

The model concerns the selected ordinary call/loop observations and their
complete abstract physical State. Arbitrary nested calls, recursion,
external entry resources, traps, native machine calls, executable loading
and ABI behavior remain outside its claim. The corresponding general
refinement flags stay false. Evidence grants no execution authority and
does not change any host, worker or filesystem permission.

The separate [resource-slot binding bridge](HIA_OBSERVED_CALL_BINDINGS.md)
uses the existing checkpoint renamings to connect accepted parameter and
result names to their actual resource IDs. Its finite conclusions retain
the complete endpoint State and the original accepted-return conclusions
described here; general checker and evaluator refinement remain separate.
