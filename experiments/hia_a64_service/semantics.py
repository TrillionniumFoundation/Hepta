"""Independent checks on the HIA controller trace and the actual JSON replies."""
from collections import Counter
import json
from struct import unpack_from
from flow import canonical, pin, need

TOOLS = ["hia_describe", "hia_artifact", "hia_read", "hia_context", "hia_inspect", "hia_candidate",
         "hia_verify", "hia_emit", "hia_evaluate", "hia_adopt", "hia_rollback", "hia_slot_status",
         "request_history", "request_archive", "usage_stats"]
TRACE = 32768


def unique(pairs):
    obj = dict(pairs)
    need(len(obj) == len(pairs), "duplicate JSON key")
    return obj


def check_payload(data, variant):
    need(variant in ("alpha", "beta"), "owner")
    beta = variant == "beta"
    count, end = unpack_from("<2Q", data, 64)
    need(end == len(data) > TRACE and 0 < count <= 496 and data[-1:] == b"\n", "controller lengths")
    trace = [unpack_from("<8Q", data, 256+i*64) for i in range(count)]
    need(all(1 <= t[0] <= 11 and t[4] in (0,1) and TRACE <= t[7] <= end for t in trace), "trace fields")
    need(all(t[4] == int(i >= 5) for i,t in enumerate(trace)) and trace[0][0] == 9 and trace[1][0] == 7
         and trace[5][:2] == (3, 158) and trace[12][:2] == (3, 0) and trace[-1][:4] == (1,6,6,100)
         and trace[-1][-1] == end, "initialization, silent notification, final drain")
    partial = 0
    for before, after in zip(trace, trace[1:]):
        delta = after[7]-before[7]
        if before[:2] == (1,1):
            need(delta > 0, "write advances")
            partial += int(delta == 127 and after[:2] == (1,1))
        else:
            need(delta == 0, "unrequested output")
    roles = Counter(t[0] for t in trace)
    audit = [(t[5], t[6]) for t in trace if t[0] in (10,11)]
    need(set(roles) == set(range(1,12)) and roles[2] == roles[3] == 16 and partial >= 4 and
         audit == [(13,2), (13,2), (14,1), (15,0), (13,1), (13,3)], "controller role coverage")
    lines = data[TRACE:-1].split(b"\n")
    messages = [json.loads(k, object_pairs_hook=unique) for k in lines]
    need([m["id"] for m in messages] == [1, "alive", *range(3,16)] and
         all(m["jsonrpc"] == "2.0" and len(m) == 3 for m in messages), "reply order")
    replies = {m["id"]:m.get("result") for m in messages}
    need(replies[1] == {"protocolVersion":"2025-06-18", "capabilities":{"tools":{}, "resources":{}},
                       "serverInfo":{"name":"hepta-hia", "version":"1"}} and
         replies["alive"] == replies[15] == {} and replies[4] == {"resources":[]} and
         replies[5] == {"resourceTemplates":[]} and [t["name"] for t in replies[3]["tools"]] == TOOLS,
         "discovery and connection recovery")
    for i in (10,11):
        need(replies[i]["isError"] is True and len(replies[i]["content"]) == 1 and
             "unavailable to this session" in replies[i]["content"][0]["text"], "invalid page")
    for i, message in ((12, "tool not found"), (13, "unknown field")):
        error = messages[i-1]["error"]
        need(error["code"] == -32602 and message in error["message"], "invalid params")
    outputs = {}
    for i in (6, 7, 8, 9, 14):
        value = replies[i]
        item, = value["content"]
        need(value["isError"] is False and item["type"] == "text", "successful tool")
        outputs[i] = json.loads(item["text"], object_pairs_hook=unique)
    identifiers = [(1,"hia_describe","completed",3), (3,"hia_context","accepted",None), (4,"hia_verify","failed",6)]
    if beta:
        identifiers = [(2,"hia_read","failed",4)]
    records = [dict(request_id=str(n)*64, tool_name=k, state=s, elapsed_ms=ms, accepted_unix_ms=1700000000000+10*(n-1))
               for n,k,s,ms in identifiers]
    for idx, selected, cursor in ((6, records[:2], None if beta else "3"*64), (7, records[2:], None),
                                  (8, records[:1], None if beta else "1"*64), (14, records, None)):
        row = outputs[idx]
        need(row["requests"] == selected and row["next_after_id"] == cursor and row["history_is_live"] is True
             and row["automatic_operation_retry"] is False, "exact owner records "+str(idx))
    need(outputs[8]["total"] == len(records) and outputs[8]["contains_parameters_or_output"] is False,
         "archive total")
    usage = outputs[9]
    need(usage["total_requests"] == len(records) and usage["active"] == usage["completed"] == int(not beta)
         and usage["failed"] == 1 and usage["unknown"] == 0 and usage["contains_parameters_or_output"] is False
         and usage["first_accepted_unix_ms"] == records[0]["accepted_unix_ms"]
         and usage["last_accepted_unix_ms"] == records[-1]["accepted_unix_ms"]
         and usage["tool_counts"] == {v["tool_name"]:1 for v in records}, "usage rollup")
    for token in (b"a", b"b", *([b"1", b"3", b"4"] if beta else [b"2"])):
        need(token*64 not in data[TRACE:], "foreign identifier leaked")
    return dict(trace_sha256=pin(data[:TRACE]), replies_sha256=pin(data[TRACE:]), calls=count, partial=partial,
                request_count=roles[2], reply_count=len(lines), tool_names=TOOLS, visible_records=len(records),
                role_totals=[roles[i] for i in range(1,12)], audit_pairs=audit, reply_bytes=len(data)-TRACE,
                lines=[dict(id=m["id"], size=len(line), sha256=pin(line)) for m,line in zip(messages,lines)],
                states=sorted(set((t[2],t[3]) for t in trace)), semantic_sha256=pin(canonical(outputs)))
