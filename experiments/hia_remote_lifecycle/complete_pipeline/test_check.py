"""Mutate in-memory views, never write to the retained MCP directories."""
import json
from pathlib import Path
import sys
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import check as c


def run(first,second,runtime):
    good = c.audit(first,second,runtime)
    real = c.tools
    controls = [
        (first,"prepared-context.json"),
        (first,"report.json"),
        (first,"calls.jsonl"),
        (second,"report.json"),
        (second,"worker-hia_emit/request.stdin.bin"),
        (second,"worker-hia_candidate/owner-record.json"),
        (second,"worker-hia_verify/process-request.json"),
        (second,"worker-hia_verify/terminal-after-restart.json"),
        (second,"worker-hia_emit/terminal-observation.json"),
        (second,"object-consumer/delivered-core.o"),
        (second,"object-consumer/delivered-workspace.receipt.json"),
        (second,"object-consumer/probe_zero.elf"),
        (second,"object-consumer/probe_five.link-input"),
        (second,"object-consumer/probe_eight.execute.json"),
        (second,"object-consumer/probe_zero.execute.stdout"),
        (second,"object-consumer/probe_zero.binding.json")]
    for base,name in controls:
        called = []
        def overlay(root,key):
            mod = real(root,key)
            if key == "prepared_context":
                read = mod.read_original
                def replaced(p,**kw):
                    data = read(p,**kw)
                    if p == base/name:
                        called.append(True)
                        if not data:
                            return b"x"
                        i = len(data)//2
                        return data[:i]+bytes([data[i]^1])+data[i+1:]
                    return data
                mod.read_original = replaced
            return mod
        with patch.object(c,"tools",overlay):
            try:
                c.audit(first,second,runtime)
            except (RuntimeError,ValueError,KeyError,TypeError,IndexError):
                if not called:
                    raise
            else:
                raise AssertionError("unexpected acceptance "+name)
    if c.audit(first,second,runtime) != good:
        raise AssertionError("originals changed")
    print(json.dumps(dict(rejections=len(controls),originals_rechecked=True)))


if __name__ == "__main__":
    run(*map(Path,sys.argv[1:]))
