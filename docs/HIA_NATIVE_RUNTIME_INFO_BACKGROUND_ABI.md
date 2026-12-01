# Runtime, BG and strict Info integration checkpoint

This checkpoint joins the qualified Runtime V9 constructor and terminal ledger,
the strict Q14 Info profile, and the frozen BG public Runtime chain in one
native image. There is one physical Value implementation and one arena.

## Actual scope

The same image completed the public Runtime constructor → BG worker → fresh
proof and native publication → generation 1 calls → complete retirement chain.
Its three generation calls still use an acquired raw Lease carrier. Public
GenerationLease Value acquisition is not qualified by that test.

All seven original Info groups passed, including two phases of 128 live-object
churn. Three actual queued-resource cases demonstrated the root mutex is
released before the fixed native finalizer drain. The postpublication allocator
case forced two real mremap ENOMEM failures after Info60 had delivered a cap;
the cap remained delivered and recovered with the same identity.

Thirteen private-domain controls and 180 native packer controls passed. The
original packer check function has the same AST. The original postpublication
fault assertions are unchanged; the mechanical bridge span and private cache
magic were adapted to the current image.

## Role accounting

The packer has 48 physical inputs. This is not a recursive algorithm count.
Value, code, Future and other capsules contain several algorithm bodies.
Recursive role qualification and the final release recipe remain false until
those leaves and their actual product boundaries are audited. The original
16 MiB text, 4 MiB leaf, 128 function, 1536 block and 8192 operation limits are
unchanged.

## Ownership and lock contract

The inherited strict Info profile saves a successfully delivered main cap
before validating deferred cleanup facts. It permits a known queue-only
pending fact. It does not continue cache mutations after an unknown snapshot
or a pending mapping. A real root guard spans the unlock → native drain →
relock sequence. Runtime, BG and sidecar guards remain independent.

The BG child, public proof, sidecar and Future bodies are the exact frozen
parent inputs. This checkpoint does not substitute the later BG worker
exception or rank-split candidates.

## Remaining work

Public Lease Value methods, immediate generation-cache pruning, recursive
product separation and the native-only final release DAG are still pending.
An initial pre-Info raw construction refusal and the diagnostic attempts are
preserved separately; their cause is not inferred from a later passing run.
