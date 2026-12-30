"""Independent ELF64 readback of the single fixed Android static test image."""
import struct

from build import need, sha


def inspect(data, bodies):
    def fields(fmt, at):
        return struct.unpack_from("<"+fmt, data, at)

    def segment(at, n):
        need(0 <= at <= at+n <= len(data), "ELF extent")
        return data[at:at+n]

    def string(pool, key):
        need(key < len(pool), "name offset")
        return pool[key:pool.index(0,key)].decode("ascii")

    need(data[:7]==b"\x7fELF\x02\x01\x01" and fields("HHI",16)==(2,183,1), "AArch64 executable")
    entry, phoff, shoff = fields("3Q",24)
    phsz, phnum, shsz, shnum, shstr = fields("5H",54)
    need(phsz==56 and shsz==64 and phnum and shnum, "header dimensions")
    loads, stack, relro = [], 0, 0
    for j in range(phnum):
        kind, flags, at, va, _, n, size, align = fields("II6Q",phoff+phsz*j)
        need(kind not in (2,3), "dynamic image")
        if kind == 1:
            need(n <= size and at+n <= len(data), "segment extent")
            need(flags & 3 != 3 and align>=16384 and (va-at)%align==0, "load permissions or alignment")
            loads.append((flags,at,va,n,align))
        if kind == 0x6474e551:
            need(not flags&1, "executable stack")
            stack += 1
        if kind == 0x6474e552:
            relro += 1
    need(stack==1 and relro==1, "expected GNU stack and RELRO")
    rows = [fields("IIQQQQIIQQ",shoff+shsz*j) for j in range(shnum)]

    def contents(row):
        return segment(row[4], row[5])

    pool = contents(rows[shstr])
    sections = {string(pool, r[0]): i for i,r in enumerate(rows)}
    need(not ({".interp",".dynamic",".dynsym"} & sections.keys()), "dynamic sections")
    note = rows[sections[".note.android.ident"]]
    n = contents(note)
    ns, ds, typ = struct.unpack_from("<III",n,0)
    need((ns,typ)==(8,1) and n[12:20]==b"Android\0" and ds>=132 and len(n)>=152, "Android note")
    api = note[4]+20
    need(fields("I",api)==(24,), "Android API")
    ndk = [n[i:i+64].split(b"\0",1)[0].decode() for i in (24,88)]
    need(ndk == ["r28b","13356709"], "Android NDK note")
    text_id = sections[".text"]
    text = rows[text_id]
    raw = contents(text)
    base = text[3]
    need(text[2]&7==6 and base<=entry<base+len(raw), "entry in executable .text")
    need(any(flags&7==5 and va<=base and base+len(raw)<=va+n and base-va==text[4]-at
             for flags,at,va,n,_ in loads), "executable load agreement")
    table = rows[sections[".symtab"]]
    need(table[9]==24 and table[5]%24==0, "symbol table dimensions")
    pool = contents(rows[table[6]])
    needed = {"_start","__libc_init","main","kit_example","write","mmap","sigaction",
              "memcpy","memset","memcmp"} | set(bodies)
    syms, groups = {}, set()
    for j in range(table[5]//24):
        name, info, visibility, ix, address, size = fields("IBBHQQ",table[4]+24*j)
        label = string(pool,name)
        if ix == text_id and label.startswith("HIA_SDK_") and info&15 == 2:
            groups.add(label)
        if (label not in needed and label not in groups) or ix==0:
            continue
        need(ix==text_id and info&15 in (2,10) and label not in syms,
             ("unexpected function",label,info,ix))
        start = address-base
        need(0<=start<=start+size<=len(raw), "symbol extent")
        syms[label] = start, size, info
    need(set(syms)==needed|groups, ("symbol inventory", sorted(needed-set(syms))))
    need(entry%4==0 and entry==base+syms["_start"][0], "entry must match _start")
    positions = {"machine":18,"api":api,"entry":24}
    for label, expected in bodies.items():
        offset, size, info = syms[label]
        need(size==len(expected) and info==18 and raw[offset:offset+size]==expected, "linked bytes "+label)
        positions[label] = text[4]+offset
    # The pinned NDK startup branches to its initializer. In its straight-line
    # sequence ADRP/LDR load the address of main into x2 before BL __libc_init.
    # Offsets are deliberately specific to this r28b static startup object.
    pos = syms["_start"][0]
    words = struct.unpack_from("<35I",raw,pos)
    need(words[4]==0x14000001, "startup branch")
    adrp, ldr, call = words[25], words[33], words[34]
    need(adrp&0x9f00001f==0x90000002 and ldr&0xffc003ff==0xf9400042, "startup ADRP/LDR x2")
    imm = ((adrp>>29)&3) | (((adrp>>5)&0x7ffff)<<2)
    page = ((entry+100)&~4095) + (((imm^0x100000)-0x100000)<<12)
    pointer = page + ((ldr>>10)&4095)*8
    pointer_at, = [at+pointer-va for _,at,va,n,_ in loads if va<=pointer<=va+n-8]
    need(fields("Q",pointer_at)==(base+syms["main"][0],), "main address for bionic")
    dest = entry+136+4*(((call&0x3ffffff)^0x2000000)-0x2000000)
    need(call>>26==0b100101 and dest==base+syms["__libc_init"][0],"bionic init target")
    positions.update(start_branch=text[4]+pos+16, main_pointer=pointer_at,
                     libc_init_call=text[4]+pos+136)
    # Direct BL targets from the SDK caller into HIA and the bionic wrappers.
    def branches(label):
        pos,n,_ = syms[label]
        out = []
        for pc in range(pos,pos+n,4):
            op, = struct.unpack_from("<I",raw,pc)
            if op>>26==0b100101:
                disp = ((op&0x3ffffff)^0x2000000)-0x2000000
                out.append(pc+4*disp)
        return out

    main_calls = branches("main")
    runner_calls = branches("kit_example")
    mapped = set(runner_calls)
    pending = groups.copy()
    while pending:
        reached = {label for label in pending if syms[label][0] in mapped}
        if not reached:
            break
        for label in reached:
            mapped.update(branches(label))
        pending -= reached
    need(all(syms[name][0] in mapped for name in bodies), "C caller to HIA boundary")
    memory_calls = [name for name in ("memcpy","memset","memcmp") if syms[name][0] in mapped]
    need(len(memory_calls)==3,"caller memory operations")
    direct = {name:main_calls.count(syms[name][0]) for name in
              ("kit_example","write","mmap","sigaction")}
    need(all(direct.values()), ("bionic entry points",direct))
    # The caller may outline test groups. Count static call sites into all
    # expected functions using the complete linked .text, independent of names
    # chosen by the host compiler for local C functions.
    hits = {syms[name][0]:0 for name in bodies}
    for pc in range(0,len(raw),4):
        op, = struct.unpack_from("<I",raw,pc)
        if op>>26==0b100101:
            dst = pc+4*(((op&0x3ffffff)^0x2000000)-0x2000000)
            if dst in hits:
                hits[dst] += 1
    need(len(hits)==len(bodies) and all(hits.values()), "expected BL to each HIA body")
    return positions, dict(machine="AArch64", elf_type="ET_EXEC", static=True, interpreter=None,
                           abi_note=dict(api=24, ndk=ndk), executable_entry=True, relro=True,
                           writable_executable_loads=0, executable_stack=False,
                           segment_alignments=[s[-1] for s in loads],
                           sdk_c_symbols=sorted(needed-set(bodies)), main_direct_calls=direct,
                           startup_main_pointer=True, startup_bl_libc_init=True,
                           kit_memory_calls=memory_calls,
                           unchanged_bodies=len(bodies), bl_destinations=len(hits),
                           kit_direct_hia_destinations=len(set(runner_calls)&set(hits)),
                           kit_direct_or_outlined_destinations=len(mapped&set(hits)),
                           body_set_sha256=sha(b"".join(bodies[k] for k in sorted(bodies))))
