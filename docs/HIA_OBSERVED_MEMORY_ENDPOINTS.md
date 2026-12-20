# Unique physical endpoints for observed memory events

`formal/selected/HiaObservedMemoryEndpoints.lean` connects the physical prefix
witnesses and heap determinism to the complete ordered list of memory
occurrences. Each `EndpointUniqueness` value includes both original prefix
walks and proves that every walk along either prefix ends at the corresponding
recorded physical state. Keeping the prefix witnesses in the proposition also
establishes existence; uniqueness is not inferred from an empty set of walks.

The four theorems compose as follows:

| Theorem | Required evidence | Conclusion |
| --- | --- | --- |
| `endpoint_uniqueness_of_anchored` | Unique initial capability names and the occurrence's original two prefix walks | Both recorded endpoints are the only endpoints of those prefixes |
| `endpoint_uniqueness_of_all_anchored` | Initial uniqueness and the original `AllAnchored` list | Endpoint uniqueness for every member of that same list |
| `endpoint_uniqueness_from_safe_initial` | The existing initial `Safe` witness and `AllAnchored` | The same universal member conclusion, extracting uniqueness from `safe.1.2.1` |
| `every_memory_event_endpoint_uniqueness` | Initial safety, exact event coverage, coupling, and anchoring | Each original memory event has a coupled occurrence with unique physical endpoints |

A finite producer can apply the third theorem directly to its existing
`sample_i_initial_safe` and `sample_i_memory_anchored` witnesses. It must retain
the same initial state, complete action list, and occurrence list. The result
contains no new execution assumption, additional observed run, or per-event
normalization of the entire history. Exact event coverage is retained and the
fourth theorem transports the member conclusion to each original memory event.

The selected-model CI replays all twelve dependency models from source and
audits all 195 declared theorems. An additional semantic control shifts the
before-endpoint claim forward by one action while leaving its proof unchanged;
the kernel must reject `endpoint_uniqueness_of_anchored`. The original access
guard and physical prefix controls remain mandatory.

The statements concern the selected physical `Step` and `Walk` relations.
Their application to actual observations is checked separately by the original
finite producer gate. General Python evaluator correspondence and machine ABI
correspondence retain their own proof obligations.
