"""Use the compact writer with guarded common-field patterns and the original fallback."""


SOURCE = "c59785494b63f204fc999bc4cf279d09bc8318e3302517dd7d71dbeaaf810ce6"
SINGLE = "0e1509fe58500713522f3d9278b441a672f961ddcc94fbf8fb9a7274a06bc8d0"


def number(data):
    return int.from_bytes(data, "little")


def optimized(quick, author):
    original = quick["fast_path"](author)
    head = original.index("    pos = token(s,pos+16)")
    start = original.index("    p1 = pos+3")
    general = original.index("    pos = token(s,pos+8)", start)
    write = original.index("    dest = load_word")
    check = """    pos = token(s,pos+16)
    if pos == 0 or pos+29 > length(s):
        return 0
    if load_word(s,pos) != 4189022137156379180:
        return 0
    if load_word(s,pos+8) == U64_TYPE:
        pos = pos+13
    else:
        pos = token(s,pos+8)
        if pos == 0 or pos+16 > length(s):
            return 0
    if load_word(s,pos) != 4189034226024996221:
        return 0
""".replace("U64_TYPE", str(number(b'"u64"}],')))
    result = original[:head].replace("if pos+8 >", "if pos+16 >", 1)
    result = result.replace("    if pos+16 > length(s):\n        return 0\n    if (load_word(s,pos+8))",
                            "    if (load_word(s,pos+8))")
    result += check + original[start:general]
    old = original[general:write]
    old = old.replace("    if pos+8 > length(s):\n        return 0\n    if (load_word(s,pos+0)) != 2482453664105570860:",
                      "    if pos+10 > length(s):\n        return 0\n    if (load_word(s,pos+0)) != 2482453664105570860:")
    old = old.replace("    if pos+16 > length(s):\n        return 0\n    if (load_word(s,pos+8) & 255) != 58:",
                      "    if byte(s,pos+8) != 58:")
    # Any mismatch goes back to the original instruction parser.
    tail = b'"args":[],"attrs":{"value":'
    result += f"""    p2 = pos+16
    if load_word(s,pos+8) == {number(b'"const",')}:
        if pos+43 >= length(s):
            return 0
"""
    for offset in (0, 8, 16, 19):
        result += f"        if load_word(s,pos+{offset + 16}) != {number(tail[offset:offset+8])}:\n            return 0\n"
    result += f"""        if pos+46 > length(s):
            return 0
        v = load_word(s,pos+38) >> 40
        if v >= {number(bytes([48,125,125]))} and v <= {number(bytes([57,125,125]))}:
            pos = pos+45
        else:
            pos = primitive(s,pos+43)
            if pos == 0 or pos+1 >= length(s):
                return 0
            if byte(s,pos) != 125 or byte(s,pos+1) != 125:
                return 0
            pos = pos+1
    else:
"""
    result += "".join("    " + line for line in old.splitlines(keepends=True))
    # The comma immediately before op is part of the validated slice.
    result += """    dest = load_word(w,910024)+at-load_word(w,910032)
    transfer(o,s,dest,p2-1,pos-p2+1)
    store(o,dest,123)
    cur = dest+1+pos-p2
    transfer(o,s,cur,p1-1,p2-p1)
    cur = cur+p2-p1
    store(o,cur,44)
    transfer(o,s,cur+1,p0,p1-p0-1)
    cur = cur+p1-p0
    if cur-dest != pos-at:
        return 0
    store(o,cur,125)
    store(o,cur+1,44)
    return pos+1

"""
    return result
