# Return-value equivalence under a change of SSA name

The live v9 comparison used two admitted versions of
`selectcost.calculate(x:u32,y:u32)`. The baseline chooses x when
x differs from y and y when the arguments agree. The alternative
returns x directly. The installed compositional checker reported
`unknown` before solving. Removing pure operations from its structural
comparison still leaves two different return operands, `result` and `x`.

[This checker](check_order.py) is a separate decision procedure for
14 exact, fully admitted Core shapes. It neither changes a Worker
receipt nor extends any deployment policy. It binds both source text
and Core identity in [the result](order.json). The two programs above
are `0100` and `x`.

## Why the partition is complete

The domain has two unsigned 32-bit parameters. Each admitted function
has one block, no calls, no memory, no traps and no other operations.
It returns one parameter directly or returns the result of selecting
between the original parameters using one of six primitive comparisons
in the fixed argument order. All program fields must match a template
after normal Core admission, including the export and the return operand.

Trichotomy partitions all input pairs into three nonempty regions.
On the diagonal the returned value is the same whichever argument is
selected. Inside each strict order region, each comparison has one
constant truth value, so each return position denotes a fixed parameter.
If two functions select the same parameter on both strict regions,
they agree for every input. If they differ, the selected values are
unequal throughout at least one strict region. The checker returns
(0,1) or (1,0) from that region and verifies the witness in both VMs.
The finite VM probes separately exercise bit-width boundaries. The
all-input conclusion follows from the shape restriction and trichotomy.

| Class | x less than y | x greater than y | Members |
| --- | --- | --- | --- |
| First argument | x | x | 0001, 0100, x |
| Second argument | y | y | 0000, 0101, y |
| Minimum | x | y | 0200, 0300, 0401, 0501 |
| Maximum | y | x | 0201, 0301, 0400, 0500 |

The square matrix contains 50 equal ordered pairs including the diagonal
and 146 unequal pairs. The first witness is (0,1) for 98 pairs and (1,0)
for 48. Nine other Core-admissible programs must be excluded, including
changed width, return, module and control flow. The driver also performs
896 VM boundary checks. Two fresh processes produced the same report.

## Reproduce

```sh
set -eu
d=experiments/hia_pair_select8/order_classes
python3 -I -B "$d/check_order.py" | cmp - "$d/order.json"
```

This is a mathematical argument with an executable checker under the
specified Core semantics. It has no proof of checker soundness, no
statement about the native bytes, and no promise about cost, flags,
VM tick counts, resource behavior of other programs or general CFGs.
The identity `bit.or(x,x) = x` is outside these 14 templates.
