"""Inspect the exact AArch64 ELF relocatables and linked Android image."""
import struct


def need(val, why):
    if not val:
        raise ValueError(why)


def parse(data, names, *, shared=False):
    def fields(fmt, pos):
        return struct.unpack_from("<"+fmt, data, pos)
    def string(table, key):
        need(key < len(table), "string index")
        return table[key:table.index(0, key)].decode("ascii")
    need(data[:7] == b"\x7fELF\x02\x01\x01" and fields("HH", 16) ==
         (3 if shared else 1, 183), "ELF kind or CPU")
    phoff, shoff = fields("QQ", 32)
    psize, pcnt, ssize, scnt, strid = fields("5H", 54)
    need(ssize == 64 and shoff+scnt*ssize <= len(data), "ELF section inventory")
    rows = [fields("IIQQQQIIQQ", shoff+i*64) for i in range(scnt)]

    def section(row):
        start, n = row[4:6]
        need(start+n <= len(data), "file extent")
        return data[start:start+n]

    labels = section(rows[strid])
    sections = {string(labels, r[0]): i for i,r in enumerate(rows)}
    tid = sections[".text"]
    text = section(rows[tid])
    need(rows[tid][2] & 7 == 6, "text section flags")
    sym = rows[sections[".dynsym" if shared else ".symtab"]]
    need(sym[9] == 24 and sym[5]%24 == 0, "symbol record size")
    strings = section(rows[sym[6]])
    bodies, locations = {}, {}
    for i in range(sym[5]//24):
        key, kind, visibility, section_id, addr, n = fields("IBBHQQ", sym[4]+24*i)
        if kind != 18 or section_id != tid:
            continue
        label = string(strings, key)
        if label not in names:
            continue
        begin = addr-rows[tid][3]
        need(visibility == 0 and label not in bodies and n and 0 <= begin < begin+n <= len(text),
             "function extent or binding")
        bodies[label] = text[begin:begin+n]
        locations[label] = rows[tid][4]+begin
    need(set(names) == set(bodies), "required global definitions")
    if not shared:
        need(not any(row[1] in (4,9) and row[5] for row in rows), "relocations in HIA object")
        return bodies, locations, {}

    need(psize == 56 and phoff+pcnt*psize <= len(data), "program headers")
    alignment = []
    stack_guarded = False
    relro = False
    for i in range(pcnt):
        kind, flags, off, addr, _, _, _, align = fields("II6Q", phoff+i*56)
        if kind == 1:
            need(align >= 16384 and (off-addr)%align == 0, "load segment alignment")
            need(flags & 3 != 3, "writable executable segment")
            alignment.append(align)
        if kind == 0x6474e551:
            need(not flags & 1, "executable stack")
            stack_guarded = True
        if kind == 0x6474e552:
            relro = True
    need(bool(alignment) and stack_guarded and relro, "loadable segments, GNU stack and RELRO")
    dyn = rows[sections[".dynamic"]]
    tags = [fields("QQ", dyn[4]+16*i) for i in range(dyn[5]//16)]
    need(any(t == 24 or (t == 30 and v & 8) or (t == 0x6ffffffb and v & 1) for t,v in tags),
         "expected immediate binding")
    needed = [string(strings,value) for tag,value in tags if tag==1]
    soname, = [string(strings,value) for tag,value in tags if tag==14]
    need("libc.so" in needed and soname=="libhia_example.so", "Android runtime and SONAME")
    need(not any(t == 22 or (t == 30 and v & 4) for t,v in tags), "text relocation tag")
    note = rows[sections[".note.android.ident"]]
    ns, ds, typ = fields("III",note[4])
    need(typ==1 and section(note)[12:12+ns]==b"Android\0" and ds>=4, "Android ABI note")
    api_offset = note[4]+12+((ns+3)&~3)
    api, = fields("I",api_offset)
    need(api==24, "wrong Android API level")
    ndk_strings = {}
    if ds >= 132 and api_offset+132 <= note[4]+note[5]:
        for i, label in enumerate(("ndk_version", "ndk_build")):
            off = api_offset+4+64*i
            ndk_strings[label] = data[off:off+64].split(b"\0",1)[0].decode("ascii")
    locations["__api"] = api_offset
    return bodies, locations, dict(api=api, soname=soname, needed=needed,
                                   load_alignments=alignment, writable_executable_loads=0,
                                   text_relocations=False, non_executable_stack=True,
                                   relro=True, immediate_binding=True, android_note=ndk_strings)


def verify_link(image, expected):
    bodies, locations, details = parse(image, [*expected,"kit_example"], shared=True)
    for name, raw in expected.items():
        need(bodies[name]==raw, "linked bytes changed for "+name)
    return locations, details
