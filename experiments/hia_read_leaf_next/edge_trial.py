"""Exploratory coalescing across slow exits. These are data-only Agent choices."""


def colocate(program, original, leaf, more=False):
    import schedule
    p = schedule.schedule(program,original,leaf)
    fn, = program.as_dict()["functions"]
    saved = p["base"]["value_registers"][fn["name"]]
    extra = p["transient_registers"]
    blocks = {b["id"]:b for b in fn["blocks"]}
    def set_block(name, homes, ties):
        b=blocks[name]
        names={x["name"] for x in b["params"]+[o["out"][0] for o in b["ops"]]}
        for key in names:
            saved.pop(key,None)
            extra.pop(key,None)
        p["in_place"] = [v for v in p["in_place"] if v not in names]+ties
        for key,reg in homes.items():
            if key not in names:
                raise ValueError("unknown local "+key)
            (saved if reg in leaf.plans.VALUE_REGISTERS else extra)[key]=reg
    set_block("partial",dict(after_word="r8",pnum="r9",pstate="rdi",pbad="r12",poff="rbx",last="r13"),["poff"])
    # The bounded-index subregion only needs its output register in the emitted object.
    set_block("first_bad",dict(pbp="r8",pbc="r9",all_stops="r12",first_index="rbx",skip_length="rsi",
                              after_prefix="r13",pbyte="rdi",slow_pos="r14",pblen="rbx",pbrem="r13",
                              braced="r15",pbwide="r12",pbfull="rbx"),
              ["skip_length","after_prefix","slow_pos","pbrem"])
    if more:
        set_block("attribute",dict(at="r8",abase="r9",anum="rbx",aword="r12",apos="r13",anext="r14",
                                  is_value="r15"),["anum"])
    return p


def edge(program, *, plan: dict, **args):
    from hepta import hia_read_leaf_machine as leaf
    import bounded
    return bounded.emit(program,plan=colocate(program,plan,leaf),**args)


def plus(program, *, plan: dict, **args):
    from hepta import hia_read_leaf_machine as leaf
    import bounded
    return bounded.emit(program,plan=colocate(program,plan,leaf,True),**args)
