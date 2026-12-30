"""Read operands, branches and call sites in the fixed Linux x86-64 dispatch ELF."""
from hashlib import sha256
from pathlib import Path
import runpy
import struct
import sys

IMAGE = "157b4221e22b411d0df81b7f4ab3eddfadf8fad10c9379257bdabfd001b5493e"
CHECK = "6ad339897a7bf3b40ff46182ca8df66aeec894ff244bc82e51d1aa2f763444f5"

# File offset, opcode plus addressing prefix, operand width in bytes.
VALUES = {
    "arena": (0x14b, "be", 4),
    "readRequest": (0x186, "ba", 4),
    "inputLimit": (0x1ac, "4981fd", 4),
    "tagOld": (0x1be, "48b8", 8),
    "tagNew": (0x1d2, "48b8", 8),
    "smallLimit": (0x1e6, "4981fd", 4),
    "modeBytes": (0x1f3, "4983fd", 1),
    "fpTag": (0x200, "41813c24", 4),
    "wideTag": (0x20e, "41813c24", 4),
    "fpSkip": (0x4d3, "4983c7", 1),
    "fpSubtract": (0x4d7, "4983ed", 1),
    "fpAt": (0x4e1, "498d9424", 4),
    "fpSize": (0x4e9, "b9", 4),
    "fpScratch": (0x4ee, "4d8d8424", 4),
    "fpWork": (0x4f6, "41b9", 4),
    "fpMax": (0x50a, "3d", 4),
    "fpRead": (0x520, "4d8dbc24", 4),
    "wideSkip": (0x52d, "4983c7", 1),
    "wideSubtract": (0x531, "4983ed", 1),
    "jsonAt": (0x53b, "498d9424", 4),
    "jsonSize": (0x543, "b9", 4),
    "jsonScratch": (0x548, "4d8d8424", 4),
    "jsonWork": (0x550, "41b9", 4),
    "jsonMax": (0x564, "3d", 4),
    "jsonRead": (0x57a, "4d8dbc24", 4),
    "wideAt": (0x588, "498d9424", 4),
    "wideSize": (0x590, "b9", 4),
    "wideScratch": (0x595, "4d8d8424", 4),
    "wideWork": (0x59d, "41b9", 4),
    "wideMax": (0x5b1, "3d", 4),
    "wideRead": (0x5c7, "4d8dbc24", 4),
    "objMin": (0x7c7, "4983fe", 1),
    "first": (0x80a, "498d5c24", 1),
    "linkAt": (0x813, "498dbc24", 4),
    "oldCount": (0x827, "b8", 4),
    "newCount": (0x82c, "b9", 4),
    "cmpNew": (0x831, "41807c2407", 1),
    "nameLen": (0x83c, "b8", 4),
    "stateAt": (0x856, "498d8c24", 4),
    "initialBytes": (0x85e, "b8", 4),
    "packHeader": (0x86c, "41bd", 4),
    "fieldBytes": (0x87d, "4883f8", 1),
    "cursorDelta": (0x88a, "4883c3", 1),
    "remainingDelta": (0x88e, "4883e8", 1),
    "sourceMax": (0x89b, "4981fd", 4),
    "normalizedAt": (0x8bd, "498d9424", 4),
    "normalSize": (0x8c5, "b9", 4),
    "normalTemp": (0x8ca, "4d8d8424", 4),
    "normalWork": (0x8d2, "41b9", 4),
    "normalMax": (0x8e6, "3d", 4),
    "normalRead": (0x8fc, "4d8dbc24", 4),
    "machineAt": (0x90a, "498d9424", 4),
    "machineSkip": (0x912, "4883c2", 1),
    "machineSize": (0x916, "b9", 4),
    "emitTemp": (0x91b, "4d8d8424", 4),
    "emitWork": (0x923, "41b9", 4),
    "machineMax": (0x937, "3d", 4),
    "packSkip": (0x94a, "448d68", 1),
    "packRead": (0x94e, "4d8dbc24", 4),
    "countAt": (0x956, "498d8c24", 4),
    "cmpOld": (0x966, "41807c2407", 1),
    "packNew": (0x972, "48b8", 8),
    "objectAt": (0x985, "498d9424", 4),
    "objectSize": (0x98d, "b9", 4),
    "packTemp": (0x992, "4d8d8424", 4),
    "packWork": (0x99a, "41b9", 4),
    "packOld": (0x9aa, "48b8", 8),
    "oldObjectAt": (0x9bd, "498d9424", 4),
    "oldObjectSize": (0x9c5, "b9", 4),
    "oldPackTemp": (0x9ca, "4d8d8424", 4),
    "oldPackWork": (0x9d2, "41b9", 4),
    "objectMax": (0x9e6, "3d", 4),
    "stateRead": (0x9fb, "498d9424", 4),
    "objectHeader": (0xa06, "488d7c01", 1),
    "capacity": (0xa0b, "4881ff", 4),
    "linkWrite": (0xa1b, "498dbc24", 4),
    "objectRead": (0xa2b, "498db424", 4),
    "stopAt": (0xa3a, "498b8c24", 4),
    "linkRead": (0xa58, "4d8dbc24", 4),
    "imageAt": (0xa66, "498d9424", 4),
    "imageSize": (0xa6e, "b9", 4),
    "linkTemp": (0xa73, "4d8d8424", 4),
    "linkWork": (0xa7b, "41b9", 4),
    "imageMax": (0xa8f, "3d", 4),
    "imageMin": (0xa9a, "3d", 4),
    "imageRead": (0xaa5, "4d8dbc24", 4),
}

# File offset, opcode and target offset. Includes the final write loop.
BRANCHES = {
    0x10f: ("0f85", 0xb29),  # jne
    0x12e: ("0f85", 0xb1f),  # jne
    0x143: ("0f85", 0xb1f),  # jne
    0x172: ("0f83", 0xb1f),  # jae
    0x194: ("0f84", 0x17e),  # je
    0x19d: ("0f88", 0xb1f),  # js
    0x1a3: ("0f84", 0x1be),  # je
    0x1b3: ("0f87", 0xb15),  # ja
    0x1b9: ("e9", 0x17e),  # jmp
    0x1cc: ("0f84", 0x80a),  # je
    0x1e0: ("0f84", 0x80a),  # je
    0x1ed: ("0f87", 0xb15),  # ja
    0x1f7: ("0f86", 0xb0b),  # jbe
    0x208: ("0f84", 0x4d3),  # je
    0x216: ("0f84", 0x52d),  # je
    0x504: ("0f84", 0xb15),  # je
    0x50f: ("0f87", 0xb0b),  # ja
    0x517: ("0f84", 0xb0b),  # je
    0x528: ("e9", 0x7c4),  # jmp
    0x55e: ("0f84", 0xb15),  # je
    0x569: ("0f87", 0xb0b),  # ja
    0x571: ("0f84", 0xb0b),  # je
    0x5ab: ("0f84", 0xb15),  # je
    0x5b6: ("0f87", 0xb0b),  # ja
    0x5be: ("0f84", 0xb0b),  # je
    0x5cf: ("e9", 0x7c4),  # jmp
    0x7cb: ("0f82", 0xb0b),  # jb
    0x7d8: ("0f85", 0xb0b),  # jne
    0x7e6: ("0f85", 0xb0b),  # jne
    0x7f1: ("0f85", 0xb0b),  # jne
    0x7ff: ("0f85", 0xb0b),  # jne
    0x805: ("e9", 0xacb),  # jmp
    0x872: ("e9", 0x94e),  # jmp
    0x881: ("0f82", 0xb0b),  # jb
    0x895: ("0f82", 0xb0b),  # jb
    0x8a2: ("0f87", 0xb15),  # ja
    0x8ab: ("0f84", 0xb0b),  # je
    0x8e0: ("0f84", 0xb15),  # je
    0x8eb: ("0f87", 0xb0b),  # ja
    0x8f3: ("0f84", 0xb0b),  # je
    0x931: ("0f84", 0xb15),  # je
    0x93c: ("0f87", 0xb0b),  # ja
    0x944: ("0f84", 0xb0b),  # je
    0x96c: ("0f84", 0x9aa),  # je
    0x9a5: ("e9", 0x9dd),  # jmp
    0x9e0: ("0f84", 0xb15),  # je
    0x9eb: ("0f87", 0xb0b),  # ja
    0x9f3: ("0f84", 0xb0b),  # je
    0xa12: ("0f87", 0xb15),  # ja
    0xa46: ("0f82", 0x877),  # jb
    0xa4f: ("0f85", 0xb0b),  # jne
    0xa89: ("0f84", 0xb15),  # je
    0xa94: ("0f87", 0xb0b),  # ja
    0xa9f: ("0f82", 0xb0b),  # jb
    0xab4: ("0f85", 0xb0b),  # jne
    0xac2: ("0f85", 0xb0b),  # jne
    0xace: ("0f84", 0xb04),  # je
    0xaea: ("0f84", 0xacb),  # je
    0xaf3: ("0f8e", 0xb1f),  # jle
    0xaff: ("e9", 0xacb),  # jmp
    0xb06: ("e9", 0xb2e),  # jmp
    0xb10: ("e9", 0xb2e),  # jmp
    0xb1a: ("e9", 0xb2e),  # jmp
    0xb24: ("e9", 0xb2e),  # jmp
}

# Instructions used in the abstract transitions. All other bytes are also
# version-pinned, without a semantic assertion about the rest of the program.
SITES = {
    0x182: "4b8d342c",  # lea rsi,[r12+r13*1]
    0x18b: "4c29ea",  # sub rdx,r13
    0x1a9: "4901c5",  # add r13,rax
    0x1c8: "49390424",  # cmp QWORD PTR [r12],rax
    0x1dc: "49390424",  # cmp QWORD PTR [r12],rax
    0x1fd: "4d89e7",  # mov r15,r12
    0x4db: "4c89ff",  # mov rdi,r15
    0x4de: "4c89ee",  # mov rsi,r13
    0x515: "85c0",  # test eax,eax
    0x51d: "4189c5",  # mov r13d,eax
    0x535: "4c89ff",  # mov rdi,r15
    0x538: "4c89ee",  # mov rsi,r13
    0x56f: "85c0",  # test eax,eax
    0x577: "4189c5",  # mov r13d,eax
    0x582: "4c89ff",  # mov rdi,r15
    0x585: "4c89ee",  # mov rsi,r13
    0x5bc: "85c0",  # test eax,eax
    0x5c4: "4189c5",  # mov r13d,eax
    0x7c4: "4d89ee",  # mov r14,r13
    0x7d1: "41813f7f454c46",  # cmp DWORD PTR [r15],0x464c457f
    0x7de: "41817f0402010100",  # cmp DWORD PTR [r15+0x4],0x10102
    0x7ec: "49837f0800",  # cmp QWORD PTR [r15+0x8],0x0
    0x7f7: "41817f1001003e00",  # cmp DWORD PTR [r15+0x10],0x3e0001
    0x80f: "4f8d342c",  # lea r14,[r12+r13*1]
    0x837: "0f44c1",  # cmove eax,ecx
    0x83a: "48ab",  # stos QWORD PTR [rdi],rax
    0x863: "488901",  # mov QWORD PTR [rcx],rax
    0x866: "31c0",  # xor eax,eax
    0x868: "48894108",  # mov QWORD PTR [rcx+0x8],rax
    0x877: "4c89f0",  # mov rax,r14
    0x87a: "4829d8",  # sub rax,rbx
    0x887: "4c8b2b",  # mov r13,QWORD PTR [rbx]
    0x892: "4c39e8",  # cmp rax,r13
    0x8a8: "4d85ed",  # test r13,r13
    0x8b1: "4989df",  # mov r15,rbx
    0x8b4: "4c01eb",  # add rbx,r13
    0x8f1: "85c0",  # test eax,eax
    0x8f9: "4189c5",  # mov r13d,eax
    0x942: "85c0",  # test eax,eax
    0x95e: "488b4108",  # mov rax,QWORD PTR [rcx+0x8]
    0x962: "49894708",  # mov QWORD PTR [r15+0x8],rax
    0x97c: "498907",  # mov QWORD PTR [r15],rax
    0x9b4: "498907",  # mov QWORD PTR [r15],rax
    0x9f1: "85c0",  # test eax,eax
    0x9f9: "89c0",  # mov eax,eax
    0xa03: "488b0a",  # mov rcx,QWORD PTR [rdx]
    0xa18: "48893a",  # mov QWORD PTR [rdx],rdi
    0xa23: "4801cf",  # add rdi,rcx
    0xa26: "48ab",  # stos QWORD PTR [rdi],rax
    0xa28: "4889c1",  # mov rcx,rax
    0xa33: "fc",  # cld
    0xa34: "f3a4",  # rep movs BYTE PTR [rdi],BYTE PTR [rsi]
    0xa36: "48ff4208",  # inc QWORD PTR [rdx+0x8]
    0xa42: "48394a08",  # cmp QWORD PTR [rdx+0x8],rcx
    0xa4c: "4c39f3",  # cmp rbx,r14
    0xa55: "4c8b2a",  # mov r13,QWORD PTR [rdx]
    0xac8: "4189c6",  # mov r14d,eax
    0xacb: "4d85f6",  # test r14,r14
    0xade: "4c89fe",  # mov rsi,r15
    0xae1: "4c89f2",  # mov rdx,r14
    0xae4: "0f05",  # syscall
    0xaf0: "4885c0",  # test rax,rax
    0xaf9: "4901c7",  # add r15,rax
    0xafc: "4929c6",  # sub r14,rax
    0xb04: "31c0",  # xor eax,eax
    0xb0b: "b802000000",  # mov eax,0x2
    0xb15: "b803000000",  # mov eax,0x3
    0xb1f: "b804000000",  # mov eax,0x4
}


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def read(image):
    def exact(offset, hex_bytes):
        bs = bytes.fromhex(hex_bytes)
        end = offset + len(bs)
        require(image[offset:end] == bs, hex(offset))
        return end

    out = {}
    for name, (offset, prefix, width) in VALUES.items():
        i = exact(offset, prefix)
        out[name] = int.from_bytes(image[i:i+width], "little")
    for offset, (prefix, dest) in BRANCHES.items():
        i = exact(offset, prefix)
        require(i + 4 + struct.unpack_from("<i", image, i)[0] == dest, hex(offset))
    for offset, instruction in SITES.items():
        exact(offset, instruction)
    return out


def extract_calls(build, image, report):
    obj = (build / "objects/entry.o").read_bytes()
    sections = struct.unpack_from("<Q", obj, 40)[0]
    at, length = struct.unpack_from("<QQ", obj, sections + 2*64 + 24)
    addresses = {r["module"]: r["offset"] for r in report["intervals"]}
    fixes = struct.iter_unpack("<QQq", obj[at:at+length])
    calls = []
    for (loc, _, _), name in zip(fixes, report["calls"], strict=True):
        field = 256 + loc
        require(image[field-1] == 0xe8, "not call rel32")
        delta = int.from_bytes(image[field:field+4], "little")
        calls.append((field+4, delta, addresses[name]))
    require(len(calls) == 22, "unexpected number of calls")
    targets = {r[0]-5: name for r, name in zip(calls, report["calls"], strict=True)}
    for off, expected in {0x4fc: "fp64", 0x556: "frontend.flat", 0x5a3: "wide",
                          0x8d8: "normalize.flat", 0x929: "shared.flat", 0x9a0: "pack",
                          0x9d8: "legacy", 0xa81: "linker"}.items():
        require(targets.get(off) == expected, ("call role", off))
    return calls


def mutate(image, offset):
    other = bytearray(image)
    other[offset] ^= 1
    return other


def main(build, dispatch):
    image = (build / "hia-dispatch").read_bytes()
    checker = dispatch / "check.py"
    require(sha256(image).hexdigest() == IMAGE, "image")
    require(sha256(checker.read_bytes()).hexdigest() == CHECK, "layout reader")
    inspect_image = runpy.run_path(str(checker))["inspect_image"]
    report = inspect_image(build, image)
    calls = extract_calls(build, image, report)
    values = read(image)
    sites = ([addr + len(prefix)//2 - 1 for addr, (prefix, _) in BRANCHES.items()]
             + [addr + len(prefix)//2 for addr, (prefix, _) in BRANCHES.items()]
             + list(SITES))
    for addr in sites:
        try:
            read(mutate(image, addr))
        except ValueError:
            continue
        raise ValueError(f"accepted altered branch or site {addr:x}")
    for addr, prefix, _ in VALUES.values():
        require(read(mutate(image, addr + len(prefix)//2)) != values, "missed operand")
    for resume, _, _ in calls:
        try:
            inspect_image(build, mutate(image, resume - 4))
        except ValueError as exc:
            require(str(exc) == "linked interval entry", exc)
            continue
        raise ValueError("missed call target change")

    print("namespace HiaDispatch")
    for k, n in values.items():
        print(f"abbrev {k} : Nat := {n}")
    print(f"abbrev fileBytes : Nat := {len(image)}")
    print("def calls : List (Nat × Nat × Nat) := [")
    print(",\n".join(f"  ({n}, {delta}, {target})" for n, delta, target in calls) + "]")
    print("end HiaDispatch")
    print(f"{len(VALUES)} operands, {len(BRANCHES)} branches, {len(SITES)} sites, "
          f"{len(calls)} calls, {len(report['intervals'])} intervals, "
          f"{len(sites)+len(VALUES)+len(calls)} single-byte controls", file=sys.stderr)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
