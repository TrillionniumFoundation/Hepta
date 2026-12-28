"""Independent first-action and state transition expectations on the admitted synthetic fixtures."""
from cli_seed import need

SERVICE = "mcp_service_"
BRIDGE = "mcp_job_bridge_"
AUDIT = "mcp_request_audit_"

# System operation numbers are the original service plan format. A plan
# remains inert even if an operation number is meaningful on the host.
ACTIONS = {
    BRIDGE+"audit":[(257,1),(257,4)],
    BRIDGE+"bootstrap":[(39,2),(110,3)],
    BRIDGE+"files":[(257,40)],
    BRIDGE+"pages":[(319,1)],
    BRIDGE+"transactions":[(257,1)],
    BRIDGE+"transport":[(319,1)],
    AUDIT+"archive_query":[(228,900)],
    AUDIT+"index":[(228,900)],
    AUDIT+"metadata":[(5,1)],
    AUDIT+"retention":[(5,1)],
    AUDIT+"scan":[(257,1)],
    AUDIT+"session":[(107,1),(39,2),(110,3),(157,4)],
    AUDIT+"write":[(5,1)],
    SERVICE+"bootstrap":[(107,1),(39,2)],
    SERVICE+"files":[(257,40)],
    SERVICE+"scheduler":[(319,1)],
    SERVICE+"state":[(257,1),(257,2)],
    SERVICE+"stream":[(72,50),(72,51)],
    SERVICE+"transport":[(319,1)],
}
# Return, next phase, module, optional extra workspace value.
YIELDS = {
    BRIDGE+"compat":(6,0,4),BRIDGE+"fence":(6,60,2),BRIDGE+"process":(6,0,4),
    BRIDGE+"registry":(6,0,7),BRIDGE+"replay":(6,83,2),BRIDGE+"result":(6,90,9),
    AUDIT+"archive":(6,0,1,32,1),AUDIT+"files":(6,3,0),AUDIT+"history":(6,0,11,32,1),
    AUDIT+"intent":(6,0,1,32,1),AUDIT+"layout":(6,0,4,32,1),AUDIT+"leases":(6,1,0),
    AUDIT+"open":(6,1,0),AUDIT+"records":(6,0,0,96,6),AUDIT+"recovery":(6,0,14,32,1),
    AUDIT+"response":(6,2,0),AUDIT+"root":(6,0,0,96,11),
    SERVICE+"audit_transport":(6,0,0,2016,1),SERVICE+"dispatch":(6,19,2),
}
# Return, next phase, first two output words.
PLANS = {
    BRIDGE+"provider":(4,1,0,0),BRIDGE+"status":(4,1,50331648,0),
    AUDIT+"batch":(2,1,23077504,1),AUDIT+"index_tree":(64,1,1,0),
    SERVICE+"response":(5,1,1,100663296),SERVICE+"setup":(4,100,268435457,7),
}
# Additional JSON, digest, schema, segment and tool-specific assertions
# are evaluated during schedule construction.
RETURNS = {
    "agent_response_schema":[0,1],"job_terminal_receipt":[16]*5,"mcp_input_diagnostic":[0,128],
    BRIDGE+"json":[593],AUDIT+"json":[593],SERVICE+"json":[593],
    BRIDGE+"packer":[1595],AUDIT+"packer":[1546],SERVICE+"packer":[2123],
    SERVICE+"config":[1019,4294967280],SERVICE+"admission":[95,4294967265],SERVICE+"session":[43],
    "worker_config_json":[0],"sha256_stream":[0,0,0,32],
}


def check(s):
    names = set(ACTIONS)|set(YIELDS)|set(PLANS)|set(RETURNS)
    need(len(names)==58 and names==set(s.roles),"all semantic fixtures")
    seen = 0
    for role in sorted(names):
        for j,(label,row) in enumerate(s.checks[role].items()):
            body = s.expected[label]
            seen += 1
            status = int.from_bytes(body[:8],"little")
            need(status==row["rc"] and row["changed_lines"]>0,"stateful entry "+label)

            def get(region,pos=0):
                at = 8
                for area,start,n in row["projection"]:
                    if area==region and start<=pos<=start+n-8:
                        i = at+pos-start
                        return int.from_bytes(body[i:i+8],"little")
                    at += n
                raise ValueError("unobserved "+label)

            if role in RETURNS:
                need(status==RETURNS[role][j],"typed status "+label)
                if role=="worker_config_json":
                    need(body[8:16]==b"HIAWCQ01" and (get(0,8),get(0,16),get(1,32))==(3,2,32),
                         "key count, nesting depth and descriptor length")
            elif role in YIELDS:
                rc,phase,module,*other = YIELDS[role]
                need((status,get(1),get(1,16))==(rc,phase,module) and
                     (not other or get(1,other[0])==other[1]),"phase and module "+label)
            elif role in PLANS:
                need((status,get(1),get(0),get(0,8))==PLANS[role],"next operation "+label)
            elif j<len(ACTIONS[role]):
                need(status==1 and (get(0),get(1))==ACTIONS[role][j],"system plan and phase "+label)
            elif role==AUDIT+"metadata":
                need(status==6 and get(1)==0,"metadata missing branch")
            else:
                need(role==SERVICE+"stream" and (status,get(1),get(1,16))==(6,100,6),"stream transition")
    need(seen==79,"all service calls checked")
