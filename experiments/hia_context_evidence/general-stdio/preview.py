"""Version-bound read-only MCP access to the multi-function v5 sidecar tool."""
from hashlib import sha256
import os
from pathlib import Path
import sys
from types import ModuleType

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
PREVIEW = "917e41f773089e14ee3b4a7a9b4a373fcca207fe8ec11e081630c77a1f540992"
target = BASE / "agent-stdio" / "preview.py"
raw = target.read_bytes()
if target.resolve(strict=True) != target or sha256(raw).hexdigest() != PREVIEW:
    raise SystemExit("unexpected transport")
p = ModuleType("frozen_transport")
p.__file__ = str(target)
exec(compile(raw, str(target), "exec"), vars(p))
p.HERE = HERE
p.HEAD = "1f4cca1f35bd5ee2b93d5c3d8b9e92b676192636"
p.TREE = "d575e448f791cbcc9763efabc61051bbc4a50575"
p.INVENTORY = "a3bf4a400aa24c16c18a28a8d0a6bc3b28d27b84a433bc065cdf0754c38e81de"
p.PREFIX = "hia_v5_"
p.DEADLINE = 100
p.DESCRIPTIONS = {
    "profile": "Discover v5 x86-64 Linux plan capabilities and a multi-function example.",
    "template": "Bind all functions, effects, blocks and placements to the exact inline HIA and canonical v1. Optional borrowed entry requires an extent.",
    "choices": "Check all single-location edits against whole-plan lifetime and register constraints. Does not check byte limits.",
    "check": "Emit and re-emit the complete ELF in memory. Return identities, frame sizes and optional source location, without running it.",
}


def setup(root):
    global service
    if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and __debug__):
        raise ValueError("use -I -S -B")
    if any(k.startswith(("HEPTA_", "HIA_")) and v for k,v in os.environ.items()):
        raise ValueError("ambient selector")
    if not root.is_absolute() or root.resolve(strict=True) != root or root in HERE.parents or root == HERE:
        raise ValueError("external absolute checkout required")
    os.environ.clear()
    os.environ.update(p.ENV)
    sys.pycache_prefix = os.devnull
    p.a = p.trusted_module(p.SIBLING / "agent_contract.py", p.CONTRACT)
    p.a.HEAD, p.a.TREE, p.a.INVENTORY = p.HEAD, p.TREE, p.INVENTORY
    p.a.SCHEMA = "hepta.hia.machine-preview.v1"
    helper = p.trusted_module(root / "tools/hia_core_source_identity.py", p.a.IDENTITY)

    def verify():
        info = helper._source_state()
        p.a.need((info["head"], info["tree"], info["status"]) == (p.HEAD, p.TREE, "")
                 and len(info["files"]) == 4611 and p.a.digest(p.a.wire(info["files"])) == p.INVENTORY,
                 "E_CHECKOUT", "checkout")

    verify()
    sys.path.insert(0, str(root))
    from tools import hia_plan_text as service
    p.trusted_bytes(root / "tools/hia_plan_text.py", "88e825e0a706ed12232f659ce66e6f4a29ff1c4e4f615daea8721b4f858b790e")
    return verify


def inputs(action):
    source = dict(type="string", minLength=1, maxLength=32768)
    sidecar = dict(type="string", minLength=1, maxLength=131072)
    name = dict(type="string", pattern=r"^[a-zA-Z_][a-zA-Z_0-9]{0,127}$")
    spec = {"profile": p.obj({}),
            "template": p.obj(dict(source=source, borrowed=p.obj(dict(function=name,
                extent=dict(type="string", pattern=r"^[1-9][0-9]{0,6}$")))), ["source"]),
            "choices": p.obj(dict(source=source, sidecar=sidecar, function=name, value=name)),
            "check": p.obj(dict(source=source, sidecar=sidecar,
                                core_path=dict(type="string", pattern=r"^/functions/[0-9]+/blocks/[0-9]+/ops/[0-9]+$", maxLength=128)),
                           ["source", "sidecar"])}
    return spec[action]


def answer(args):
    action = args.pop("action")
    p.a.need(action in p.DESCRIPTIONS and p.valid(args, inputs(action)), "E_ARGUMENTS")
    if action == "profile":
        demo = p.trusted_bytes(HERE / "branches.hepta", "f776a8b275852299362cbdd4dc99e120f228fbd86ff1cc7cc135d8a1108d8652")
        return dict(**service.profile(), max_inline_source_bytes=32768, max_inline_plan_bytes=131072,
                    frame_limit_bytes=p.a.REQUEST_LIMIT, entry_extent_encoding="decimal string",
                    next_call=dict(name=p.PREFIX + "template", arguments=dict(source=demo.decode())))
    src = args["source"].encode()
    p.a.need(len(src) <= 32768, "E_SOURCE_SIZE")
    if action == "template":
        b = args.get("borrowed")
        exports = ((b["function"],int(b["extent"])),) if b else ()
        data = service.template(src, borrowed=exports)
        p.a.need(len(data) <= 131072, "E_PLAN_SIZE")
        return dict(sidecar=data.decode("ascii"), sidecar_sha256=sha256(data).hexdigest())
    data = args["sidecar"].encode()
    p.a.need(len(data) <= 131072, "E_PLAN_SIZE")
    if action == "choices":
        return service.placements(src, data, args["function"], args["value"])
    raw, meta = service.build(src, data)
    mapping = meta["mapping"]
    result = {k: mapping[k] for k in (
        "source_sha256", "canonical_source_sha256", "core_sha256", "object_sha256",
        "machine_plan_sha256", "object_bytes", "machine_text_bytes", "machine_text_sha256",
        "node_count", "all_machine_bytes_mapped", "backend_refinement_proved", "target", "profile")}
    p.a.need(sha256(raw).hexdigest() == result["object_sha256"], "E_OBJECT")
    result.update({k:meta[k] for k in ("sidecar_sha256", "limits", "canonical_object_bytes_equal",
                                      "borrowed_exports", "caller_owns_allocation_validity")})
    result["frames"] = {k:v["planned_frame_bytes"] for k,v in meta["frames"].items()}
    if "core_path" in args:
        found = [r for r in mapping["nodes"] if r["path"] == args["core_path"]]
        p.a.need(len(found) == 1 and found[0]["status"] == "mapped", "E_UNMAPPED", "source-map")
        result["node"] = found[0]
    return result


def worker(root):
    raw = sys.stdin.buffer.read(262145)
    try:
        verify = setup(root)
        request = p.a.parse_request(raw)
        sys.stdout.buffer.write(b"!")
        sys.stdout.buffer.flush()
        scanning = [False]
        sys.addaudithook(lambda event, args: None if scanning[0] else p.audit(event, args))
        try:
            out = p.a.envelope(True, result=answer(request))
        except p.a.Refused as exc:
            out = p.a.envelope(False, diagnostic=exc.record)
        except service.Rejected as exc:
            out = p.a.envelope(False, diagnostic=dict(phase="plan", **exc.details))
        except service.MachinePlanRejected as exc:
            out = p.a.envelope(False, diagnostic=dict(code="E_HIA_MACHINE_PLAN", phase="placement",
                               message=str(exc), query="hia_v5_choices"))
        except ValueError as exc:
            out = p.a.envelope(False, diagnostic=dict(code=getattr(exc, "code", "E_PROGRAM"),
                               phase="program", line=getattr(exc, "line", None), message=str(exc)[:480]))
        except Exception:
            out = p.refuse("E_CHECK_FAILED", "validation")
        scanning[0] = True
        verify()
        if len(p.a.wire(out)) > p.RESULT_LIMIT:
            out = p.refuse("E_RESPONSE_SIZE","response")
        sys.stdout.buffer.write(p.a.wire(out))
        sys.stdout.buffer.flush()
        return 0
    except Exception:
        return 2


class Server(p.Server):
    def send(self, **data):
        result = data.get("result", {})
        if "serverInfo" in result:
            result["serverInfo"] = {"name":"hia-v5-plan-review","version":"1.0.0"}
            result["instructions"] = "Start with hia_v5_profile. Inline text only. Two concurrent calls. No deployment."
        super().send(**data)


p.Server, p.inputs, p.worker, p.setup = Server, inputs, worker, setup
if __name__ == "__main__":
    raise SystemExit(p.main())
