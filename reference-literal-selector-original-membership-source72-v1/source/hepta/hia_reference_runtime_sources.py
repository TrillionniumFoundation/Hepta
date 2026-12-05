"""Whole-file source relation between the typed-resource and original v9 interpreters."""
from hashlib import sha256

TYPED_RESOURCE_SHA256 = "b5dfeb949c9fc1ba2b6b54c7b1b74a3142ba9e7ecfa346ad502b68144d35b0e5"
PACKAGE_INTEGER_SHA256 = "8295665a1f138f09f2613fdec8f9b20bb40541db5bdf426ffe640b273c61c2e9"
INITIAL_PACKAGE_SCALAR_SHA256 = "5110923716b1e60960e71ffa2a3678184c29b7a1a78bbb21743e40c486ae92ce"
PACKAGE_ALLOCATION_SHA256 = "eda571fbc25f37f299468db718123a1b30a6e71c587ca712aa8a49a6d6b3906a"
PACKAGE_LEDGER_SHA256 = "b0397a6778ddadd8136c4a76efb687508a9f8e2d9c8779817e0419d520537b4a"
PACKAGE_BORROWED_SHA256 = "320b1ddf801d521ecbf530646444c9faa1abdb0a2bf9a9f9a9d45113a3767f22"
PACKAGE_LEDGER_BORROWED_SHA256 = "6acf327f879f9c181e4ac3ddd90ff29459a3cb921a774bdc4cefe52e27c4f0f1"
PACKAGE_BULK_SHA256 = "c522f9f95d2dab53189b634c0ac6834902add6e9bad5953898a8cbda096e2d11"
PACKAGE_GRAPH_SHA256 = "341f245bedfc14d459459ba4dbe9b4a0e0f36a3a409a1b549a1e1debb88a9aaa"
OPCODE_MEMBERSHIP_SHA256 = "62d6f1a120f89c4bc1699fe9b305eda63ee10a41111c50a200f4ddbbaf208f8d"
CURRENT_PREPARED_RUNTIME_SHA256 = '76f184195ffc37dab2e327a2170e0999aa51349b9e1f62475084719d675686f4'
CURRENT_OPCODE_MEMBERSHIP_SHA256 = '639eb998926598a5af1268098667c419591c3b5da983f008d30e6f9c01f226ca'
CURRENT_EXACT_COMPARISON_SHA256 = 'b03a46457d90500075b917eb63f809a0dec0c926226b0cd7c6af7f62c0f10097'
CURRENT_LITERAL_SELECTOR_SHA256 = '9744ecdc7169a3a0fdcb53164124e5adb10b050d55bb1831686064149b39189c'
PACKAGE_SCALAR_SHA256 = CURRENT_LITERAL_SELECTOR_SHA256
PACKAGE_LEDGER_RUNTIME_SHA256S = frozenset((PACKAGE_LEDGER_SHA256, PACKAGE_LEDGER_BORROWED_SHA256, PACKAGE_BULK_SHA256, PACKAGE_GRAPH_SHA256, OPCODE_MEMBERSHIP_SHA256, CURRENT_PREPARED_RUNTIME_SHA256, CURRENT_OPCODE_MEMBERSHIP_SHA256, CURRENT_EXACT_COMPARISON_SHA256, CURRENT_LITERAL_SELECTOR_SHA256))
PACKAGE_SCALAR_DISPATCH_SHA256S = frozenset((
    INITIAL_PACKAGE_SCALAR_SHA256, PACKAGE_ALLOCATION_SHA256, PACKAGE_LEDGER_SHA256,
    PACKAGE_BORROWED_SHA256, PACKAGE_LEDGER_BORROWED_SHA256, PACKAGE_BULK_SHA256, PACKAGE_GRAPH_SHA256,
    OPCODE_MEMBERSHIP_SHA256, CURRENT_PREPARED_RUNTIME_SHA256, CURRENT_OPCODE_MEMBERSHIP_SHA256, CURRENT_EXACT_COMPARISON_SHA256, CURRENT_LITERAL_SELECTOR_SHA256,
))
RESOURCE_RUNTIME_SHA256S = PACKAGE_SCALAR_DISPATCH_SHA256S | {TYPED_RESOURCE_SHA256, PACKAGE_INTEGER_SHA256}
WORD_RUNTIME_SHA256 = "db118314608168799a0d2c1210cec04ba38981a329e8da6cf4debcd07b267aa0"

# Ranges use zero-based complete source lines. Each replacement is the earlier
# text needed to recover the independent word-runtime image. Both ends are pinned.
_PREVIOUS_LINES = (
    (10, 13, b""),
    (18, 19, b""),
    (20, 22, b""),
    (45, 52, b""),
    (113, 114, b""),
    (122, 125, b""),
    (137, 139, (
        b'                "live_owners": len(self.owners), "live_bytes": self.live_bytes,\n'
    )),
    (142, 144, b""),
    (149, 150, (
        b'                           "live_chains": len(self.chains),\n'
    )),
    (154, 157, b""),
    (200, 205, b""),
    (208, 215, (
        b'        if size == 0:\n'
    )),
    (216, 217, (
        b'        if size > (1 << 63) - 1:\n'
    )),
    (221, 222, (
        b'        if size > self.max_heap_bytes - self.live_bytes:\n'
    )),
    (223, 224, (
        b'        self.allocation_attempts += 1\n'
        b'        failed = self.allocation_fail_at == self.allocation_attempts\n'
    )),
    (232, 243, b""),
    (263, 268, (
        b'        if op == "const":\n'
    )),
    (393, 400, (
        b'            if op in WORD_LOADS:\n'
    )),
    (405, 411, (
        b'            if index >= len(owner.data):\n'
        b'                raise HIAProgramTrap("bounds", "byte load outside the borrowed buffer")\n'
        b'            result = [owner.data[index]]\n'
    )),
    (415, 421, (
        b'            if index >= len(owner.data):\n'
        b'                raise HIAProgramTrap("bounds", "byte store outside the borrowed buffer")\n'
        b'            owner.data[index] = value\n'
    )),
    (428, 432, (
        b'                fill_bytes(owner.data, 0, len(owner.data), value)\n'
    )),
    (440, 447, (
        b'            if size > len(destination.data) or size > len(source.data):\n'
        b'                raise HIAProgramTrap("bounds", "bulk copy exceeds an owner extent")\n'
        b'            # Distinct live allocations are guaranteed by the verified roots.\n'
        b'            memoryview(destination.data)[:size] = memoryview(source.data)[:size]\n'
    )),
    (457, 471, (
        b'            if (destination > extent or source > extent\n'
        b'                    or size > extent - destination or size > extent - source):\n'
        b'                raise HIAProgramTrap("bounds", "in-place byte range exceeds owned extent")\n'
        b'            if size:\n'
        b'                # Match memmove overlap semantics without O(size) host scratch.\n'
        b'                try:\n'
        b'                    move_bytes(owner.data, destination, source, size)\n'
        b'                except MemoryError as exc:\n'
        b'                    raise HIAProgramBudgetExceeded(\n'
        b'                        "host_memory", "in-place copy exceeds host memory") from exc\n'
    )),
    (478, 489, (
        b'            if offset > extent or size > extent - offset:\n'
        b'                raise HIAProgramTrap("bounds", "fill range exceeds owned extent")\n'
        b'            if size:\n'
        b'                try:\n'
        b'                    fill_bytes(owner.data, offset, size, value)\n'
        b'                except MemoryError as exc:\n'
        b'                    raise HIAProgramBudgetExceeded(\n'
        b'                        "host_memory", "range fill exceeds host memory") from exc\n'
    )),
    (498, 508, (
        b'            if (dst_offset > dst_size or src_offset > src_size\n'
        b'                    or size > dst_size - dst_offset or size > src_size - src_offset):\n'
        b'                raise HIAProgramTrap("bounds", "cross-owner range copy exceeds byte extent")\n'
        b'            if size:\n'
        b'                memoryview(destination.data)[dst_offset:dst_offset + size] = (\n'
        b'                    memoryview(source.data)[src_offset:src_offset + size])\n'
    )),
    (514, 522, (
        b'            # Snapshot both source bytes before modifying either position.\n'
        b'            if left >= len(owner.data) or right >= len(owner.data):\n'
        b'                raise HIAProgramTrap("bounds", "swap byte offset outside owner extent")\n'
        b'            a, b = owner.data[left], owner.data[right]\n'
        b'            owner.data[left], owner.data[right] = b, a\n'
    )),
    (560, 561, (
        b'                    value, parent = values[index], bindings[origin]\n'
        b'                    _underlying(value)\n'
        b'                    _underlying(parent)\n'
        b'                    if (not isinstance(value, _View) or not isinstance(parent, _View)\n'
        b'                            or typ == "mutbuf" and (not value.mutable or not parent.mutable)):\n'
        b'                        raise HIAProgramRejected("returned view permission invariant", "E_HIA_RUNTIME_INVARIANT")\n'
        b'                    if value is parent:\n'
        b'                        # Forwarding must not expose one consumable runtime view\n'
        b"                        # as both the caller's parent and its returned child.\n"
        b'                        values[index] = _View(parent, typ == "mutbuf")\n'
        b'                        self.loans_started += 1\n'
        b'                    elif value.parent is not parent:\n'
        b'                        raise HIAProgramRejected("returned view origin invariant", "E_HIA_RUNTIME_INVARIANT")\n'
    )),
    (571, 597, b""),
    (616, 623, (
        b'            validate_execution_observation(status, resources, steps=self.steps,\n'
    )),
    (643, 935, b""),
    (990, 991, (
        b'        values = machine.invoke(fn, arguments)\n'
    )),
    (1001, 1002, (
        b'    if machine.owners or machine.chains or machine.loans_started != machine.loans_ended:\n'
    )),
)


_ALLOCATION_INVERSE = (
    (208, 212, (
        b'        if self.scalar_reference is not None:\n'
        b'            decision, attempts = self.scalar_reference.allocation(\n'
        b'                size, self.max_heap_bytes, self.live_bytes, self.allocation_attempts, self.allocation_fail_at)\n'
        b'        else:\n'
    )),
    (213, 217, b''),
    (260, 269, b''),
    (279, 280, (
        b"            if not hasattr(self, '_package_integer'):\n"
        b'                from .hia_default_native import default_integer_image\n'
        b'                self._package_integer = default_integer_image()\n'
        b'            package_scalar = self._package_integer\n'
    )),
)

_LEDGER_INVERSE = (
    (18, 20, (
        b'from .hia_execution_ledger_native import SELECTOR as LEDGER_SELECTOR, installed_execution_ledger\n'
        b'from .hia_opcodes import ExecutionObservationRejected, WORD_LOADS, WORD_STORES, validate_execution_observation\n'
    )),
    (634, 635, (
        b'            validator = validate_execution_observation\n'
        b'            selected = os.environ.get(LEDGER_SELECTOR)\n'
        b'            if selected is not None:\n'
        b'                if not selected:\n'
        b"                    raise ValueError('native execution ledger selector must not be empty')\n"
        b'                validator = installed_execution_ledger(selected).validate\n'
    )),
)

_BORROWED_INVERSE = (
    (269, 275, b''),
    (417, 419, b'            if self.scalar_reference is not None:\n'),
    (421, 422, b'                    result = [self.scalar_reference.byte_operation(operation, owner.data, offset=index)]\n'),
    (423, 424, b'                    self.scalar_reference.byte_operation(operation, owner.data, offset=index, value=args[2])\n'),
    (430, 433, (
        b'            if self.scalar_reference is not None:\n'
        b'                result = [self.scalar_reference.byte_operation("load", owner.data, offset=index)]\n'
    )),
    (441, 444, (
        b'            if self.scalar_reference is not None:\n'
        b'                self.scalar_reference.byte_operation("store", owner.data, offset=index, value=value)\n'
    )),
)

_BULK_INVERSE = (
    (17, 18, b''),
    (270, 271, b'    def borrowed_byte_operation(self):\n'),
    (273, 275, b''),
    (458, 461, (
        b'                if self.scalar_reference is not None:\n'
        b'                    self.scalar_reference.byte_operation("fill", owner.data, count=len(owner.data), value=value)\n'
    )),
    (471, 474, (
        b'            if self.scalar_reference is not None:\n'
        b'                self.scalar_reference.byte_operation("copy", destination.data, source=source.data, count=size)\n'
    )),
    (490, 494, (
        b'                if self.scalar_reference is not None:\n'
        b'                    self.scalar_reference.byte_operation("move", owner.data, offset=destination,\n'
        b'                                                        source_offset=source, count=size)\n'
    )),
    (512, 515, (
        b'                if self.scalar_reference is not None:\n'
        b'                    self.scalar_reference.byte_operation("fill", owner.data, offset=offset, count=size, value=value)\n'
    )),
    (532, 536, (
        b'            if self.scalar_reference is not None:\n'
        b'                self.scalar_reference.byte_operation("copy_range", destination.data, offset=dst_offset,\n'
        b'                                                    source=source.data, source_offset=src_offset, count=size)\n'
    )),
    (549, 552, (
        b'            if self.scalar_reference is not None:\n'
        b'                self.scalar_reference.byte_operation("swap", owner.data, offset=left, source_offset=right)\n'
    )),
)

_GRAPH_INVERSE = (
    (623, 624, b''),
    (625, 632, (
        b'        result = (None if native is None else\n'
        b'                  native.program(self.program.canonical_bytes, fn["name"], arguments,\n'
        b'                                 self.max_steps, self.max_call_depth, machine=self))\n'
    )),
    (684, 685, b'    def __init__(self, machine):\n'),
    (686, 687, b'        self.native = machine.scalar_reference\n'),
)

# The actual current interpreter keeps the old comprehension for every
# non-exact-string opcode. Restore the complete preceding source, then apply
# the already admitted graph/resource chain; no unknown source is normalized.
_OPCODE_MEMBERSHIP_INVERSE = (
    (296, 301, b'        elif op in {f"int.{a}.{m}" for a in ("add", "sub", "mul") for m in ("checked", "wrap")}:\n'),
)

# The admitted current source also retains privileged-opcode refusals and
# the verified-snapshot entry. These exact data-only inverses recover the
# older reference image without changing either current execution body.
_CURRENT_PREPARED_RUNTIME_INVERSE = ((285, 289, b''), (987, 1001, b''))
_CURRENT_OPCODE_MEMBERSHIP_INVERSE = ((300, 305, b'        elif op in {f"int.{a}.{m}" for a in ("add", "sub", "mul") for m in ("checked", "wrap")}:\n'),)

# Restore the exact preceding ordinary operation before all retained
# historical relations. This is data custody, not executed old code.
_CURRENT_EXACT_COMPARISON_INVERSE = ((335, 350, b'            result = [{"compare.eq": a == b, "compare.ne": a != b,\n                       "compare.lt": a < b, "compare.le": a <= b,\n                       "compare.gt": a > b, "compare.ge": a >= b}[op]]\n'),)

# Restore the complete original opcode chain before retained history.
# The literal selector changes no operation body or foreign path.
_CURRENT_LITERAL_SELECTOR_INVERSE = ((300, 912, b'        elif op in ({"int.add.checked", "int.add.wrap", "int.sub.checked",\n                     "int.sub.wrap", "int.mul.checked", "int.mul.wrap"}\n                    # Literal types avoid mutable type/str globals and opcode hooks.\n                    if ().__class__.__class__(op) is "".__class__ else\n                    {f"int.{a}.{m}" for a in ("add", "sub", "mul") for m in ("checked", "wrap")}):\n            a, b = args\n            kind = op.split(".")[1]\n            value = a + b if kind == "add" else a - b if kind == "sub" else a * b\n            result = [(_checked if op.endswith("checked") else _wrap)(value, typ)]\n        elif op in {"int.div.checked", "int.rem.checked"}:\n            a, b = args\n            if b == 0:\n                raise HIAProgramTrap("division_by_zero", "integer divisor is zero")\n            lo, _ = integer_range(typ)\n            if typ.startswith("i") and a == lo and b == -1:\n                raise HIAProgramTrap("overflow", "signed minimum divided by minus one")\n            quotient = abs(a) // abs(b)\n            if (a < 0) != (b < 0):\n                quotient = -quotient\n            result = [quotient if op == "int.div.checked" else a - quotient * b]\n        elif op in {"int.shl.checked", "int.shr.checked"}:\n            a, b = args\n            if not 0 <= b < WIDTHS[typ]:\n                raise HIAProgramTrap("overflow", "shift count is outside the word width")\n            result = [_wrap(a << b, typ) if op == "int.shl.checked" else a >> b]\n        elif op == "int.neg.checked":\n            result = [_checked(-args[0], typ)]\n        elif op in {"bit.and", "bit.or", "bit.xor"}:\n            a, b = args\n            value = a & b if op == "bit.and" else a | b if op == "bit.or" else a ^ b\n            result = [_wrap(value, typ)]\n        elif op == "bit.not":\n            result = [_wrap(~args[0], typ)]\n        elif op.startswith("compare."):\n            a, b = args\n            # Builtin type from a literal never reads a caller\'s __class__ or\n            # mutable type/int/str globals. Foreign values retain every original\n            # comparison, including exceptions from a nonselected operator.\n            result = [\n                (a == b if op == "compare.eq" else a != b if op == "compare.ne"\n                 else a < b if op == "compare.lt" else a <= b if op == "compare.le"\n                 else a > b if op == "compare.gt" else a >= b)\n                if ((0).__class__.__class__(op) is "".__class__\n                    and (0).__class__.__class__(a) is (0).__class__\n                    and (0).__class__.__class__(b) is (0).__class__\n                    and op in {"compare.eq", "compare.ne", "compare.lt",\n                               "compare.le", "compare.gt", "compare.ge"})\n                else {"compare.eq": a == b, "compare.ne": a != b,\n                      "compare.lt": a < b, "compare.le": a <= b,\n                      "compare.gt": a > b, "compare.ge": a >= b}[op]]\n        elif op == "bool.not":\n            result = [not args[0]]\n        elif op == "bool.and":\n            result = [args[0] and args[1]]\n        elif op == "bool.or":\n            result = [args[0] or args[1]]\n        elif op == "int.cast":\n            result = [(_checked if attrs["mode"] == "checked" else _wrap)(args[0], typ)]\n        elif op == "select":\n            result = [args[1] if args[0] else args[2]]\n        elif op in {"buffer.new", "buffer.try_new"}:\n            owner, ok = self.allocate(args[0], op == "buffer.try_new")\n            result = [owner] + ([ok] if op == "buffer.try_new" else [])\n        elif op == "buffer.len":\n            result = [len(_underlying(args[0]).data)]\n        elif op == "chain.empty":\n            result = [self.new_chain()]\n        elif op == "chain.try_push":\n            chain, payload = args\n            head = self.chain_head(chain)\n            _underlying(payload)\n            storage, ok = self.allocate(CHAIN_NODE_BYTES, True)\n            if ok:\n                node = _ChainNode(storage, payload, head)\n                self.chain_nodes_created += 1\n                fallback = self.new_owner(bytearray())\n                self.consume_chain(chain)\n                result = [self.new_chain(node), fallback, True]\n            else:\n                # The failed allocation\'s logical empty owner is internal.\n                # Both caller-owned inputs survive in fresh output names.\n                self.drop(storage)\n                self.consume_chain(chain)\n                result = [self.new_chain(head), payload, False]\n            for name in names:\n                del env[name]\n        elif op == "chain.pop":\n            head = self.consume_chain(args[0])\n            if head is None:\n                result = [self.new_chain(), self.new_owner(bytearray()), False]\n            else:\n                tail, payload = head.tail, head.payload\n                self.drop(head.storage)\n                self.chain_nodes_dropped += 1\n                head.tail = None\n                result = [self.new_chain(tail), payload, True]\n            del env[names[0]]\n        elif op == "chain.is_empty":\n            result = [self.chain_head(args[0]) is None]\n        elif op in {"chain.head_read", "chain.head_mut"}:\n            head = self.chain_head(args[0])\n            if head is None:\n                raise HIAProgramTrap("bounds", "head borrow of an empty chain")\n            _underlying(head.payload)\n            result = [_View(head.payload, op == "chain.head_mut")]\n            self.loans_started += 1\n        elif op in {"borrow.read", "borrow.mut"}:\n            _underlying(args[0])\n            result = [_View(args[0], op == "borrow.mut")]\n            self.loans_started += 1\n        elif op == "loan.end":\n            view = args[0]\n            _underlying(view)\n            if not isinstance(view, _View):\n                raise HIAProgramRejected("end of non-view", "E_HIA_RUNTIME_INVARIANT")\n            view.active = False\n            self.loans_ended += 1\n            del env[names[0]]\n        elif op == "owner.move":\n            if isinstance(args[0], _Chain):\n                self.chain_head(args[0])\n            else:\n                _underlying(args[0])\n            result = [env.pop(names[0])]\n        elif op == "owner.drop":\n            if isinstance(args[0], _Chain):\n                self.drop_chain(args[0])\n            else:\n                self.drop(args[0])\n            del env[names[0]]\n        elif op in WORD_LOADS or op in WORD_STORES:\n            owner, index = _underlying(args[0]), args[1]\n            if op in WORD_STORES and (not isinstance(args[0], _View) or not args[0].mutable):\n                raise HIAProgramRejected("word store through non-mutable view", "E_HIA_RUNTIME_INVARIANT")\n            extent = len(owner.data)\n            # The complete fixed-width range is checked before any memory\n            # access. In particular subtraction cannot underflow and no short\n            # store may modify a prefix before trapping.\n            if index > extent or 8 > extent - index:\n                raise HIAProgramTrap("bounds", "u64 word outside the borrowed buffer")\n            byte_operation = self.borrowed_byte_operation()\n            if byte_operation is not None:\n                operation = op.removeprefix("buffer.")\n                if op in WORD_LOADS:\n                    result = [byte_operation(operation, owner.data, offset=index)]\n                else:\n                    byte_operation(operation, owner.data, offset=index, value=args[2])\n            elif op in WORD_LOADS:\n                result = [int.from_bytes(owner.data[index:index + 8], WORD_LOADS[op])]\n            else:\n                owner.data[index:index + 8] = args[2].to_bytes(8, WORD_STORES[op])\n        elif op == "buffer.load":\n            owner, index = _underlying(args[0]), args[1]\n            byte_operation = self.borrowed_byte_operation()\n            if byte_operation is not None:\n                result = [byte_operation("load", owner.data, offset=index)]\n            else:\n                if index >= len(owner.data):\n                    raise HIAProgramTrap("bounds", "byte load outside the borrowed buffer")\n                result = [owner.data[index]]\n        elif op == "buffer.store":\n            owner, index, value = _underlying(args[0]), args[1], args[2]\n            if not isinstance(args[0], _View) or not args[0].mutable:\n                raise HIAProgramRejected("write through non-mutable view", "E_HIA_RUNTIME_INVARIANT")\n            byte_operation = self.borrowed_byte_operation()\n            if byte_operation is not None:\n                byte_operation("store", owner.data, offset=index, value=value)\n            else:\n                if index >= len(owner.data):\n                    raise HIAProgramTrap("bounds", "byte store outside the borrowed buffer")\n                owner.data[index] = value\n        elif op == "buffer.fill":\n            owner, value = _underlying(args[0]), args[1]\n            if not isinstance(args[0], _View) or not args[0].mutable:\n                raise HIAProgramRejected("fill without a mutable view", "E_HIA_RUNTIME_INVARIANT")\n            # Bounded host scratch, not an O(owner_length) temporary.\n            # The HIA Owner allocation and its declared effects are unchanged.\n            try:\n                byte_operation = self.borrowed_byte_operation(bounded=True)\n                if byte_operation is not None:\n                    byte_operation("fill", owner.data, count=len(owner.data), value=value)\n                else:\n                    fill_bytes(owner.data, 0, len(owner.data), value)\n            except MemoryError as exc:\n                raise HIAProgramBudgetExceeded("host_memory", "bulk fill exceeds host memory") from exc\n        elif op == "buffer.copy":\n            destination, source, size = _underlying(args[0]), _underlying(args[1]), args[2]\n            if not isinstance(args[0], _View) or not args[0].mutable or not isinstance(args[1], _View):\n                raise HIAProgramRejected("copy requires checked mutable and shared loans", "E_HIA_RUNTIME_INVARIANT")\n            if destination is source:\n                raise HIAProgramRejected("copy alias escaped static owner verification", "E_HIA_RUNTIME_INVARIANT")\n            byte_operation = self.borrowed_byte_operation()\n            if byte_operation is not None:\n                byte_operation("copy", destination.data, source=source.data, count=size)\n            else:\n                if size > len(destination.data) or size > len(source.data):\n                    raise HIAProgramTrap("bounds", "bulk copy exceeds an owner extent")\n                # Distinct live allocations are guaranteed by the verified roots.\n                memoryview(destination.data)[:size] = memoryview(source.data)[:size]\n        elif op == "buffer.move_within":\n            # Exact memmove semantics, including overlapping byte ranges.\n            # All offsets are already verified usize; prove each subrange\n            # fits before any write (subtraction cannot underflow here).\n            owner = _underlying(args[0])\n            destination, source, size = args[1:]\n            if not isinstance(args[0], _View) or not args[0].mutable:\n                raise HIAProgramRejected("in-place move needs a unique mutable loan",\n                                         "E_HIA_RUNTIME_INVARIANT")\n            extent = len(owner.data)\n            try:\n                byte_operation = self.borrowed_byte_operation(bounded=True)\n                if byte_operation is not None:\n                    byte_operation("move", owner.data, offset=destination,\n                                   source_offset=source, count=size)\n                else:\n                    if (destination > extent or source > extent\n                            or size > extent - destination or size > extent - source):\n                        raise HIAProgramTrap("bounds", "in-place byte range exceeds owned extent")\n                    # Match memmove overlap semantics without O(size) host scratch.\n                    if size:\n                        move_bytes(owner.data, destination, source, size)\n            except MemoryError as exc:\n                raise HIAProgramBudgetExceeded(\n                    "host_memory", "in-place copy exceeds host memory") from exc\n        elif op == "buffer.fill_range":\n            view, offset, size, value = args\n            owner = _underlying(view)\n            if not isinstance(view, _View) or not view.mutable:\n                raise HIAProgramRejected("range fill requires unique mutable loan",\n                                         "E_HIA_RUNTIME_INVARIANT")\n            extent = len(owner.data)\n            try:\n                byte_operation = self.borrowed_byte_operation(bounded=True)\n                if byte_operation is not None:\n                    byte_operation("fill", owner.data, offset=offset, count=size, value=value)\n                else:\n                    if offset > extent or size > extent - offset:\n                        raise HIAProgramTrap("bounds", "fill range exceeds owned extent")\n                    if size:\n                        fill_bytes(owner.data, offset, size, value)\n            except MemoryError as exc:\n                raise HIAProgramBudgetExceeded(\n                    "host_memory", "range fill exceeds host memory") from exc\n        elif op == "buffer.copy_range":\n            dest_view, src_view = args[:2]\n            destination, source = _underlying(dest_view), _underlying(src_view)\n            dst_offset, src_offset, size = args[2:]\n            if (not isinstance(dest_view, _View) or not dest_view.mutable\n                    or not isinstance(src_view, _View) or destination is source):\n                raise HIAProgramRejected("range copy violates checked distinct-owner loans",\n                                         "E_HIA_RUNTIME_INVARIANT")\n            dst_size, src_size = len(destination.data), len(source.data)\n            byte_operation = self.borrowed_byte_operation()\n            if byte_operation is not None:\n                byte_operation("copy_range", destination.data, offset=dst_offset,\n                               source=source.data, source_offset=src_offset, count=size)\n            else:\n                if (dst_offset > dst_size or src_offset > src_size\n                        or size > dst_size - dst_offset or size > src_size - src_offset):\n                    raise HIAProgramTrap("bounds", "cross-owner range copy exceeds byte extent")\n                if size:\n                    memoryview(destination.data)[dst_offset:dst_offset + size] = (\n                        memoryview(source.data)[src_offset:src_offset + size])\n        elif op == "buffer.swap":\n            owner = _underlying(args[0])\n            left, right = args[1:]\n            if not isinstance(args[0], _View) or not args[0].mutable:\n                raise HIAProgramRejected("swap needs one live mutable borrow",\n                                         "E_HIA_RUNTIME_INVARIANT")\n            byte_operation = self.borrowed_byte_operation()\n            if byte_operation is not None:\n                byte_operation("swap", owner.data, offset=left, source_offset=right)\n            else:\n                # Snapshot both source bytes before modifying either position.\n                if left >= len(owner.data) or right >= len(owner.data):\n                    raise HIAProgramTrap("bounds", "swap byte offset outside owner extent")\n                a, b = owner.data[left], owner.data[right]\n                owner.data[left], owner.data[right] = b, a\n        elif op == "call":\n            callee = self.functions[attrs["function"]]\n            for name, param in zip(names, callee["params"]):\n                if param["type"] in OWNERS:\n                    del env[name]\n            result = self.invoke(callee, args, depth + 1)\n        else:\n            raise HIAProgramRejected("unhandled verified opcode", "E_HIA_RUNTIME_INVARIANT")\n'),)

_PACKAGE_PREDECESSORS = {
    CURRENT_LITERAL_SELECTOR_SHA256: (CURRENT_EXACT_COMPARISON_SHA256, _CURRENT_LITERAL_SELECTOR_INVERSE),
    CURRENT_EXACT_COMPARISON_SHA256: (CURRENT_OPCODE_MEMBERSHIP_SHA256, _CURRENT_EXACT_COMPARISON_INVERSE),
    CURRENT_PREPARED_RUNTIME_SHA256: (PACKAGE_GRAPH_SHA256, _CURRENT_PREPARED_RUNTIME_INVERSE),
    CURRENT_OPCODE_MEMBERSHIP_SHA256: (CURRENT_PREPARED_RUNTIME_SHA256, _CURRENT_OPCODE_MEMBERSHIP_INVERSE),
    OPCODE_MEMBERSHIP_SHA256: (PACKAGE_GRAPH_SHA256, _OPCODE_MEMBERSHIP_INVERSE),
    PACKAGE_GRAPH_SHA256: (PACKAGE_BULK_SHA256, _GRAPH_INVERSE),
    PACKAGE_BULK_SHA256: (PACKAGE_LEDGER_BORROWED_SHA256, _BULK_INVERSE),
    PACKAGE_ALLOCATION_SHA256: (INITIAL_PACKAGE_SCALAR_SHA256, _ALLOCATION_INVERSE),
    PACKAGE_LEDGER_SHA256: (PACKAGE_ALLOCATION_SHA256, _LEDGER_INVERSE),
    PACKAGE_BORROWED_SHA256: (PACKAGE_ALLOCATION_SHA256, _BORROWED_INVERSE),
    PACKAGE_LEDGER_BORROWED_SHA256: (PACKAGE_LEDGER_SHA256, _BORROWED_INVERSE),
}


def word_runtime_source(raw):
    """Recover the v9 image from its admitted typed-resource successor."""
    digest = sha256(raw).hexdigest() if type(raw) is bytes else None
    while digest in _PACKAGE_PREDECESSORS:
        previous, inverse = _PACKAGE_PREDECESSORS[digest]
        lines = raw.splitlines(keepends=True)
        for start, stop, replacement in reversed(inverse):
            lines[start:stop] = [replacement]
        raw = b''.join(lines)
        digest = sha256(raw).hexdigest()
        if digest != previous:
            raise ValueError('the package interpreter differs from its complete predecessor')
    additions = {
        PACKAGE_INTEGER_SHA256: ((274, 276), (265, 271), (17, 18)),
        INITIAL_PACKAGE_SCALAR_SHA256: ((273, 275), (264, 270)),
    }
    if digest in additions:
        lines = raw.splitlines(keepends=True)
        for start, stop in additions[digest]:
            del lines[start:stop]
        raw = b''.join(lines)
    if type(raw) is not bytes or sha256(raw).hexdigest() != TYPED_RESOURCE_SHA256:
        raise ValueError('the typed-resource interpreter source differs')
    lines = raw.splitlines(keepends=True)
    for start, stop, previous in reversed(_PREVIOUS_LINES):
        lines[start:stop] = [previous]
    restored = b''.join(lines)
    if sha256(restored).hexdigest() != WORD_RUNTIME_SHA256:
        raise ValueError('the resource interpreter does not reconstruct its complete v9 predecessor')
    return restored
