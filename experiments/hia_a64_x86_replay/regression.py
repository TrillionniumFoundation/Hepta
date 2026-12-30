"""Compare existing HIA products without ever invoking those products."""

from compiler import checked, digest, need


def verify(ws, elf_text):
    inventory = checked((ws.root / "experiments/hia_wide_direct/native.list").read_bytes(),
                        "f8cf254f984ac241abe9e12f7c1121a51418eccd9416b1f2c7aeb923b28497d0", "native.list")
    ordinary, bounded = [], []
    flat_bytes = object_bytes = 0
    for line in inventory.decode().splitlines():
        name, kind, expected, expected_flat, expected_object = line.split()
        raw = checked((ws.root / f"examples/hia_bootstrap/{name}.hepta").read_bytes(), expected, name)
        if kind == "HBR1":
            ws.run("edge18", raw, refuse=True)
            ws.run("edge18", ws.run("selector", b"F" + raw), refuse=True)
            bounded.append(name)
            continue
        need(kind == "ordinary", "unknown profile")
        flat = checked(ws.run("edge18", raw), expected_flat, name + ".flat")
        obj = checked(ws.run("edge18", ws.run("selector", b"o" + raw)), expected_object, name + ".o")
        need(elf_text(obj, 62) == flat, "ELF text differs for " + name)
        flat_bytes += len(flat)
        object_bytes += len(obj)
        ordinary.append(name)
    need(len(set(ordinary + bounded)) == 62 and len(bounded) == 3, "regression manifest cardinality")
    return {"schema": "hia.a64.x86.regression.v1", "manifest_sha256": digest(inventory),
            "ordinary_flat_and_object_identical": len(ordinary), "flat_bytes": flat_bytes,
            "object_bytes": object_bytes, "HBR1_rejected_raw_and_framed": bounded}
