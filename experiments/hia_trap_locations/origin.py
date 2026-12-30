"""Read the first language trap in a fresh private instance of the checked VM."""
from hepta.hia_program_runtime import _Machine, _Owner, _View, _underlying, HIAProgramTrap
from check import require


class Term(dict):
    """Watch the VM's selected edge and explicit trap, preserving its values."""
    def __init__(self, term, vm, loc):
        super().__init__(term)
        self.vm = vm
        self.loc = loc

    def __getitem__(self, key):
        value = super().__getitem__(key)
        if key in ("then", "else"):
            self.vm.edges.append((*self.loc, key == "then"))
        if key == "code" and self.get("op") == "trap":
            require(self.vm.site is None and value == "user", "terminal trap")
            self.vm.site = dict(location=(*self.loc, "term"), op="trap", cause=value,
                                edges=self.vm.edges.copy(), reason="explicit")
        return value


def failing_operation(vm, ins, env, cause):
    args = [env[name] for name in ins["args"]]
    op = ins["op"]
    if op in ("buffer.load", "buffer.store"):
        index = args[1]
        length = len(_underlying(args[0]).data)
        require(cause == "bounds" and index >= length, "byte guard")
        return dict(reason="index", index=index, length=length)
    if op in ("buffer.copy_range", "buffer.move_within"):
        dest, src, count = args[-3:]
        n = len(_underlying(args[0]).data)
        m = n if op == "buffer.move_within" else len(_underlying(args[1]).data)
        # The fixtures only fail the count guard. Record both predicates so
        # the first failing machine comparison is distinguishable.
        require(cause == "bounds" and dest <= n and src <= m and
                (count > n - dest or count > m - src), "range guard")
        return dict(reason="destination_count" if count > n - dest else "source_count",
                    destination=dest, source=src, count=count, dst_size=n, src_size=m)
    if op == "int.add.checked":
        total = sum(args)
        require(cause == "overflow" and ins["out"][0]["type"] == "u32" and
                (1 << 32) <= total < (1 << 64), "u32 overflow")
        return dict(reason="narrow_u32", total=total)
    if op == "chain.head_read":
        require(cause == "bounds" and vm.chain_head(args[0]) is None, "chain guard")
        return dict(reason="empty_head")
    raise ValueError(("unsupported source site", op))


class Watch(_Machine):
    def __init__(self, program):
        super().__init__(program, 500000, 4 << 20, None, 256)
        self.site = None
        self.locations = {}
        self.edges = []
        self.guards = []
        for name, fn in self.functions.items():
            for block in fn["blocks"]:
                loc = (name, block["id"])
                for i, ins in enumerate(block["ops"]):
                    self.locations[id(ins)] = (*loc, i)
                block["term"] = Term(block["term"], self, loc)

    def guard(self, branch, relation, op, left, right):
        self.guards.append((branch, relation, op, left, right))
        return relation

    def checks(self, ins, env):
        # Reconstruct the semantic predicates, including successful ones
        # preceding a later failure. The range checks use x64 lowering order.
        op = ins["op"]
        args = [env[x] for x in ins["args"]]
        if op in ("buffer.load", "buffer.store"):
            index, n = args[1], len(_underlying(args[0]).data)
            self.guard("jb", index < n, "cmp", index, n)
        elif op in ("buffer.copy_range", "buffer.move_within"):
            dest, src, count = args[-3:]
            for offset, owner in ((dest, args[0]), (src, args[1] if op == "buffer.copy_range" else args[0])):
                n = len(_underlying(owner).data)
                if not self.guard("jbe", offset <= n, "cmp", offset, n):
                    break
                if not self.guard("jbe", count <= n-offset, "cmp", count, n-offset):
                    break
        elif op == "chain.head_read":
            require(self.chain_head(args[0]) is None, "only empty head case")
            self.guard("jne", False, "test", 0, 0)
        elif op == "int.add.checked":
            require(ins["out"][0]["type"] == "u32", "u32 only")
            total = sum(args)
            self.guard("jae", total < 1 << 64, "add", *args)
            self.guard("je", total < 1 << 32, "cmp", total & 0xffffffff, total)
        elif op == "int.sub.checked":
            require(ins["out"][0]["type"] in ("usize", "u64"), "unsigned subtraction")
            self.guard("jae", args[0] >= args[1], "sub", *args)

    def operation(self, ins, env, depth):
        self.checks(ins, env)
        try:
            return super().operation(ins, env, depth)
        except HIAProgramTrap as trap:
            # A nested call propagates the same exception through every frame.
            if self.site is None:
                facts = failing_operation(self, ins, env, trap.code)
                self.site = dict(location=self.locations[id(ins)], op=ins["op"], cause=trap.code,
                                 depth=depth, **facts)
            raise


def locate(program, name, args, data, reference):
    vm = Watch(program)
    owner = None
    if data is not None:
        require(name == "read_byte", "only the fixed read-only borrowed entry")
        owner = _Owner(-1, bytearray(data))
        args = (_View(owner, False), *args)
    try:
        vm.invoke(vm.functions[name], args)
    except HIAProgramTrap as trap:
        require(vm.site is not None and vm.site["cause"] == trap.code == reference["trap"],
                "VM trap classification")
        require(owner is None or owner.data == data, "borrow mutation")
        return vm.site, vm.guards
    raise ValueError("expected trap returned")
