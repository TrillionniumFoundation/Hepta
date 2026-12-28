"""Exercise each device-linked scalar ELF against all original integer cases."""
from struct import pack, unpack_from

from hepta.hia_android_arm64_scalar import emit_android_arm64_scalar_object
from hepta.hia_arm64_scalar_lowering_native import scalar_lowering_packet
from hepta.hia_program import verify_program
from hepta.hia_program_runtime import execute_program
from packet import need, pin
from scalar import complete, encode
from device import Case


def objects(q, batch, images):
    work, inputs, refs = q.fixtures(), [], {}
    need(len(work) == 11 and sum(len(f["cases"]) for f in work) == 868, "frozen cases")
    for f in work:
        name = f["name"]
        source = q.canonical(f["document"])
        verified = verify_program(source)
        for case in f["cases"]:
            result = execute_program(verified, name, case["arguments"], max_steps=128)
            need(result["status"] == "returned" and result["values"] == [case["expected"]], "Core reference")
        fn, = verified.as_dict()["functions"]
        inputs.append(Case(name, source, scalar_lowering_packet(fn, fn["blocks"][0])))
        refs[name] = emit_android_arm64_scalar_object(verified)
    payloads = batch(images["arm64_scalar_packet"], inputs+
                     [Case("invalid-json", b"{", rc=0xffffffff), Case("invalid-shape", b"{}", rc=0xfffffffb)])
    lowering = [complete(k, payloads[k], 2480, pack("<2Q", len(im.text_bytes), im.frame_bytes)+im.text_bytes)
                for k, im in refs.items()]
    lowering.append(complete("bad-lowering", bytes(192), 2480, b"", True))
    texts = batch(images["arm64_scalar_lowering"], lowering)
    target = "hia_portable_u8_subtracted"
    other = encode(batch, images["arm64_encoding"], refs[target].text_bytes)
    requests = []
    for k, im in refs.items():
        raw = texts[k]
        code = raw[16:16+unpack_from("<Q", raw)[0]]
        need(code == im.text_bytes, "machine text "+k)
        if k == target:
            need(code == other, "both HIA scalar instruction paths")
            code = other
        req = pack("<8s7Q", b"HIAA64O1", 1, len(k), len(code), 0, 0, 0, 0)+k.encode()+code
        requests.append(complete(k, req, 4104, pack("<Q", len(im.object_bytes))+im.object_bytes))
    packets = batch(images["arm64_object_container"], requests+
                    [complete("bad-container", bytes(64), 4104, b"", True)])
    result = {}
    for name, im in refs.items():
        raw = packets[name]
        obj = raw[8:8+unpack_from("<Q", raw)[0]]
        need(obj == im.object_bytes and q.elf_function(obj, name, len(im.text_bytes)) == im.text_bytes,
             "validated ELF64 "+name)
        result[name] = obj
    return result


def exercise(q, batch, executables, observations):
    rows = {}
    for f in q.fixtures():
        name = f["name"]
        cases = []
        for i, sample in enumerate(f["cases"]):
            argv = sample["arguments"]
            payload = pack("<6Q", *argv, *([0]*(6-len(argv))))
            expected = pack("<Q", sample["expected"])
            cases.append(Case(str(i), payload, expected, cap=8, area=8))
        values = []
        for start in range(0, len(cases), 128):
            block = cases[start:start+128]
            got = batch(executables[name], block)
            values.extend(got[c.name] for c in block)
            # Preserve the measured stream digests and the complete ordered
            # return-vector digest instead of repeating 868 small records.
            run = observations["runs"][-1]
            details = run.pop("rows")
            run["scalar_cases"] = len(details)
            run["first_index"] = start
            run["scalar_ns"] = sum(r["elapsed_ns"] for r in details)
            run["results_sha256"] = pin(b"".join(got[c.name] for c in block))
        rows[name] = dict(cases=len(cases), domain=f["domain"], expected_sha256=pin(q.canonical(f["cases"])),
                          observed_sha256=pin(b"".join(values)))
    return rows
