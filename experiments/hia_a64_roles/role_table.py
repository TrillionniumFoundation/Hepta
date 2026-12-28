"""Recreate the per-role physical qualification table from both pinned schedules."""
import argparse
from pathlib import Path
import sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import verify_roles
import expected_states as actions
from cli_seed import need

S,J,A = actions.SERVICE,actions.BRIDGE,actions.AUDIT
NAMES = {5:"fstat",39:"getpid",72:"fcntl",107:"geteuid",110:"getppid",157:"prctl",
         228:"clock_gettime",257:"openat",319:"memfd_create"}
DETAIL = {
    "agent_response_schema":"Accepted a read reply and rejected an empty object",
    "job_terminal_receipt":"Classified completion, unknown effect, timeout, cancellation and failure",
    "mcp_input_diagnostic":"Accepted read arguments and reported a missing catalog field",
    "sha256_stream":"Initialized, updated twice and finalized 32 matching digest bytes",
    "worker_config_json":"Measured three keys and nesting depth two",
    J+"provider":"Requested JSON decoding at offset 0",
    J+"status":"Requested JSON decoding at offset 50,331,648",
    A+"batch":"Requested processing of a one-byte range",
    A+"index_tree":"Returned a 64-byte page-read plan",
    A+"records":"Reported procedure error 6 in the isolated input state",
    A+"root":"Reported procedure error 11 in the isolated input state",
    S+"admission":"Returned original arguments and refused changed catalog identity",
    S+"audit_transport":"Set the unsuccessful audit flag on an incomplete operation",
    S+"config":"Rendered the synthetic configuration and refused an empty object",
    S+"dispatch":"Routed history unavailability to module 2, phase 19",
    S+"response":"Requested pure operation 1 at offset 100,663,296",
    S+"session":"Returned a complete JSON-RPC ping reply",
    S+"setup":"Selected a seven-byte key in the synthetic configuration",
}


def describe(name):
    if name in DETAIL:
        return DETAIL[name]
    if name.endswith("_json"):
        return "Decoded a seven-node JSON tree"
    if name.endswith("_packer"):
        return "Packed inert segments with checked ELF size and payload"
    if name in actions.ACTIONS:
        request = ", ".join(NAMES[code] for code,phase in actions.ACTIONS[name])
        return "Planned "+request+{A+"metadata":" and handled absence",S+"stream":" then yielded to module 6"}.get(name,"")
    status,phase,module,*_ = actions.YIELDS[name]
    return "Yielded to module "+str(module)+", phase "+str(phase)


def render():
    rows,subjects,checks,docs = verify_roles.retained()
    lines = ["# Per-program results for Android ARM64",
             "",
             "All 58 rows passed both trials. Each source name omits the .hepta suffix.",
             "Calls cover direct invocations, continuations and semantic controls.",
             "Return values are the unsigned HIA results in call order. A service can",
             "return a length, operation number or rejection. Planned system calls",
             "are data only. Readback sums the result word and all selected memory",
             "ranges per program per trial. Times sum audited application calls in",
             "microseconds. Compilation, linking and plain repeats are excluded.",
             "",
             "| Original source | Observation | Calls | Return values | Readback bytes | Trial 1 µs | Trial 2 µs |",
             "| --- | --- | ---: | --- | ---: | ---: | ---: |"]
    for name,entries in sorted(checks.items()):
        selected = [(i,label) for i,(label,tool,*_) in enumerate(rows) if label in entries]
        need(len(selected)==len(entries),"listed every call")
        codes = ", ".join(str(entries[k]["rc"]) for _,k in selected)
        total = sum(rows[i][7] for i,k in selected)
        times = [sum(doc["samples"][i][0] for i,k in selected) for doc in docs]
        lines.append(f"| `{name}` | {describe(name)} | {len(entries)} | {codes} | {total:,} | "
                     f"{times[0]/1000:,.3f} | {times[1]/1000:,.3f} |")
    return ("\n".join(lines)+"\n").encode()


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path)
    path = parser.parse_args().output
    data = render()
    if path:
        with path.open("xb") as f:
            f.write(data)
    else:
        need((HERE/"ROLES.md").read_bytes()==data,"per-owner evidence")
        print("PASS all per-program observations and timing sums")
